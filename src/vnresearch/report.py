"""Compute publication tables from verified artifacts."""

from pathlib import Path
import json
import shutil
import numpy as np
import pandas as pd
from .audit import require, PROC, QC
from .comparison import comparisons, NAMES
from .figures import eda as market_plots


def eda(out, m, f):
    from .features import normalize

    market_plots(out / "eda", m, normalize(f))


def prepare(out, cfg):
    folder = Path("report") if cfg["full"] else out / "diagnostics"
    t = folder / "tables"
    t.mkdir(exist_ok=True, parents=True)
    for name in [
        "performance",
        "performance_year",
        "performance_state",
        "predictive",
        "ic_year",
        "ic_state",
        "regime_diagnostics",
        "transitions",
        "durations",
        "rank_stability",
        "importance",
        "importance_year",
        "importance_state",
        "group_attribution",
        "ic",
    ]:
        shutil.copyfile(out / (name + ".csv"), t / (name + ".csv"))
    table, pairs = comparisons(out, t, cfg)
    market = pd.read_parquet(PROC / "market_features.parquet")
    market.describe().T.to_csv(t / "market_summary.csv")
    pd.read_parquet(out / "features.parquet").describe().T.to_csv(t / "features.csv")
    s = pd.read_parquet(out / "regimes.parquet").query("family=='gmm3'")
    states = s.groupby("state").agg(
        days=("date", "size"),
        daily=("market_ret", "mean"),
        vol=("mvol20", "mean"),
        dd=("drawdown", "mean"),
        breadth=("positive", "mean"),
        corr=("corr20", "mean"),
        disp=("dispersion", "mean"),
        value=("liquidity", "mean"),
    )
    states.to_csv(t / "states.csv")
    x = pd.read_parquet(PROC / "stock_daily_core_clean.parquet")
    from .comparison import fill_sensitivity

    fill_sensitivity(out, t, x)
    x[x.index_member].groupby("ticker").agg(
        first=("date", "min"),
        last=("date", "max"),
        sessions=("date", "size"),
        observed=("tradable", "sum"),
        eligible=("eligible", "sum"),
        masked=("invalid_range", "sum"),
    ).to_csv(t / "coverage.csv")
    q = json.loads((QC / "FINAL_QC_REPORT.json").read_text())
    pd.Series(q["checks"]).rename("passed").to_csv(t / "qc.csv")
    require(q["eligible_rows"] == x.eligible.sum(), "report scope")
    # Verify chart series against independent summaries before rendering.
    z = pd.read_parquet(out / "portfolio_returns.parquet")
    for name in ["global", "soft"]:
        v = z[z.strategy.eq(name) & z.bps.eq(cfg["bps"])]
        w = table.loc[NAMES[name]]
        require(
            np.isclose(v.nav.iloc[-1], w.terminal) and np.isclose(v.drawdown.min(), w.drawdown),
            "NAV summary",
        )
        ic = pd.read_csv(t / "monthly_ic.csv")[name]
        require(np.isclose(ic.mean(), w.ic), "IC summary")
    return folder, t, table, pairs


def report(out, cfg):
    folder, tables, _, _ = prepare(out, cfg)
    if cfg["full"]:
        from .figures import publication

        publication(out, folder / "figures", tables)
    print("Tables written to", tables)
