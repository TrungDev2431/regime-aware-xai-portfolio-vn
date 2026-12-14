"""Independent artifact inspection. Run with python -m scripts.usage_check."""

from src.vnresearch.utilization import (
    BASE,
    FLOW,
    EXT,
    MORE,
    STATE,
    MACRO,
    SPECS,
    PRICE,
    LIQ,
    RISK,
    STOCK,
    KEY,
)
from src.vnresearch.audit import sha
from src.vnresearch.data import check_gate
from src.vnresearch.evaluation import interval
from src.vnresearch.comparison import paired_sharpe
from pathlib import Path
import json, joblib, subprocess
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from scipy.special import softmax
from scipy.stats import multivariate_normal
from sklearn.metrics import adjusted_rand_score

NEW = Path("outputs/extended-v11")
DOC = Path("docs/audit")


def branches():
    inv = pd.read_csv("qc/branch_file_inventory.csv")
    pins = json.load(open("config/sources.json"))

    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()

    print(git("branch", "-avv"))
    for b, rev in pins.items():
        # A clean authorized clone can have the pinned objects without remote refs.
        assert rev == git("rev-parse", "--verify", rev + "^{commit}")
        z = inv[inv.branch.eq("origin/" + b)]
        assert len(z) and z.sha.eq(rev).all()
        assert set(z.path) == set(git("ls-tree", "-r", "--name-only", rev).splitlines())
        for r in z.itertuples():
            assert sha(Path("data/snapshots") / b / r.path) == r.sha256
        merged = subprocess.run(["git", "merge-base", "--is-ancestor", rev, "HEAD"]).returncode
        assert merged == int(b != "main")
        print(b, rev, len(z), "files verified. Merged ancestry", not merged)
        if b != "main":
            cherry = git("cherry", "HEAD", rev).splitlines()
            print("Patch equivalence", cherry)
            assert all(i.startswith("+") for i in cherry)
    fixes = pd.read_csv("quant_research_data/_transition_fixes.csv")
    events = pd.read_csv("data/snapshots/qc/src/qc/transition_reconciliation.csv").rename(
        columns={"datetime": "date"}
    )
    pairs = fixes.merge(events, on=KEY, validate="1:1")
    assert len(pairs) == 102
    np.testing.assert_allclose(pairs.factor_x, pairs.factor_y)
    print("QC factors matching local Alpha", len(pairs), "of", len(events))
    pit = pd.read_parquet("data/snapshots/Trung/data/processed/fundamental_pit.parquet")
    assert pit.date_source.eq("regulatory_lag").all()
    print("Accounting dates", pit.date_source.value_counts().to_dict())


def states():
    panel = pd.read_parquet(NEW / "panel.parquet")
    original = pd.read_parquet("data/research/research_panel_core.parquet")
    pd.testing.assert_frame_equal(original, panel[original.columns], check_exact=True)
    m = panel.drop_duplicates("date").iloc[80:]
    t = pd.read_parquet(NEW / "expanded/regimes.parquet")
    for k in ("vxx", "gold", "futures", "flow", "on", "fx", "sp", "dxy", "dji"):
        d = m[k + "_obs"]
        assert ((m.date - d).dt.days.dropna() >= (2 if k == "gold" else 1)).all()
    for fam in ["gmm3", "hmm3"]:
        for year in range(2019, 2025):
            im, sc, model, order, cut = joblib.load(NEW / f"expanded/regime_{fam}_{year}.joblib")
            past = m[m.date.dt.year < year]
            assert past.date.max() == cut
            np.testing.assert_allclose(im.statistics_, past[MACRO].median())
            X = sc.transform(im.transform(m[MACRO]))
            z = X[len(past) : len(m[m.date.dt.year <= year])]
            if fam == "gmm3":
                probs = softmax(
                    np.column_stack(
                        [
                            multivariate_normal.logpdf(z, mu, np.diag(v)) + np.log(w)
                            for mu, v, w in zip(model.means_, model.covariances_, model.weights_)
                        ]
                    ),
                    axis=1,
                )
            else:
                # The last posterior of each prefix has no backward information.
                probs = np.array(
                    [
                        model.predict_proba(X[: i + 1])[-1]
                        for i in range(len(past), len(past) + len(z))
                    ]
                )
            g = t[(t.family == fam) & (t.date.dt.year == year)]
            np.testing.assert_allclose(probs[:, order], g[["p0", "p1", "p2"]], atol=1e-9)
        print(fam, "1500 state vectors checked")
    g = pd.read_parquet(BASE / "regimes.parquet")
    for fam in ["gmm3", "hmm3"]:
        print(
            fam,
            "adjusted Rand vs original",
            adjusted_rand_score(g[g.family == fam].state, t[t.family == fam].state),
        )


