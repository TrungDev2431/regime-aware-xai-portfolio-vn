"""Matched full-panel controls and independent fitted-feature audit."""

import os

# Apply the frozen single-thread policy before loading NumPy or SciPy.
for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

import joblib
from scipy.stats import spearmanr
from xgboost import DMatrix

from scripts.check_extended import bootstrap
from src.vnresearch.utilization import (
    KEY,
    PROC,
    STOCK,
    P,
    Path,
    data,
    dump,
    evaluation,
    json,
    models,
    np,
    pd,
    portfolio,
    shutil,
    verify,
)

OLD = Path("outputs/disclosure")
OUT = Path("outputs/adversarial")
CORE = Path("outputs/final-core")
DOC = Path("docs/audit/final")
VAL = ["A_log_assets", "A_leverage"]


def scramble(x):
    rng = np.random.default_rng(42)
    z = x.copy()
    pool = []
    bag = []
    last = {}
    for _, g in x.dropna(subset=VAL).groupby("date"):
        arr = g[VAL].to_numpy()
        if len(g) > 1:
            idx = rng.permutation(len(g))
            z.loc[g.index, VAL] = arr[np.roll(idx, 1)[np.argsort(idx)]]
        for i, (ix, row) in enumerate(g.iterrows()):
            sym = row.ticker
            if sym not in last or not np.array_equal(last[sym][0], arr[i]):
                pool.append(arr[i])
                if not bag:
                    bag = rng.permutation(len(pool)).tolist()
                last[sym] = (arr[i], pool[bag.pop()])
            if len(g) == 1:
                z.loc[ix, VAL] = last[sym][1]
    return z[VAL]


def design(bal):
    x = pd.read_parquet(CORE / "design.parquet")
    a = x.merge(bal[KEY + VAL], on=KEY, how="left", validate="1:1")
    a[["random1", "random2"]] = scramble(a)
    a[["absent1", "absent2"]] = a[VAL].isna().astype(int)
    return a


def run(out, bal):
    data.check_gate()
    cfg = json.loads((CORE / "run.json").read_text())["config"]
    a = design(bal)
    if out == OUT:
        ref = pd.read_parquet(OLD / "design.parquet")
        pd.testing.assert_frame_equal(a[KEY + VAL], ref[KEY + VAL])
    out.mkdir()
    a.to_parquet(out / "design.parquet", index=False)
    specs = {
        k + "_" + n: STOCK + p + v
        for n, p in [("global", []), ("soft", P)]
        for k, v in [("F1", VAL), ("F3", ["random1", "random2"]), ("F4", ["absent1", "absent2"])]
    }
    for f in ["targets20", "targets5", "regimes"]:
        shutil.copyfile(CORE / (f + ".parquet"), out / (f + ".parquet"))
    p = models.train(a, {20: pd.read_parquet(out / "targets20.parquet")}, cfg, out, specs)
    core = pd.read_parquet(CORE / "predictions.parquet")
    p = pd.concat([core, p], ignore_index=True)
    p.to_parquet(out / "predictions.parquet", index=False)
    evaluation.evaluate(p, out, cfg)
    portfolio.portfolios(
        p, pd.read_parquet(data.PANEL), pd.read_parquet(PROC / "market_features.parquet"), cfg, out
    )
    print(verify.verify(out))
    dump(out / "manifest.json", {"specs": specs, "artifacts": data.digest_map(out.glob("*.*"))})


