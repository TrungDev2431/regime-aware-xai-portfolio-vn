"""Dollar ledger. Signals never see the next close or subsequent availability."""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from .audit import require


def weights(history, rule):
    n = history.shape[1]
    w = np.ones(n) / n
    if rule == "equal":
        return w, "equal"
    clean = history.dropna()
    if len(clean) < 20:
        return w, "equal-short-history"
    if rule == "inverse":
        inv = 1 / clean.tail(20).std().clip(lower=0.0001).to_numpy()
        return inv / inv.sum(), "inverse"
    cov = clean.cov().to_numpy() * 1e4
    cov = 0.9 * cov + 0.1 * np.diag(np.diag(cov)) + 0.001 * np.eye(n)
    cap = max(0.4, 1 / n)
    sol = minimize(
        lambda a: a @ cov @ a,
        w,
        jac=lambda a: 2 * cov @ a,
        method="SLSQP",
        bounds=[(0, cap)] * n,
        constraints=[{"type": "eq", "fun": lambda a: a.sum() - 1}],
    )
    if not sol.success or not np.isfinite(sol.x).all() or abs(sol.x.sum() - 1) > 1e-6:
        return w, "equal-fallback"
    result = sol.x.clip(0)
    return result / result.sum(), "minvar"


def rebalance(held, cash, target, can_trade, bps):
    """Fixed point for target fractions of post-cost NAV, retaining frozen positions."""
    require(target.min() >= 0 and target.sum() <= 1 + 1e-9 and 0 <= bps < 10000, "invalid budget")
    nav = held.sum() + cash
    free = nav - held[~can_trade].sum()
    desired = target * can_trade
    cost = 0.0
    for _ in range(30):
        scale = min(nav - cost, (free - cost) / max(desired.sum(), 1e-15))
        post = np.where(can_trade, desired * max(0, scale), held)
        fees = np.abs(post - held) * bps / 10000
        if abs(fees.sum() - cost) < 1e-13:
            break
        cost = fees.sum()
    cash = nav - post.sum() - fees.sum()
    require(cash >= -1e-10 and post.min() >= 0, "self financing")
    return post, max(0.0, cash), fees


def targets(pred, rets, k, rule, exposure, weekly):
    orders = {}
    for date, a in pred[pred.weekly if weekly else pred.monthly].groupby("date"):
        ix = rets.index.get_loc(date)
        if ix + 1 == len(rets):
            continue
        selected = a.nsmallest(int(np.ceil(len(a) * k)) if k < 1 else k, "rank")
        history = rets.iloc[max(0, ix - 59) : ix + 1][selected.ticker]
        w, solver = weights(history, rule)
        w *= [0.4, 0.7, 1.0][int(a.state.iloc[0])] if exposure else 1
        require(np.isclose(w.sum(), 1.0) or exposure, "budget")
        orders[ix + 1] = (
            date,
            pd.Series(w, index=selected.ticker).reindex(rets.columns, fill_value=0).values,
            solver,
        )
    return orders


def simulate(price, tradable, orders, start, bps):
    marks = price.values
    tick = price.columns.to_numpy()
    allowed = tradable.values
    held = np.zeros(len(tick))
    cash = 1.0
    nav = 1.0
    last = np.full_like(held, np.nan)
    daily = []
    ledger = []
    orders_log = []
    holdings = []
    for i in range(start, len(price)):
        date = price.index[i]
        previous = nav
        valid = np.isfinite(marks[i]) & (marks[i] > 0)
        can = valid & allowed[i]
        reprice = valid & (held > 0)
        held[reprice] *= marks[i, reprice] / last[reprice]
        last[valid] = marks[i, valid]
        before = cash + held.sum()
        turnover = cost = 0.0
        if i in orders:
            signal, target, solver = orders[i]
            require(signal < date, "execution lag")
            post, cash, fee = rebalance(held, cash, target, can, bps)
            delta = post - held
            cost = fee.sum()
            turnover = abs(delta).sum() / before
            for j in np.flatnonzero((held > 0) | (target > 0)):
                ledger.append(
                    (
                        date,
                        signal,
                        tick[j],
                        held[j],
                        delta[j],
                        fee[j],
                        post[j],
                        bool(can[j]),
                        marks[i, j],
                    )
                )
                orders_log.append(
                    (date, signal, tick[j], target[j], post[j] / (before - cost), solver)
                )
            held = post
        nav = cash + held.sum()
        daily.append(
            (
                date,
                previous,
                before,
                nav,
                cash,
                nav / previous - 1,
                before / previous - 1,
                turnover,
                cost,
                int(((held > 0) & ~can).sum()),
            )
        )
        for j in np.flatnonzero(held > 0):
            holdings.append((date, tick[j], held[j], held[j] / nav, last[j], bool(can[j])))
    return [
        pd.DataFrame(records, columns=cols.split())
        for records, cols in [
            (daily, "date previous pretrade nav cash return_net gross turnover cost locked"),
            (
                ledger,
                "execution_date signal_date ticker pretrade_value traded fee posttrade_value filled adj_mark",
            ),
            (orders_log, "execution_date signal_date ticker target_weight executed_weight solver"),
            (holdings, "date ticker value weight mark tradable"),
        ]
    ]