def collect(root, models, paths, ics, returns):
    new = root == NEW
    meta = json.load(open(root / ("manifest.json" if new else "run.json")))
    assert meta["parent" if new else "manifest"] == check_gate()
    assert all(sha(k) == v for k, v in meta["artifacts"].items())
    if new:
        assert meta["base"] == sha(BASE / "run.json") and meta["specs"] == SPECS

    def read(name):
        return pd.read_parquet(root / (name + ".parquet"))

    p = read("predictions")
    x = read("design").set_index(KEY)
    folds = pd.read_csv(root / "folds.csv")
    if new:
        baseline = pd.read_csv(BASE / "folds.csv").query("model=='global'")
        columns = [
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
            "params",
        ]
        for _, block in folds.groupby("model"):
            pd.testing.assert_frame_equal(
                block[columns].reset_index(drop=True),
                baseline[columns].reset_index(drop=True),
                check_exact=True,
            )
        print("All extension windows, budgets and sample counts matched stock-only XGBoost")
    daily = read("portfolio_returns")
    weights = read("target_weights")
    pred = pd.read_csv(root / "predictive.csv").set_index("model")
    base = pd.read_parquet(BASE / "predictions.parquet").query("model=='global'")
    common = KEY + ["target_return", "label_end_date", "monthly", "weekly", "execution_date"]
    for name, f in folds.groupby("model"):
        z = p[p.model == name]
        cols = f.features.iloc[0].split()
        assert f.features.nunique() == 1
        if name == "momentum":
            cols = ["momentum"]
        if f.horizon.iloc[0] == 20:
            pd.testing.assert_frame_equal(
                z[common].reset_index(drop=True),
                base[common].reset_index(drop=True),
                check_exact=True,
            )
        for r in f.itertuples():
            q = z[z.year == r.year]
            assert len(q) == r.test_n
            test = x.loc[pd.MultiIndex.from_frame(q[KEY])]
            if name == "momentum":
                hist = x.reset_index().merge(read("targets20"), on=KEY)
                hist = hist[
                    (hist.label_end_date < pd.Timestamp(r.year, 1, 1)) & hist.target_return.notna()
                ]
                scores = test.momentum.fillna(hist.momentum.median())
            else:
                trained, bundle = joblib.load(root / f"{name}_{r.year}.joblib")
                assert trained == cols
                pipe = bundle["global"]
                family = type(pipe[-1]).__name__
                scores = (
                    pipe.predict_proba(test[cols])[:, 1]
                    if name == "logit"
                    else pipe.predict(test[cols])
                )
                for j, expert in bundle.items():
                    if j == "global":
                        continue
                    mask = test.state.eq(j)
                    if mask.any():
                        scores[mask] = expert.predict(test.loc[mask, cols])
            np.testing.assert_allclose(scores, q.score, atol=1e-7, rtol=0)
        labeled = z[z.monthly & z.target_return.notna()]
        corr = labeled.groupby("date").apply(
            lambda a: spearmanr(a.score, a.target_return).statistic, include_groups=False
        )
        np.testing.assert_allclose(corr.mean(), pred.loc[name, "ic"], atol=1e-12)
        ics[name] = corr
        groups = [
            g
            for g, v in {
                "price": PRICE + ["momentum"],
                "liquidity": LIQ,
                "risk": RISK,
                "technical": STOCK[len(PRICE + LIQ + RISK) :],
                "raw state": STATE,
                "flow": FLOW,
                "external": EXT,
                "additional proxies": MORE,
            }.items()
            if set(v) & set(cols)
        ]
        method = "none"
        for c in cols:
            if "_p" in c and c.endswith(("0", "1", "2", "3")):
                method = c.rsplit("_p", 1)[0]
        if name == "hard":
            method = "gmm3 one-hot"
        if name == "separate":
            method = "gmm3 routing"
        if method != "none":
            groups.append(method)
        sources = "Trung/CafeF bars + supplements + dated rosters + Alpha calendar"
        if set(cols) & set(STATE + RISK) or method != "none":
            sources += " + VNINDEX"
        if set(cols) & set(FLOW) or method.startswith("expanded"):
            sources += " + CafeF VNINDEX flow"
        if set(cols) & set(EXT) or method.startswith("expanded"):
            sources += " + Alpha FX/rate/SP500/DXY"
        if set(cols) & set(MORE) or method.startswith("expanded"):
            sources += " + Alpha DJI/VXX/gold/futures volume"
        models[name] = dict(
            experiment_id=name,
            snapshot="DATA v1.1" if new else "DATA v1.0",
            universe="dated eligible VN30",
            train_windows=" | ".join(f.train_start + ".." + f.train_end),
            test_windows=" | ".join(f.test_start + ".." + f.test_end),
            train_n_by_fold=" ".join(f.train_n.astype(str)) if name != "momentum" else "factor only",
            target=("top30% class" if name == "logit" else "forward return"),
            horizon=r.horizon,
            model_family=family if name != "momentum" else "60-session factor",
            regime=method,
            features=" ".join(cols),
            groups=" + ".join(groups),
            sources=sources,
            observations=len(z),
            securities=z.ticker.nunique(),
            predictions=str(root / "predictions.parquet"),
            folds=str(root / "folds.csv"),
            **pred.loc[name].to_dict(),
        )
    for row in pd.read_csv(root / "performance.csv").to_dict("records"):
        n, b = row["strategy"], row["bps"]
        index = n in ["vn30", "vnindex"]
        underlying = n if n in models else n.split("_")[0]
        d = daily[(daily.strategy == n) & (daily.bps == b)]
        if new and n not in SPECS:
            prior = pd.read_parquet(
                BASE / "portfolio_returns.parquet", filters=[("strategy", "==", n), ("bps", "==", b)]
            )
            pd.testing.assert_frame_equal(
                d.reset_index(drop=True), prior.reset_index(drop=True), check_exact=True
            )
            continue
        if b == 20:
            returns[n] = d.set_index("date").return_net
        if not index:
            gaps = []
            w = weights[(weights.strategy == n) & (weights.bps == b)]
            src = "global" if n == "universe" else underlying
            signals = p[(p.model == src) & (p.weekly if n.endswith("_weekly") else p.monthly)]
            signals = signals[
                (signals.date >= p.loc[p.monthly, "date"].min()) & signals.execution_date.notna()
            ]
            k = (
                100
                if n == "universe"
                else 10
                if n.endswith("_10")
                else np.ceil(signals.groupby("date").ticker.transform("size") * 0.2)
                if n.endswith("_20pct")
                else 5
            )
            top = signals[signals["rank"] <= k]
            compare = w.merge(
                top[["signal_date", "ticker", "state", "execution_date"]],
                how="outer",
                on=["signal_date", "ticker", "execution_date"],
                indicator=True,
                validate="1:1",
            )
            assert (compare.loc[compare.target_weight.gt(0), "_merge"] == "both").all()
            if n.endswith(("_minvar", "_inverse")):
                # Only positive or previously held weights enter the ledger. Check zero optima too.
                prices = pd.read_parquet("data/processed/stock_daily_core_clean.parquet").pivot(
                    index="date", columns="ticker", values="adj_close"
                )
                rets = prices.pct_change(fill_method=None)
                for day, group in compare[compare._merge != "left_only"].groupby("signal_date"):
                    hist = rets.loc[:day, group.ticker].tail(60).dropna()
                    v = group.target_weight.fillna(0).to_numpy()
                    if n.endswith("_inverse"):
                        inv = 1 / hist.tail(20).std().clip(lower=0.0001)
                        np.testing.assert_allclose(v, inv / inv.sum())
                    else:
                        cov = hist.cov().to_numpy() * 1e4
                        cov = 0.9 * cov + 0.1 * np.diag(np.diag(cov)) + 0.001 * np.eye(5)
                        grad = cov @ v
                        assert max(v) <= 0.400001
                        # Exact constrained optimum over the five-asset active sets.
                        from itertools import product

                        best = np.inf
                        for flags in product((0, 1, 2), repeat=5):
                            if 1 not in flags or flags.count(2) > 2:
                                continue
                            free = np.flatnonzero(np.array(flags) == 1)
                            trial = np.where(np.array(flags) == 2, 0.4, 0.0)
                            k = len(free)
                            mat = np.ones((k + 1, k + 1))
                            mat[:-1, :-1] = cov[np.ix_(free, free)]
                            mat[-1, -1] = 0
                            trial[free] = np.linalg.solve(
                                mat, np.r_[-(cov @ trial)[free], 1 - trial.sum()]
                            )[:-1]
                            if trial.min() >= -1e-10 and trial.max() <= 0.4 + 1e-10:
                                best = min(best, trial @ cov @ trial)
                        gaps.append(v @ grad - best)
                if gaps:
                    print(n, "maximum objective gap in squared percentage points", max(gaps))
                    assert max(gaps) < 1e-6 and min(gaps) > -1e-9
            else:
                assert not compare._merge.eq("right_only").any()
            y = compare[compare._merge.eq("both")]
            allocation = y.groupby("signal_date").target_weight.sum()
            expected = (
                y.groupby("signal_date").state.first().map({0: 0.4, 1: 0.7, 2: 1.0})
                if n.endswith("_exposure")
                else 1.0
            )
            np.testing.assert_allclose(allocation, expected)
            if not n.endswith(("_minvar", "_inverse")):
                assert y.groupby("signal_date").target_weight.nunique().max() == 1
            else:
                assert w.solver.str.startswith("minvar" if n.endswith("_minvar") else "inverse").all()
        passive = index or n == "universe"
        model = models.get(underlying, {})
        paths.append(
            dict(
                id=f"{n}-{b}",
                source_model="none" if passive else underlying,
                predictions=(
                    "data/processed/market_features.parquet"
                    if index
                    else str(BASE / "predictions.parquet") + " (global eligible rows)"
                    if passive
                    else model["predictions"]
                ),
                universe=n if index else "dated eligible VN30",
                groups="benchmark" if passive else model["groups"],
                weighting="price index"
                if index
                else "inverse volatility"
                if n.endswith("_inverse")
                else "minimum variance"
                if n.endswith("_minvar")
                else "equal",
                top_k="all"
                if passive
                else "ceil 20%"
                if n.endswith("_20pct")
                else 10
                if n.endswith("_10")
                else 5,
                frequency="daily mark" if index else "weekly" if n.endswith("_weekly") else "monthly",
                execution="price ratio" if index else "next session close",
                exposure="40/70/100% GMM3" if n.endswith("_exposure") else "100% target",
                start=d.date.min(),
                end=d.date.max(),
                artifact=str(root / "portfolio_returns.parquet"),
                **row,
            )
        )
    print(root, len(folds), "folds verified", len(pred), "scores checked including controls")