def analyze(out, tag):
    rows = []
    usage = []
    effects = []
    feature_order = []
    a = pd.read_parquet(out / "design.parquet")
    y = pd.read_parquet(out / "targets20.parquet")
    merged = a.merge(y, on=KEY, validate="1:1")
    prec = {}
    for n in ["global", "soft"]:
        results = {}
        for label, path, name in [
            ("F0", CORE, n),
            ("F1", out, "F1_" + n),
            ("F2", Path("outputs/placebo"), n),
            ("F3", out, "F3_" + n),
            ("F4", out, "F4_" + n),
        ]:
            d = pd.read_parquet(path / "design.parquet")
            p = (
                pd.read_parquet(path / "predictions.parquet")
                .query("model==@name")
                .reset_index(drop=True)
            )
            if label == "F1" and out == OUT:
                previous = pd.read_parquet(OLD / "predictions.parquet")
                old = previous[previous.model == "strict_" + n].reset_index(drop=True)
                pd.testing.assert_frame_equal(p[KEY], old[KEY])
                np.testing.assert_array_equal(p.score, old.score)
            if label == "F0":
                base = p
            pd.testing.assert_frame_equal(
                p[KEY + ["execution_date", "target_return", "target_class", "monthly", "year"]],
                base[KEY + ["execution_date", "target_return", "target_class", "monthly", "year"]],
                check_exact=True,
            )
            f = pd.read_csv(path / "folds.csv").query("model==@name")
            cols_check = [
                "train_start",
                "train_end",
                "last_label",
                "train_n",
                "test_n",
                "year",
                "valid_n",
                "params",
            ]
            if label == "F0":
                fold = f[cols_check].reset_index(drop=True)
            pd.testing.assert_frame_equal(f[cols_check].reset_index(drop=True), fold)
            for year, g in p.groupby("year"):
                cols, b = joblib.load(path / f"{name}_{year}.joblib")
                pipe = b["global"]
                size = len(STOCK) + (3 if n == "soft" else 0)
                assert cols[:size] == STOCK + ([] if n == "global" else P)
                assert len(cols) == size + (0 if label == "F0" else 2)
                assert list(pipe.feature_names_in_) == cols
                train = merged[models.split(merged, pd.Timestamp(year, 1, 1))]
                assert len(train) == int(f[f.year == year].train_n.iloc[0])
                x = train[KEY].merge(d, on=KEY, validate="1:1")[cols]
                test = g[KEY].merge(d, on=KEY, validate="1:1")[cols]
                xt = pipe[:-1].transform(x)
                xtest = pipe[:-1].transform(test)
                assert xt.shape == x.shape and np.isfinite(xt).all()
                np.testing.assert_allclose(
                    xt,
                    ((x.fillna(x.median()).fillna(0) - pipe[1].mean_) / pipe[1].scale_).values,
                    atol=1e-9,
                )
                model = pipe[-1]
                fitted = model.predict(xtest)
                np.testing.assert_array_equal(fitted, g.score)
                boost = model.get_booster()
                trees = boost.trees_to_dataframe()
                sh = boost.predict(DMatrix(xtest), pred_contribs=True)
                np.testing.assert_allclose(sh.sum(axis=1), g.score, atol=1e-6)
                feature_order.append(
                    [
                        n,
                        label,
                        year,
                        " ".join(cols),
                        len(train),
                        len(g),
                        model.random_state,
                        model.colsample_bytree,
                        model.n_estimators,
                        model.max_depth,
                    ]
                )
                for i in range(size, len(cols)):
                    k = cols[i]
                    match = trees[trees.Feature == f"f{i}"]
                    changed = xtest.copy()
                    changed[:, i] = xt[:, i].max()
                    hi = model.predict(changed)
                    changed[:, i] = xt[:, i].min()
                    lo = model.predict(changed)
                    usage.append(
                        [
                            n,
                            label,
                            year,
                            k,
                            i,
                            x[k].count(),
                            x[k].nunique(),
                            train.loc[x[k].notna().values, "ticker"].nunique(),
                            test[k].count(),
                            pipe[0].statistics_[i],
                            x[k].var(),
                            xt[:, i].var(),
                            np.unique(xt[:, i]).size,
                            len(match),
                            match.Tree.nunique(),
                            match.Gain.sum(),
                            abs(sh[:, i]).mean(),
                            np.count_nonzero(hi != lo),
                        ]
                    )
            daily = (
                pd.read_parquet(path / "portfolio_returns.parquet")
                .query("strategy==@name and bps==20")
                .set_index("date")
            )
            w = pd.read_parquet(path / "target_weights.parquet").query(
                "strategy==@name and bps==20 and target_weight>0"
            )
            chosen = set(zip(w.signal_date, w.ticker))
            ranks = p.groupby("date").score.rank(method="first", ascending=False)
            np.testing.assert_array_equal(ranks, p["rank"])
            top = p[p.monthly & p.execution_date.notna() & ranks.le(5)]
            assert chosen == set(zip(top.date, top.ticker)) and len(chosen) == 235
            valid = p[p.monthly].dropna(subset="target_return")
            ic = valid.groupby("date").apply(
                lambda z: spearmanr(z.score, z.target_return).statistic, include_groups=False
            )
            sr = np.sqrt(252) * daily.return_net.mean() / daily.return_net.std()
            rec = pd.read_csv(path / "performance.csv").query("strategy==@name and bps==20").iloc[0]
            np.testing.assert_allclose(
                [sr, daily.turnover.mean() * 252], [rec.sharpe, rec.annual_turnover]
            )
            np.testing.assert_allclose(
                ic.mean(), pd.read_csv(path / "predictive.csv").query("model==@name").ic
            )
            results[label] = (p, ic, daily, chosen, sr, top.target_class.mean())
        results["F5"] = results["F0"]
        p1, i1, d1, w1, s1, _ = results["F1"]
        for label, (p, ic, daily, w, sr, precision) in results.items():
            assert i1.index.equals(ic.index) and daily.index.equals(d1.index)
            delta = (p.score - p1.score).abs()
            rows.append(
                [
                    n,
                    label,
                    len(p),
                    delta.ne(0).sum(),
                    delta.mean(),
                    delta.max(),
                    (p["rank"] != p1["rank"]).sum(),
                    len(w1 - w),
                    ic.mean(),
                    precision,
                    sr,
                    daily.turnover.mean() * 252,
                    daily.cost.sum(),
                ]
            )
            effects.append(
                [
                    n,
                    label,
                    (i1 - ic).mean(),
                    *np.quantile(bootstrap(i1 - ic, 3), [0.025, 0.975]),
                    s1 - sr,
                    *np.quantile(
                        bootstrap(d1.return_net, 63) - bootstrap(daily.return_net, 63), [0.025, 0.975]
                    ),
                ]
            )
        prec[n] = results["F1"]
    for name, ls, cols in [
        (
            "controls",
            rows,
            "family control scores changed_scores mean_abs max_abs changed_ranks replaced_positions ic precision5 sharpe turnover cumulative_fee",
        ),
        (
            "usage",
            usage,
            "family control year feature position train_present unique_raw tickers test_present median raw_variance scaled_variance unique_scaled splits trees gain mean_abs_shap changed_min_max",
        ),
        ("effects", effects, "family control delta_ic low_ic high_ic delta_sr low_sr high_sr"),
        (
            "order",
            feature_order,
            "family control year columns train test seed colsample rounds depth",
        ),
    ]:
        pd.DataFrame(ls, columns=cols.split()).to_csv(DOC / f"{tag}_{name}.csv", index=False)
    print(tag, "passed")


if __name__ == "__main__":
    bal = pd.read_parquet(PROC / "fundamental_pit_verified.parquet").rename(
        columns={"log_assets": VAL[0], "leverage": VAL[1]}
    )
    run(OUT, bal)
    analyze(OUT, "original")
