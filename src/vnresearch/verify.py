"""Independent reconstruction from marks and cash flows, without production metric functions."""

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from .audit import require, dump, KEY, PROC


def verify(out, *, persist=True):
    def load(name):
        return pd.read_parquet(out / (name + ".parquet"))

    errors = {}

    def check(name, left, right):
        a = np.asarray(left, dtype=float)
        b = np.asarray(right, dtype=float)
        require(a.shape == b.shape and np.allclose(a, b, atol=1e-8, rtol=1e-8, equal_nan=True), name)
        errors[name] = max(errors.get(name, 0), float(np.nanmax(np.abs(a - b), initial=0)))

    stocks = pd.read_parquet(PROC / "stock_daily_core_clean.parquet")
    px = stocks.pivot(index="date", columns="ticker", values="adj_close")
    market = pd.read_parquet(PROC / "market_features.parquet").set_index("date")
    for horizon in [5, 20]:
        y = load(f"targets{horizon}").dropna(subset="target_return")
        row = px.index.get_indexer(y.signal_date)
        col = px.columns.get_indexer(y.ticker)
        v = px.values
        check(
            "forward" + str(horizon), y.target_return, v[row + horizon + 1, col] / v[row + 1, col] - 1
        )
        require(
            (px.index[row + 1] == y.execution_date).all()
            and (px.index[row + horizon + 1] == y.label_end_date).all(),
            "label dates",
        )
    p = load("predictions")
    ic = pd.read_csv(out / "ic.csv", parse_dates=["date"]).set_index(["model", "date"])
    for key, g in (
        p[p.monthly & p.model.isin(["soft", "global"])]
        .dropna(subset="target_return")
        .groupby(["model", "date"])
    ):
        check("rank_ic", spearmanr(g.score, g.target_return).statistic, ic.loc[key, "ic"])
    daily = load("portfolio_returns")
    trading = load("trades")
    require(
        (
            px.index.get_indexer(trading.execution_date)
            == px.index.get_indexer(trading.signal_date) + 1
        ).all(),
        "lag",
    )
    require((trading.loc[~trading.filled, "traded"] == 0).all(), "unfilled trade")
    performance = pd.read_csv(out / "performance.csv").set_index(["strategy", "bps"])
    common = daily[daily.strategy.eq("vn30")].date
    # Convert adjusted notionals into synthetic units. Forward carry only for stale valuation.
    marks = px.ffill().loc[common]
    for key, z in daily.groupby(["strategy", "bps"]):
        name, bps = key
        require(z.date.reset_index(drop=True).equals(common.reset_index(drop=True)), "alignment")
        if name in ("vn30", "vnindex"):
            v = market.loc[common, name].values
            nav = v / v[0]
        else:
            t = trading[trading.strategy.eq(name) & trading.bps.eq(bps)]
            signed = (
                t.pivot(index="execution_date", columns="ticker", values="traded")
                .reindex_like(marks)
                .fillna(0)
            )
            units = (signed / marks).fillna(0).cumsum()
            gross = signed.abs().sum(axis=1)
            fees = gross * bps * 0.0001
            cash = 1 - (signed.sum(axis=1) + fees).cumsum()
            nav = ((units * marks).sum(axis=1) + cash).values
            check("cost", fees, z.cost)
            check("cash", cash, z.cash)
            check("turnover", gross.values / (nav + fees.values), z.turnover)
        check("nav", nav, z.nav)
        w = np.r_[1.0, nav]
        r = np.diff(w) / w[:-1]
        check("return", r, z.return_net)
        row = performance.loc[key]
        check("cagr", np.expm1(np.sum(np.log1p(r)) * 252 / len(r)), row.cagr)
        check("sharpe", r.mean() / np.std(r, ddof=1) * np.sqrt(252), row.sharpe)
        check("drawdown", np.min(w / np.maximum.accumulate(w)) - 1, row.drawdown)
    result = {
        "status": "PASS",
        "paths": len(performance),
        "trade_rows": len(trading),
        "max_absolute_error": errors,
    }
    if persist and not (out / "verification.json").exists():
        dump(out / "verification.json", result)
    return result