def stats(a):
    r = a.return_net
    wealth = (1 + r).cumprod()
    dd = wealth / wealth.cummax().clip(lower=1) - 1
    cagr = wealth.iloc[-1] ** (252 / len(a)) - 1
    vol = r.std() * np.sqrt(252)
    downside = np.sqrt(252 * (r.clip(upper=0) ** 2).mean())
    return pd.Series(
        dict(
            days=len(a),
            cagr=cagr,
            vol=vol,
            sharpe=252 * r.mean() / vol if vol else np.nan,
            sortino=252 * r.mean() / downside if downside else np.nan,
            drawdown=dd.min(),
            calmar=cagr / -dd.min() if dd.min() < 0 else np.nan,
            hit=r.gt(0).mean(),
            annual_turnover=a.turnover.mean() * 252,
            worst_month=((1 + r).groupby(a.date.dt.to_period("M")).prod() - 1).min(),
            terminal=wealth.iloc[-1],
        )
    )


def portfolios(p, x, m, cfg, out):
    price = x.pivot(index="date", columns="ticker", values="adj_close")
    trade = x.pivot(index="date", columns="ticker", values="tradable")
    rets = price.pct_change(fill_method=None)
    common = p.loc[p.monthly, "date"].min()
    start = price.index.get_loc(common) + 1
    p = p[p.date >= common]
    specs = {n: (n, cfg["top_k"], "equal", False, False) for n in p.model.unique()}
    specs["universe"] = ("global", 100, "equal", False, False)
    for n in ["global", "soft"]:
        for suffix, k, rule, ex, wk in [
            ("inverse", 5, "inverse", False, False),
            ("minvar", 5, "minvar", False, False),
            ("10", 10, "equal", False, False),
            ("20pct", 0.2, "equal", False, False),
            ("exposure", 5, "equal", True, False),
            ("weekly", 5, "equal", False, True),
        ]:
            specs[n + "_" + suffix] = (n, k, rule, ex, wk)
    buckets = [[] for _ in range(4)]
    for name, (model, k, rule, ex, wk) in specs.items():
        orders = targets(p[p.model == model], rets, k, rule, ex, wk)
        for bps in (
            cfg["costs"]
            if name
            in (
                "global",
                "soft",
                "momentum",
                "universe",
                "soft_inverse",
                "soft_exposure",
                "global_exposure",
            )
            else [cfg["bps"]]
        ):
            for acc, frame in zip(buckets, simulate(price, trade, orders, start, bps)):
                acc.append(frame.assign(strategy=name, bps=bps))
    daily, trades, order, hold = [pd.concat(b, ignore_index=True) for b in buckets]
    sectors = x.drop_duplicates("ticker").set_index("ticker").sector
    hold["sector"] = hold.ticker.map(sectors)
    trades["execution_price"] = trades.set_index(["execution_date", "ticker"]).index.map(
        x.set_index(["date", "ticker"]).close
    )
    benchmarks = []
    for name in ["vnindex", "vn30"]:
        bm = m.iloc[start:][["date", name]].copy()
        bm["nav"] = bm[name] / bm[name].iloc[0]
        bm["return_net"] = bm.nav.pct_change(fill_method=None).fillna(0)
        benchmarks.append(bm.drop(columns=name).assign(strategy=name, turnover=0.0, cost=0.0, bps=0))
    bench = pd.concat(benchmarks, ignore_index=True)
    daily = pd.concat([daily, bench], ignore_index=True)
    state = pd.read_parquet(out / "regimes.parquet").query('family=="gmm3"').set_index("date").state
    daily["state"] = daily.date.map(state.shift())
    daily["year"] = daily.date.dt.year
    keys = ["strategy", "bps"]
    g = daily.groupby(keys)
    daily["drawdown"] = daily.nav / g.nav.cummax().clip(lower=1) - 1
    daily["rolling_vol"] = g.return_net.transform(lambda s: s.rolling(63).std() * np.sqrt(252))
    daily["rolling_sharpe"] = (
        g.return_net.transform(lambda s: s.rolling(63).mean() * 252) / daily.rolling_vol
    )
    for group in [[], ["year"], ["state"]]:
        daily.groupby(keys + group).apply(stats, include_groups=False).to_csv(
            out / ("performance" + ("_" + group[0] if group else "") + ".csv")
        )
    for name, frame in [
        ("portfolio_returns", daily),
        ("portfolio_nav", daily[keys + ["date", "nav", "cash", "drawdown"]]),
        ("trades", trades),
        ("holdings", hold),
        ("transaction_costs", daily[keys + ["date", "cost", "turnover"]]),
        ("benchmark_returns", bench),
        ("target_weights", order.drop(columns="executed_weight")),
        ("executed_weights", order.drop(columns="target_weight")),
    ]:
        frame.to_parquet(out / (name + ".parquet"), index=False)
    hold.groupby(keys + ["date", "sector"]).weight.sum().to_csv(out / "sector.csv")
