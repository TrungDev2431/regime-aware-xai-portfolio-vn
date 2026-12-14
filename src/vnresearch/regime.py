"""Annual expanding cross-fits. Filtered HMM probabilities use only past and current emissions."""

import joblib
import pandas as pd
import numpy as np
from scipy.special import logsumexp
from sklearn.metrics import silhouette_score, davies_bouldin_score, adjusted_rand_score
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.cluster import KMeans
from sklearn.mixture import GaussianMixture
from hmmlearn.hmm import GaussianHMM
from .features import STATE
from .audit import require


def filtered(model, x):
    emission = model._compute_log_likelihood(x)
    alpha = np.log(np.maximum(model.startprob_, 1e-300))
    transition = np.log(np.maximum(model.transmat_, 1e-300))
    result = []
    for e in emission:
        post = alpha + e
        post -= logsumexp(post)
        result.append(np.exp(post))
        alpha = logsumexp(post[:, None] + transition, axis=0)
    return np.asarray(result)


def regime(m, cfg, out, state_columns=STATE):
    m = m[m.date.dt.year <= max(cfg["years"])].iloc[80:].reset_index(drop=True)
    parts = []
    diag = []
    character = []
    for family in cfg["families"]:
        for k in cfg["counts"]:
            last = None
            name = family + str(k)
            for year in range(2019, max(cfg["years"]) + 1):
                train = m.date.dt.year < year
                hist = m[m.date.dt.year <= year]
                n = int(train.sum())
                im = SimpleImputer(strategy="median").fit(m.loc[train, state_columns])
                sc = StandardScaler().fit(im.transform(m.loc[train, state_columns]))
                X = sc.transform(im.transform(hist[state_columns]))
                model = {
                    "gmm": GaussianMixture(
                        k, covariance_type="diag", reg_covar=0.01, n_init=4, random_state=cfg["seed"]
                    ),
                    "kmeans": KMeans(k, n_init=12, random_state=cfg["seed"]),
                    "hmm": GaussianHMM(
                        k,
                        covariance_type="diag",
                        n_iter=150,
                        min_covar=0.01,
                        random_state=cfg["seed"],
                    ),
                }[family]
                model.fit(X[:n])
                if family == "hmm":
                    p = filtered(model, X)
                elif family == "kmeans":
                    p = np.eye(k)[model.predict(X)]
                else:
                    p = model.predict_proba(X)
                require(
                    np.isfinite(p).all() and np.allclose(p.sum(axis=1), 1), "invalid probabilities"
                )
                order = np.argsort(np.average(X[:n, 1, None] * p[:n], axis=0) / p[:n].mean(axis=0))
                p = p[:, order]
                label = p.argmax(axis=1)
                counts = np.bincount(label[:n], minlength=k)
                require(counts.min() > 0, "empty state")
                cutoff = m.date[train].max()
                diag.append(
                    dict(
                        family=name,
                        year=year,
                        cutoff=cutoff,
                        n_train=n,
                        min_days=counts.min(),
                        warning=counts.min() < 20,
                        silhouette=silhouette_score(
                            X[:n], label[:n], sample_size=500, random_state=42
                        ),
                        db=davies_bouldin_score(X[:n], label[:n]),
                        bic=model.bic(X[:n]) if family != "kmeans" else np.nan,
                        aic=model.aic(X[:n]) if family != "kmeans" else np.nan,
                        stability_ari=adjusted_rand_score(last, label[: len(last)])
                        if last is not None
                        else np.nan,
                        likelihood_decrease=(
                            family == "hmm"
                            and len(model.monitor_.history) > 1
                            and model.monitor_.history[-1] < model.monitor_.history[-2]
                        ),
                        converged=model.monitor_.converged
                        if family == "hmm"
                        else getattr(model, "converged_", True),
                    )
                )
                last = label[:n].copy()
                character.append(
                    m.loc[train, state_columns]
                    .assign(state=label[:n])
                    .groupby("state")
                    .mean()
                    .reset_index()
                    .assign(year=year, family=name)
                )
                joblib.dump((im, sc, model, order, cutoff), out / f"regime_{name}_{year}.joblib")
                a = hist.iloc[n:][["date"] + state_columns + ["liquidity"]].copy()
                a["state"] = label[n:]
                a["family"] = name
                a["cutoff"] = cutoff
                for j in range(k):
                    a["p" + str(j)] = p[n:, j]
                parts.append(a)
    t = pd.concat(parts, ignore_index=True)
    t["run"] = t.groupby("family").state.transform(lambda s: s.ne(s.shift()).cumsum())
    t.to_parquet(out / "regimes.parquet")
    pd.DataFrame(diag).to_csv(out / "regime_diagnostics.csv", index=False)
    pd.concat(character).to_csv(out / "training_characteristics.csv", index=False)
    t.groupby(["family", "state", "run"]).size().groupby(level=[0, 1]).agg(
        ["size", "mean", "max"]
    ).to_csv(out / "durations.csv")
    pd.crosstab([t.family, t.state], t.groupby("family").state.shift(-1), normalize="index").to_csv(
        out / "transitions.csv"
    )
    t.groupby(["family", "state"])[state_columns + ["liquidity"]].agg(["mean", "size"]).to_csv(
        out / "state_summary.csv"
    )
    return t
