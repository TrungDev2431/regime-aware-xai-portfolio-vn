"""Generate independent checks and supplemental audit tables without modifying archived runs."""

import json

import joblib
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from xgboost import DMatrix

from scripts.check_extended import bootstrap, verify_code
from scripts.sensitivity import BASE, DOC, EXT, FIN, KEY, LAGS, MACRO, OUT, STOCK, Q, sha
from src.vnresearch.data import check_gate
from src.vnresearch.verify import verify

S = DOC / "scope"
S.mkdir(exist_ok=True)


def csv(df, name):
    df.to_csv(S / (name + ".csv"), index=False)


def check():
    r = json.loads((OUT / "manifest.json").read_text())
    assert (
        check_gate() == r["base"]
        and r["extension"] == sha(EXT / "manifest.json")
        and sha(Q) == r["fiscal"]
    )
    verify_code(r["code"])
    assert all(sha(k) == v for k, v in r["artifacts"].items())
    assert verify(OUT)["status"] == "PASS"
    q = pd.read_parquet(Q)
    a = pd.read_parquet(OUT / "design.parquet")
    assert q.date_source.eq("regulatory_lag").all()
    coverage = []
    for lag in LAGS:
        cols = [f"{x}_{lag}" for x in FIN]
        for sym, z in a.groupby("ticker"):
            y = q[q.ticker == sym].sort_values("period_end").set_index("period_end")
            start = z.date - pd.Timedelta(days=lag)
            ix = y.index.searchsorted(start, side="left") - 1
            row = y.iloc[ix].reset_index()
            age = (start.reset_index(drop=True) - row.period_end).dt.days
            ok = (ix >= 0) & age.between(1, 120)
            assert np.array_equal(row.period_end.where(ok).values, z[f"period_end_{lag}"].values)

            def assets(f):
                val = f.total_assets
                return val.where(
                    (val > 0) & ((val - f.total_liabilities - f.total_equity).abs() <= val * 0.001)
                )

            total = assets(row).where(ok)
            prev = assets(y).reindex(row.period_end - pd.DateOffset(years=1)).values
            expected = np.column_stack(
                [
                    row.net_income / total,
                    row.total_liabilities / total,
                    np.log(total),
                    total / prev - 1,
                ]
            )
            np.testing.assert_allclose(expected, z[cols], equal_nan=True)
        for year, zz in a[a.monthly & (a.date.dt.year >= 2021)].groupby(a.date.dt.year):
            coverage.append(
                dict(
                    lag=lag,
                    year=year,
                    rows=len(zz),
                    usable=zz[cols[0]].count(),
                    complete=zz[cols].notna().all(axis=1).sum(),
                )
            )
    csv(pd.DataFrame(coverage), "coverage")
    print("Independent fiscal joins and ratios", len(a) * 4)
    p = pd.read_parquet(OUT / "predictions.parquet")
    t = pd.read_parquet(BASE / "predictions.parquet").query("model=='global'")
    f = pd.read_csv(OUT / "folds.csv")
    ref = pd.read_csv(BASE / "folds.csv").query("model=='global'")
    metrics = pd.read_csv(OUT / "predictive.csv").set_index("model")
    models = pd.read_csv(DOC / "MODEL_FEATURE_USAGE_MATRIX.csv").set_index("experiment_id")
    paths = pd.read_csv(
        DOC / "PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv", keep_default_na=False
    ).set_index("strategy", drop=False)
    perf = pd.read_csv(OUT / "performance.csv")
    weights = pd.read_parquet(OUT / "target_weights.parquet")
    newpaths = []
    for name, cols in r["specs"].items():
        sub = p[p.model == name]
        common = KEY + ["target_return", "monthly", "weekly", "label_end_date", "execution_date"]
        pd.testing.assert_frame_equal(
            sub[common].reset_index(drop=True), t[common].reset_index(drop=True), check_exact=True
        )
        windows = [
            "year",
            "train_start",
            "train_end",
            "last_label",
            "inner_last_label",
            "train_n",
            "valid_n",
            "test_n",
            "params",
        ]
        pd.testing.assert_frame_equal(
            f[f.model == name][windows].reset_index(drop=True), ref[windows].reset_index(drop=True)
        )
        for year, g in sub.groupby("year"):
            used, b = joblib.load(OUT / f"{name}_{year}.joblib")
            assert used == cols
            mat = g[KEY].merge(a, on=KEY, validate="1:1")
            np.testing.assert_allclose(b["global"].predict(mat[used]), g.score, atol=1e-7)
        w = weights[(weights.strategy == name) & weights.target_weight.gt(0)]
        expect = sub[sub.monthly & sub.execution_date.notna() & sub["rank"].le(5)]
        assert (
            len(w)
            == len(expect)
            == len(w.merge(expect, on=["signal_date", "execution_date", "ticker"]))
            == 235
        )
        np.testing.assert_allclose(w.target_weight, 0.2)
        base = (
            "soft"
            if name.endswith("soft")
            else "all_hmm3"
            if name == "alt_all"
            else "macro_hmm3"
            if name == "alt_macro"
            else "global"
        )
        desc = (
            " + assumed fiscal ratios and log assets" if name.startswith("lag") else " (2023 seed 7)"
        )
        item = models.loc[base].copy()
        item.update(metrics.loc[name])
        item["snapshot"] = "v1.1 stress" if name.startswith("alt") else "v1.0 lag sensitivity"
        item["groups"] += desc
        item["features"] = " ".join(cols)
        item["predictions"] = str(OUT / "predictions.parquet")
        item["folds"] = str(OUT / "folds.csv")
        if name.startswith("alt"):
            item["regime"] = "expanded_hmm3_seed7_2023"
        else:
            item["sources"] += " + " + str(Q)
        models.loc[name] = item
        row = paths.loc[[base]].query("bps==20").iloc[0].copy()
        row.update(perf[perf.strategy == name].iloc[0])
        row["id"] = name + "-20"
        row["source_model"] = name
        row["groups"] = item["groups"]
        row["predictions"] = item["predictions"]
        row["artifact"] = str(OUT / "portfolio_returns.parquet")
        newpaths.append(row)
    paths = pd.concat([paths.reset_index(drop=True), pd.DataFrame(newpaths)], ignore_index=True)
    assert paths.id.is_unique and len(paths) == 103
    csv(models.reset_index(), "MODEL_FEATURE_USAGE_MATRIX")
    csv(paths, "PORTFOLIO_EXPERIMENT_USAGE_MATRIX")
    u = pd.read_csv(DOC / "DATASET_UTILIZATION_MATRIX.csv", keep_default_na=False)
    u["supplemental_use"] = "unchanged"
    k = u.local_path == str(Q)
    assert k.sum() == 1
    u.loc[k, "supplemental_use"] = "assumed lags only, no verified PIT"
    u.loc[k, "verified_status"] = "BLOCKED"
    for col in [
        "panel",
        "training",
        "feature_engineering",
        "oos",
        "global_ml",
        "regime_aware_ml",
        "standardized",
    ]:
        u.loc[k, col] = True
    u.loc[k, "features"] = " ".join(FIN)
    u.loc[k, "integrated_path"] = str(OUT / "design.parquet")
    u.loc[k, "status"] = "PARTIALLY_UTILIZED"
    u.loc[k, "scope"] = "Exploratory accounting sensitivity"
    u.loc[k, "processing"] = "balance screen and four assumed calendar delays"
    for name in r["specs"]:
        src = (
            "soft"
            if name.endswith("soft")
            else "all_hmm3"
            if name == "alt_all"
            else "macro_hmm3"
            if name == "alt_macro"
            else "global"
        )
        mask = u.experiments.str.split().apply(lambda v, src=src: src in v)
        if name.startswith("lag"):
            mask |= k
        u.loc[mask, "experiments"] = (u.loc[mask, "experiments"] + " " + name).str.strip()
    csv(u, "DATASET_UTILIZATION_MATRIX")
    print("Verified all supplemental fold keys, features, predictions and allocations")
    return models, paths