def main():
    branches()
    states()
    models, paths, ics, returns = {}, [], {}, {}
    for root in [BASE, NEW]:
        collect(root, models, paths, ics, returns)
    assert len(models) == 43 and len(paths) == 93
    pd.DataFrame(models.values()).to_csv(DOC / "MODEL_FEATURE_USAGE_MATRIX.csv", index=False)
    pd.DataFrame(paths).to_csv(DOC / "PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv", index=False)
    results = []
    for name, ref in [
        ("price_soft", "price"),
        ("liquid_soft", "liquid"),
        ("risk_soft", "risk"),
        ("flow_soft", "flow"),
        ("external_soft", "external"),
        ("joint_soft", "joint"),
        ("flow", "raw"),
        ("flow_soft", "raw_soft"),
        ("external", "raw"),
        ("external_soft", "raw_soft"),
        ("joint", "raw"),
        ("joint_soft", "raw_soft"),
        ("risk", "price"),
        ("risk_soft", "price_soft"),
        ("raw", "global"),
        ("raw_soft", "soft"),
        ("all_global", "joint"),
        ("all_global", "raw"),
        ("all_soft", "all_global"),
        ("macro_gmm3", "soft"),
        ("macro_hmm3", "hmm3"),
        ("all_gmm3", "all_global"),
        ("all_hmm3", "all_global"),
    ]:
        a, b = returns[name], returns[ref]
        assert a.index.equals(b.index) and ics[name].index.equals(ics[ref].index)
        diff = ics[name] - ics[ref]

        def sr(s):
            return np.sqrt(252) * s.mean() / s.std()

        results.append(
            [
                name,
                ref,
                len(diff),
                diff.mean(),
                *interval(diff),
                len(a),
                sr(a) - sr(b),
                *paired_sharpe(a.values, b.values, 63, 42),
            ]
        )
    pd.DataFrame(
        results,
        columns="model comparator months delta_ic low_ic high_ic days delta_sharpe low_sharpe high_sharpe".split(),
    ).to_csv(DOC / "EXTENDED_CONTRASTS.csv", index=False)
    print("PASS", len(models), len(paths), len(results))


if __name__ == "__main__":
    main()
