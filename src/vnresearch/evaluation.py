"""Cross-sectional evaluation, fold-specific TreeSHAP and distribution diagnostics."""

import joblib
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
)
from xgboost import DMatrix
from .features import STOCK, PRICE, RISK, LIQ, TECH, split
from .audit import require, KEY


def interval(values, seed=42, length=3):
    x = np.asarray(values)
    rng = np.random.default_rng(seed)
    starts = rng.integers(len(x), size=(2000, (len(x) + length - 1) // length))
    ix = (starts[:, :, None] + np.arange(length)) % len(x)
    return np.quantile(x[ix.reshape(2000, -1)[:, : len(x)]].mean(axis=1), [0.025, 0.975])


def evaluate(p, out, cfg):
    a = p.loc[p.monthly].copy()
    rows = []
    for (name, date), group in a.groupby(["model", "date"]):
        z = group.dropna(subset=["target_return"])
        k = cfg["top_k"]
        best = group[group["rank"] <= k]
        ic = z.score.rank().corr(z.target_return.rank()) if z.score.nunique() > 1 else np.nan
        rows.append(
            dict(
                date=date,
                model=name,
                state=group.state.iloc[0],
                year=date.year,
                n=len(z),
                censored=len(group) - len(z),
                ic=ic,
                precision=best.target_class.mean() if best.target_class.notna().all() else np.nan,
                decile=group.loc[group["rank"] <= np.ceil(len(group) * 0.1), "target_return"].mean(),
            )
        )
    ic = pd.DataFrame(rows)
    ic.to_csv(out / "ic.csv", index=False)
    res = []
    for name, z in a.dropna(subset="target_return").groupby("model"):
        r = ic[ic.model == name]
        v = r.ic.dropna()
        lo, hi = interval(v, cfg["seed"])
        row = dict(
            model=name,
            n=len(z),
            dates=len(v),
            ic=v.mean(),
            ir=v.mean() / v.std(),
            low=lo,
            high=hi,
            precision5=r.precision.mean(),
            decile=r.decile.mean(),
        )
        if name == "logit":
            y = z.target_class
            q = z.score >= 0.5
            row.update(
                precision=precision_score(y, q, zero_division=0),
                recall=recall_score(y, q),
                f1=f1_score(y, q),
                roc_auc=roc_auc_score(y, z.score),
                pr_auc=average_precision_score(y, z.score),
            )
        elif name != "momentum":
            err = z.target_return - z.score
            row.update(
                mae=err.abs().mean(),
                rmse=np.sqrt((err**2).mean()),
                r2=1 - (err**2).sum() / ((z.target_return - z.target_return.mean()) ** 2).sum(),
            )
        res.append(row)
    pd.DataFrame(res).to_csv(out / "predictive.csv", index=False)
    for col in ["state", "year"]:
        ic.groupby(["model", col]).agg(
            ic=("ic", "mean"),
            n=("ic", "count"),
            precision=("precision", "mean"),
            decile=("decile", "mean"),
        ).to_csv(out / f"ic_{col}.csv")
    pairs = ic.pivot(index="date", columns="model", values="ic")
    contrasts = []
    for left, right in [("soft", "global"), ("raw_soft", "raw"), ("soft", "raw")]:
        if left not in pairs or right not in pairs:
            continue
        d = (pairs[left] - pairs[right]).dropna()
        low, high = interval(d, cfg["seed"])
        contrasts.append(dict(left=left, right=right, n=len(d), delta=d.mean(), low=low, high=high))
    pd.DataFrame(contrasts).to_csv(out / "contrasts.csv", index=False)


def psi(base, test):
    edges = np.unique(np.quantile(base, np.linspace(0, 1, 11)))
    if len(edges) < 2:
        return np.nan
    edges[0], edges[-1] = -np.inf, np.inf

    def mass(x):
        w = np.histogram(x, edges)[0] + 0.5
        return w / w.sum()

    p, q = mass(base), mass(test)
    return ((q - p) * np.log(q / p)).sum()


def explain(a, p, y, cfg, out):
    sh = []
    drift = []
    signals = []
    data = a.merge(y, on=KEY, validate="1:1")
    for year in cfg["years"]:
        train = data[split(data, pd.Timestamp(year, 1, 1))]
        test = data[data.date.dt.year.eq(year) & data.monthly]
        for col in STOCK:
            left = train[col].dropna()
            right = test[col].dropna()
            drift.append(
                dict(
                    year=year,
                    feature=col,
                    psi=psi(left, right),
                    ks=ks_2samp(left, right).statistic,
                    train_n=len(left),
                    test_n=len(right),
                )
            )
        for date, z in test.dropna(subset="target_return").groupby("date"):
            corr = z[STOCK].rank().corrwith(z.target_return.rank())
            signals.append(
                corr.rename("ic")
                .rename_axis("feature")
                .reset_index()
                .assign(year=year, state=z.state.iloc[0], date=date)
            )
        for name in ["global", "soft"]:
            cols, bundle = joblib.load(out / f"{name}_{year}.joblib")
            pipe = bundle["global"]
            contrib = (
                pipe[-1]
                .get_booster()
                .predict(DMatrix(pipe[:-1].transform(test[cols])), pred_contribs=True)
            )
            score = (
                p[p.model.eq(name) & p.year.eq(year) & p.monthly]
                .set_index(KEY)
                .score.reindex(pd.MultiIndex.from_frame(test[KEY]))
            )
            require(np.allclose(contrib.sum(axis=1), score, atol=1e-6), "TreeSHAP additivity")
            attr = pd.DataFrame(contrib[:, :-1], columns=cols, index=test.index)
            attr = attr.join(test[KEY + ["state"]]).assign(
                year=year, model=name, base=contrib[:, -1], score=score.values
            )
            sh.append(
                attr.melt(
                    id_vars=KEY + ["state", "year", "model", "base", "score"],
                    var_name="feature",
                    value_name="shap",
                )
            )
    shap = pd.concat(sh, ignore_index=True)
    shap["abs"] = shap.shap.abs()
    groups = {
        v: g
        for g, cols in zip(["Price", "Risk", "Liquidity", "Technical"], [PRICE, RISK, LIQ, TECH])
        for v in cols
    }
    shap["group"] = shap.feature.map(groups).fillna("Regime")
    shap.to_parquet(out / "shap.parquet", index=False)
    shap.groupby(["model", "group"]).apply(
        lambda g: g.groupby(KEY).shap.sum().abs().mean(), include_groups=False
    ).rename("mean_abs_group_sum").to_csv(out / "group_attribution.csv")
    shap.groupby(["model", "feature"])["abs"].mean().to_csv(out / "importance.csv")
    signals = pd.concat(signals)
    signals.to_csv(out / "feature_ic.csv", index=False)
    for dim in ["year", "state"]:
        z = shap.groupby(["model", dim, "feature"])["abs"].mean().reset_index()
        z["rank"] = z.groupby(["model", dim])["abs"].rank(ascending=False)
        z = z.merge(
            signals.groupby([dim, "feature"]).ic.mean().reset_index(), on=[dim, "feature"], how="left"
        )
        if dim == "year":
            z = z.merge(pd.DataFrame(drift), on=["year", "feature"], how="left")
            soft = z[z.model.eq("soft")].pivot(index="feature", columns="year", values="rank")
            soft.corr(method="spearman").to_csv(out / "rank_stability.csv")
        z.to_csv(out / f"importance_{dim}.csv", index=False)
