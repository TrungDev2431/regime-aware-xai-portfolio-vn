"""Independent paired contrasts and exploratory influence checks, with no model selection."""

import numpy as np
import pandas as pd
from .audit import require, KEY
from .evaluation import interval

NAMES = {"global": "M0", "raw": "M1", "soft": "M2", "raw_soft": "M3", "momentum": "Momentum"}


def sharpe(x):
    x = np.asarray(x)
    return np.sqrt(252) * np.mean(x, axis=-1) / np.std(x, axis=-1, ddof=1)


def paired_sharpe(a, b, length, seed):
    """Draw the same circular blocks for both series. Recompute both standard deviations."""
    rng = np.random.default_rng(seed)
    n = len(a)
    draws = []
    for _ in range(20):
        start = rng.integers(n, size=(100, -(-n // length)))
        ix = ((start[:, :, None] + np.arange(length)) % n).reshape(100, -1)[:, :n]
        draws.extend(sharpe(a[ix]) - sharpe(b[ix]))
    return np.quantile(draws, [0.025, 0.975])


def comparisons(out, dest, cfg):
    def csv(n):
        return pd.read_csv(out / (n + ".csv"))

    def pq(n):
        return pd.read_parquet(out / (n + ".parquet"))

    p = pq("predictions")
    names = [name for name in NAMES if name in set(p.model)]
    cols = KEY + [
        "target_return",
        "target_class",
        "execution_date",
        "label_end_date",
        "monthly",
        "weekly",
        "state",
    ]
    folds = csv("folds")
    boundaries = [
        "year",
        "horizon",
        "train_start",
        "train_end",
        "last_label",
        "inner_last_label",
        "inner_n",
        "val_start",
        "val_end",
        "train_n",
        "valid_n",
        "test_n",
        "test_start",
        "test_end",
    ]
    for name in names:
        pd.testing.assert_frame_equal(
            p[p.model.eq(name)][cols].reset_index(drop=True),
            p[p.model.eq("global")][cols].reset_index(drop=True),
            check_exact=True,
        )
        pd.testing.assert_frame_equal(
            folds[folds.model.eq(name)][boundaries].reset_index(drop=True),
            folds[folds.model.eq("global")][boundaries].reset_index(drop=True),
            check_exact=True,
        )
        if name != "momentum":
            require(
                folds[folds.model.eq(name)].params.tolist()
                == folds[folds.model.eq("global")].params.tolist(),
                "budget",
            )
    d = pq("portfolio_returns")
    net = d[d.bps.eq(cfg["bps"]) & d.strategy.isin(names)]
    r = net.pivot(index="date", columns="strategy", values="return_net")
    require(not r.isna().any().any(), "unaligned portfolio dates")
    a = csv("ic")
    ic = a.pivot(index="date", columns="model", values="ic")[names].dropna()
    ic.index = pd.to_datetime(ic.index)
    rows = []
    influence = []
    for l, b in [
        ("soft", "global"),
        ("raw", "global"),
        ("soft", "raw"),
        ("raw_soft", "raw"),
        ("momentum", "soft"),
    ]:
        if not {l, b} <= set(names):
            continue
        delta = ic[l] - ic[b]
        for block in [3, 6]:
            lo, hi = interval(delta, cfg["seed"], block)
            rows.append([l, b, "ic", block, len(delta), delta.mean(), lo, hi])
        for block in [21, 63, 126]:
            lo, hi = paired_sharpe(r[l].values, r[b].values, block, cfg["seed"])
            rows.append([l, b, "sharpe", block, len(r), sharpe(r[l]) - sharpe(r[b]), lo, hi])
        if len(cfg["years"]) > 1:
            for year in cfg["years"]:
                z = r[r.index.year != year]
                influence.append(
                    [l, b, year, delta[delta.index.year != year].mean(), sharpe(z[l]) - sharpe(z[b])]
                )
    paired = pd.DataFrame(rows, columns="left right metric block n delta low high".split())
    paired.to_csv(dest / "paired.csv", index=False)
    pd.DataFrame(influence, columns="left right omitted_year delta_ic delta_sharpe".split()).to_csv(
        dest / "influence.csv", index=False
    )
    ic.assign(delta=ic.soft - ic["global"]).to_csv(dest / "monthly_ic.csv")
    scores = csv("predictive").set_index("model").loc[names]
    per = csv("performance")
    table = scores.join(per[per.bps.eq(cfg["bps"])].set_index("strategy")).rename(index=NAMES)
    table.to_csv(dest / "comparison.csv")
    top = (
        p[p.monthly & p.model.isin(names) & p["rank"].le(5)]
        .groupby(["model", "date"])
        .agg(
            mean_target=("target_return", "mean"),
            hits=("target_class", "mean"),
            valid=("target_return", "count"),
        )
    )
    top[top.valid.eq(5)].groupby(level=0).mean().to_csv(dest / "selection.csv")
    years = (
        net.groupby(["strategy", "year"]).return_net.apply(lambda z: (1 + z).prod() - 1).unstack(0)
    )
    years.to_csv(dest / "calendar_returns.csv")
    shap = pq("shap")
    shap["centered"] = (
        shap.shap - shap.groupby(["model", "date", "feature"]).shap.transform("mean")
    ).abs()
    for keys, label in [
        (["model", "feature"], "all"),
        (["model", "state", "feature"], "state"),
        (["model", "year", "feature"], "year"),
    ]:
        shap.groupby(keys)[["abs", "centered"]].mean().to_csv(
            dest / ("attribution_" + label + ".csv")
        )
    # Predictors constant across names can affect a shared return forecast without changing ranks.
    z = shap[shap.model.eq("soft")]
    state = z.groupby(["date", "ticker", "state", "group"]).shap.sum().unstack("group")
    regime = state.Regime
    rel = regime - regime.groupby(level="date").transform("mean")
    pd.DataFrame({"absolute": regime.abs(), "within_date": rel.abs()}).groupby(
        level="state"
    ).mean().to_csv(dest / "regime_contribution.csv")
    signal = (
        p[p.monthly & p.model.eq("soft")]
        .sort_values(["date", "rank"])
        .groupby("year")
        .first()
        .reset_index()
    )
    shap.merge(signal[KEY], on=KEY, validate="m:1").to_csv(dest / "local.csv", index=False)
    return table, paired


def fill_sensitivity(out, table, x):
    """Post-outcome stress only. Refuse every single-price bar in either direction."""
    from .portfolio import simulate, stats, targets

    px = x.pivot(index="date", columns="ticker", values="adj_close")
    returns = px.pct_change(fill_method=None)
    tradable = x.assign(can=x.tradable & x.high.gt(x.low)).pivot(
        index="date", columns="ticker", values="can"
    )
    p = pd.read_parquet(out / "predictions.parquet")
    start = px.index.get_loc(p.loc[p.monthly, "date"].min()) + 1
    results = []
    path = out / "stress"
    path.mkdir(exist_ok=True)
    for name in ["global", "soft", "momentum"]:
        if name not in set(p.model):
            continue
        signals = targets(p[p.model.eq(name)], returns, 5, "equal", False, False)
        daily, trades, orders, hold = simulate(px, tradable, signals, start, 20)
        row = stats(daily)
        row["unfilled"] = (~trades.filled).sum()
        row["strategy"] = name
        results.append(row)
        for label, df in [
            ("daily", daily),
            ("trades", trades),
            ("orders", orders),
            ("holdings", hold),
        ]:
            df.to_parquet(path / f"{name}_{label}.parquet", index=False)
        cash = (
            1
            - trades.assign(payment=trades.traded + trades.traded.abs() * 0.002)
            .groupby("execution_date")
            .payment.sum()
            .reindex(daily.date, fill_value=0)
            .cumsum()
        )
        require(np.allclose(cash, daily.cash, atol=1e-8), "stress cash")
    pd.DataFrame(results).to_csv(table / "fill_stress.csv", index=False)