def diagnostic(models, paths):
    series = {}
    navs = {}
    detail = []
    importance = []
    for root in [BASE, EXT, OUT]:
        p = pd.read_parquet(root / "predictions.parquet")
        daily = pd.read_parquet(root / "portfolio_nav.parquet")
        a = pd.read_parquet(root / "design.parquet").set_index(KEY)
        for n, g in p[p.monthly].groupby("model"):
            if n in series:
                continue
            obs = g.dropna(subset="target_return")
            rho = obs.groupby("date").apply(
                lambda z: spearmanr(z.score, z.target_return).statistic, include_groups=False
            )
            np.testing.assert_allclose(rho.mean(), models.loc[n, "ic"], atol=1e-12)
            series[n] = rho
            z = daily[(daily.strategy == n) & daily.bps.eq(20)].set_index("date").nav
            navs[n] = z / z.shift(fill_value=1) - 1
            if n not in [
                "global",
                "soft",
                "raw",
                "raw_soft",
                "all_global",
                "all_soft",
                "all_gmm3",
                "all_hmm3",
                "macro_hmm3",
                "alt_macro",
                "alt_all",
            ]:
                continue
            for year, v in g.groupby("year"):
                cols, b = joblib.load(root / f"{n}_{year}.joblib")
                pipe = b["global"]
                x = a.loc[pd.MultiIndex.from_frame(v[KEY]), cols]
                dm = DMatrix(pipe[:-1].transform(x))
                tree = pipe[-1].get_booster()
                contrib = tree.predict(dm, pred_contribs=True)
                np.testing.assert_allclose(contrib.sum(axis=1), v.score, atol=1e-6)
                sh = pd.DataFrame(contrib[:, :-1], index=x.index, columns=cols)
                cen = sh - sh.groupby(level="date").transform("mean")
                for k in cols:
                    importance.append([n, year, k, sh[k].abs().mean(), cen[k].abs().mean()])
                prob = [i for i, c in enumerate(cols) if "_p" in c and c[-1].isdigit()]
                cross = 0
                if prob:
                    interaction = tree.predict(dm, pred_interactions=True)
                    np.testing.assert_allclose(interaction.sum(axis=2), contrib, atol=1e-6)
                    cross = 2 * abs(interaction[:, prob, : len(STOCK)].sum(axis=(1, 2))).mean()
                full = tree.trees_to_dataframe()
                detail.append(
                    dict(
                        model=n,
                        year=year,
                        features=len(cols),
                        splits=(full.Feature != "Leaf").sum(),
                        leaves=(full.Feature == "Leaf").sum(),
                        regime_abs=sh.iloc[:, prob].sum(axis=1).abs().mean(),
                        regime_centered=cen.iloc[:, prob].sum(axis=1).abs().mean(),
                        interaction=cross,
                        ic=rho[rho.index.year == year].mean(),
                    )
                )
    csv(pd.DataFrame(detail), "tree_diagnostics")
    imp = pd.DataFrame(importance, columns=["model", "year", "feature", "absolute", "within_date"])
    csv(imp, "importance")
    out = []
    for n, g in imp.groupby("model"):
        mat = g[g.feature.isin(STOCK)].pivot(index="feature", columns="year", values="within_date")
        out.append([n, mat.corr("spearman").loc[2021, 2024]])
    csv(pd.DataFrame(out, columns=["model", "rank_persistence"]), "stability")
    rows = []
    for n, b in (
        [(f"lag{lag}_{typ}", typ) for lag in LAGS for typ in ["global", "soft"]]
        + [(f"lag{lag}_soft", f"lag{lag}_global") for lag in LAGS]
        + [
            ("alt_macro", "macro_hmm3"),
            ("alt_all", "all_hmm3"),
            ("soft", "global"),
            ("raw_soft", "raw"),
            ("all_soft", "all_global"),
            ("all_gmm3", "all_global"),
            ("all_hmm3", "all_global"),
        ]
    ):
        a, c = navs[n], navs[b]
        assert a.index.equals(c.index) and series[n].index.equals(series[b].index)

        def sr(z):
            return np.sqrt(252) * z.mean() / z.std()

        diff = series[n] - series[b]
        rows.append(
            [
                n,
                b,
                series[n].mean(),
                sr(a),
                diff.mean(),
                *np.quantile(bootstrap(diff, 3), [0.025, 0.975]),
                sr(a) - sr(c),
                *np.quantile(bootstrap(a, 63) - bootstrap(c, 63), [0.025, 0.975]),
                diff[diff.index.year != 2023].mean(),
                sr(a[a.index.year != 2023]) - sr(c[c.index.year != 2023]),
            ]
        )
    csv(
        pd.DataFrame(
            rows,
            columns="model ref ic sharpe delta_ic low_ic high_ic delta_sr low_sr high_sr omit23_ic omit23_sr".split(),
        ),
        "contrasts",
    )
    print("Checked all Rank IC means and fold-specific contribution additivity")
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.metrics import r2_score

    checks = []
    for label, file, cols in [
        ("original", BASE / "regimes.parquet", MACRO[:10]),
        ("expanded", EXT / "expanded/regimes.parquet", MACRO),
    ]:
        states = pd.read_parquet(file)
        for family in ["gmm3", "hmm3"]:
            v = states[states.family == family]
            for y in range(2021, 2025):
                tr = v[v.date.dt.year < y]
                te = v[v.date.dt.year == y]
                ps = ["p0", "p1", "p2"]
                med = tr[cols].median()
                probe = RandomForestRegressor(
                    n_estimators=60, min_samples_leaf=5, random_state=42, n_jobs=1
                ).fit(tr[cols].fillna(med), tr[ps])
                pred = probe.predict(te[cols].fillna(med))
                checks.append(
                    [
                        label,
                        family,
                        y,
                        len(te),
                        *te.state.value_counts().reindex(range(3), fill_value=0),
                        r2_score(te[ps], pred, multioutput="variance_weighted"),
                        abs(te[ps].sum(axis=1) - 1).max(),
                    ]
                )
    csv(
        pd.DataFrame(
            checks, columns="state_set family year days low middle high oos_r2 simplex_error".split()
        ),
        "overlap",
    )


if __name__ == "__main__":
    diagnostic(*check())
