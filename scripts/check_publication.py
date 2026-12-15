"""Audit the five published comparisons with an independent run and only NumPy/Pandas."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


def verify(out):
    root = Path("report")
    record = json.loads((root / "publication.json").read_text())
    run = json.loads((out / "run.json").read_text())
    assert (
        run["manifest"]
        == record["data"]
        == hashlib.sha256(Path("qc/DATA_v1.0.json").read_bytes()).hexdigest()
    )
    for f, h in {**record["files"], **run["artifacts"]}.items():
        assert hashlib.sha256(Path(f).read_bytes()).hexdigest() == h, f
    print("Verified", len(record["files"]), "products against publication hashes")

    def table(name):
        return pd.read_csv(root / "tables" / (name + ".csv"))

    def load(name):
        return pd.read_parquet(out / (name + ".parquet"))

    names = ["global", "raw", "soft", "raw_soft", "momentum"]
    scores = load("predictions")
    monthly = scores[scores.monthly & scores.model.isin(names)].dropna(subset="target_return")
    # Average ranks retain all ties, including those in realized returns.
    groups = monthly.groupby(["model", "date"])
    rho = groups.apply(
        lambda d: d.score.rank().corr(d.target_return.rank()), include_groups=False
    ).unstack(0)
    path = load("portfolio_nav")
    nav = path[path.strategy.isin(names) & path.bps.eq(20)].pivot(
        index="date", columns="strategy", values="nav"
    )
    net = nav.pct_change(fill_method=None)
    net.iloc[0] = nav.iloc[0] - 1
    assert len(rho) == 47 and len(nav) == 978 and not net.isna().any().any()
    published = table("comparison").set_index("model")

    def check(a, b):
        np.testing.assert_allclose(a, b, atol=1e-10, rtol=0)

    for k, label in zip(names, ["M0", "M1", "M2", "M3", "Momentum"]):
        row = published.loc[label]
        check(rho[k], table("monthly_ic")[k])
        check(rho[k].mean(), row.ic)
        check(nav[k].iloc[-1] ** (252 / len(net)) - 1, row.cagr)
        check((nav[k] / nav[k].cummax().clip(lower=1) - 1).min(), row.drawdown)
        check(net[k].mean() * np.sqrt(252) / net[k].std(), row.sharpe)
        print(label, "Rank IC", row.ic, "Sharpe", row.sharpe)
    # Independent block construction via circular sliding windows of positions.
    for r in table("paired").itertuples():
        data = rho if r.metric == "ic" else net
        n = len(data)
        assert r.n == n
        seq = np.arange(n)
        windows = np.lib.stride_tricks.sliding_window_view(np.r_[seq, seq[: r.block - 1]], r.block)
        rng = np.random.default_rng(run["config"]["seed"])
        starts = rng.choice(n, (2000, int(np.ceil(n / r.block))))
        ix = windows[starts].reshape(2000, -1)[:, :n]

        def statistic(name, data=data, ix=ix, metric=r.metric):
            x = data[name].to_numpy()[ix]
            if metric == "ic":
                return x.mean(axis=1)
            return np.sqrt(252) * x.mean(axis=1) / x.std(axis=1, ddof=1)

        check(np.percentile(statistic(r.left) - statistic(r.right), [2.5, 97.5]), [r.low, r.high])
        rows = (
            table("comparison")
            .set_index("model")
            .rename(index=dict(zip(["M0", "M1", "M2", "M3", "Momentum"], names)))
        )
        check(rows.loc[r.left, r.metric] - rows.loc[r.right, r.metric], r.delta)
    print("PASS", len(table("paired")), "paired contrasts including both interval endpoints")
    ref = Path(record["source"])
    for name in [
        "folds.csv",
        "regime_diagnostics.csv",
        "performance_year.csv",
        "performance_state.csv",
        "importance_year.csv",
        "importance_state.csv",
    ]:

        def stable(folder, name=name):
            return pd.read_csv(folder / name).drop(columns=["seconds"], errors="ignore")

        pd.testing.assert_frame_equal(stable(ref), stable(out), check_exact=True)
        print(name, "EXACT excluding runtimes")

    # Verify the denominators independently of the displayed rows.
    panel = pd.read_parquet("data/processed/stock_daily_core_clean.parquet")
    members = panel[panel.index_member]
    assert (len(panel), panel.date.nunique(), panel.ticker.nunique()) == (87400, 1748, 50)
    assert (len(members), members.tradable.sum(), members.invalid_range.sum()) == (52440, 52430, 92)
    assert (panel.eligible.sum(), panel[panel.eligible].ticker.nunique()) == (50076, 48)
    design = load("design").merge(load("targets20"), on=["date", "ticker"], validate="1:1")
    for year, n in zip(range(2021, 2025), [14326, 21504, 28974, 36444]):
        training = design[design.label_end_date.lt(f"{year}-01-01") & design.target_return.notna()]
        assert len(training) == n
    assert training.ticker.nunique() == 47
    signals = scores[scores.monthly & scores.model.eq("soft")]
    assert (
        len(signals),
        signals.ticker.nunique(),
        signals.date.nunique(),
        signals.target_return.count(),
    ) == (1431, 38, 48, 1401)
    assert nav.index.min() == pd.Timestamp("2021-02-01") and nav.index.max() == pd.Timestamp(
        "2024-12-31"
    )
    for name, label in zip(names, published.index, strict=True):
        z = monthly[monthly.model.eq(name)]
        realized = z.groupby("date").target_return
        hit = realized.rank(ascending=False).le(np.ceil(0.3 * realized.transform("size")))
        check(hit[z["rank"].le(5)].mean(), published.loc[label, "precision5"])
        check(nav[name].iloc[-1], published.loc[label, "terminal"])
        check(net[name].std() * np.sqrt(252), published.loc[label, "vol"])
    # Check every strategy in the appendix and cost chart, including fee-free indices.
    daily = load("portfolio_returns")
    for r in table("performance").itertuples():
        v = daily[daily.strategy.eq(r.strategy) & daily.bps.eq(r.bps)]
        ret = v.nav / v.nav.shift(fill_value=1) - 1
        check(
            [
                ret.mean() * np.sqrt(252) / ret.std(),
                v.turnover.mean() * 252,
                (v.nav / v.nav.cummax().clip(lower=1) - 1).min(),
            ],
            [r.sharpe, r.annual_turnover, r.drawdown],
        )
    state = load("regimes").query("family=='gmm3'").sort_values("date")
    assert np.array_equal(state[["p0", "p1", "p2"]].to_numpy().argmax(axis=1), state.state)
    prob = pd.crosstab(state.state, state.state.shift(-1), normalize="index")
    check(prob, table("transitions").query("family=='gmm3'")[["0.0", "1.0", "2.0"]])
    for r in table("states").itertuples():
        d = state[state.state.eq(r.state)]
        assert len(d) == r.days
        check(
            d[["market_ret", "mvol20", "drawdown", "positive", "corr20", "dispersion"]].mean(),
            [r.daily, r.vol, r.dd, r.breadth, r.corr, r.disp],
        )
        check(d.liquidity.mean() / 1e9, r.value / 1e9)  # Table 2 uses billions of VND.
    attr = load("shap")
    centered = attr.shap - attr.groupby(["model", "date", "feature"]).shap.transform("mean")
    for dim in ["all", "state", "year"]:
        keys = ["model", "feature"] + ([] if dim == "all" else [dim])
        x = (
            attr.assign(centered=centered.abs(), raw=attr.shap.abs())
            .groupby(keys)[["raw", "centered"]]
            .mean()
        )
        expected = table("attribution_" + dim).set_index(keys).sort_index()
        pd.testing.assert_index_equal(x.index, expected.index, exact=False)
        np.testing.assert_allclose(x, expected[["abs", "centered"]], rtol=1e-6, atol=1e-9)
    print(
        "PASS denominators, training folds, selection, risk, turnover, regime and attribution exhibits"
    )


def revision(out):
    if __package__:
        from .check_extended import bootstrap
    else:
        from check_extended import bootstrap

    tables = Path("report/tables")
    m = pd.read_parquet("data/processed/market_features.parquet").set_index("date")
    panel = pd.read_parquet("data/processed/stock_daily_core_clean.parquet")
    counts = panel.groupby("date").eligible.sum()
    annual = pd.read_csv(tables / "annual_coverage.csv", index_col="year")
    pd.testing.assert_frame_equal(
        counts.groupby(counts.index.year.astype("int64")).agg(
            ["size", "sum", "min", "median", "max"]
        ),
        annual,
        check_names=False,
    )
    r = m.vnindex.pct_change(fill_method=None)
    sd = panel[panel.eligible].groupby("date").ret.std().reindex(m.index)
    np.testing.assert_allclose(
        [r, r.rolling(20).std(), sd], [m.market_ret, m.mvol20, m.dispersion], atol=1e-12
    )
    assert r.count() == 1747
    print(
        "Daily index return limits and median volatility and dispersion (%)",
        (100 * np.array([r.min(), r.max(), r.rolling(20).std().median(), sd.median()])).round(2),
    )
    corr = pd.read_csv(tables / "feature_correlations.csv", index_col=0)
    features = pd.read_parquet(out / "features.parquet")
    for a in corr:
        for b in corr:
            x = features[[a, b]].dropna().to_numpy()
            np.testing.assert_allclose(np.corrcoef(x.T)[0, 1], corr.loc[a, b], atol=1e-12)

    # Match each table cell and interval directly to monthly scores and daily wealth.
    groups = pd.read_csv(tables / "feature_sets.csv").rename(columns={"global": "base"})
    assert len(groups) == groups.conditioned.nunique() == 11
    points, draws = {}, {}
    months = days = None
    for folder in [out, Path("outputs/extended-v11")]:
        p = pd.read_parquet(folder / "predictions.parquet")
        paths = pd.read_parquet(folder / "portfolio_nav.parquet")
        for name in (set(groups.base) | set(groups.conditioned)) & set(p.model):
            x = p[p.monthly & p.model.eq(name) & p.target_return.notna()]
            rho = x.groupby("date").apply(
                lambda d: d.score.rank().corr(d.target_return.rank()), include_groups=False
            )
            nav = paths[paths.strategy.eq(name) & paths.bps.eq(20)].set_index("date").nav.sort_index()
            daily = nav / nav.shift(fill_value=1) - 1
            assert (len(rho), len(daily)) == (47, 978)
            if months is None:
                months, days = rho.index, daily.index
            assert rho.index.equals(months) and daily.index.equals(days)
            pair = np.array([rho.mean(), np.sqrt(252) * daily.mean() / daily.std()])
            if name in points:
                np.testing.assert_allclose(points[name], pair, atol=1e-12, rtol=0)
            points[name] = pair
            draws[name] = np.array([bootstrap(rho, 3), bootstrap(daily, 63)])
    for row in groups.itertuples():
        a, b = row.base, row.conditioned
        values = [
            points[a],
            points[b],
            points[b] - points[a],
            *np.quantile(draws[b] - draws[a], [0.025, 0.975], axis=1),
        ]
        expected = [
            [getattr(row, k + "_ic"), getattr(row, k + "_sharpe")]
            for k in ("base", "plus", "delta", "low", "high")
        ]
        np.testing.assert_allclose(values, expected, rtol=0, atol=1e-10)
    print("PASS annual coverage, correlations and all 11 matched feature contrasts")
    for key in ("all_global", "all_soft", "all_gmm3", "all_hmm3"):
        print(key, "Rank IC, Sharpe", points[key])


def extensions():
    final = Path("docs/audit/final")
    for name, count in [("MODEL_FEATURE_USAGE", 91), ("PORTFOLIO_EXPERIMENT_USAGE", 274)]:
        register = pd.read_csv(final / (name + "_MATRIX.csv"))
        assert len(register) == count and register.iloc[:, 0].is_unique
    periods = pd.read_csv("qc/final_period_status.csv").query("roster")
    assert (
        len(periods) == 1650
        and periods.matched_pdf.sum() == 284
        and periods.dated_candidate.sum() == 179
    )
    assert (periods.matched_pdf & periods.dated_candidate).sum() == 174
    assert periods[periods.balance].groupby("ticker").size().to_dict() == dict(
        FPT=19, HPG=27, KDC=3, PNJ=11, REE=26
    )
    values = pd.read_csv("qc/valuation_points.csv")
    assert len(values) == 4 and not values.strict.any()
    for version, n in [("original", 0), ("expanded", 54)]:
        usage = pd.read_csv(final / f"{version}_usage.csv")
        assert usage.query("family=='soft' and control=='F1'").splits.sum() == n
    expanded = pd.read_parquet("outputs/field-expanded/design.parquet")
    subset = expanded[expanded.monthly & expanded.date.dt.year.ge(2021)]
    assert len(subset) == 1431 and subset.pooled_log_assets.count() == 112
    control = (
        pd.read_csv(final / "expanded_controls.csv").query("family=='soft'").set_index("control")
    )
    diff = control.loc["F1", "sharpe"] - control.loc["F4", "sharpe"]
    assert round(diff, 4) == 0.0022 and control.loc["F4", "replaced_positions"] == 44
    print("PASS experiment counts, disclosure scope, feature splits and missingness comparison")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path, nargs="?", default=Path("outputs/replay-full"))
    parser.add_argument("--extensions", action="store_true")
    args = parser.parse_args()
    verify(args.run)
    if args.extensions:
        extensions()
        revision(args.run)
