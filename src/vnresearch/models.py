"""Paired specifications, fixed hyperparameters, and purged temporal fits."""

import time
import joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
from .features import STOCK, STATE, EXT, PRICE, RISK, LIQ, split
from .audit import KEY, require


def variants(cfg):
    base = {"global": STOCK, "soft": STOCK + ["gmm3_p" + str(i) for i in range(3)]}
    if not cfg["full"]:
        return base
    v = {
        **base,
        "price": PRICE,
        "liquid": PRICE + LIQ,
        "risk": PRICE + LIQ + RISK,
        "raw": STOCK + STATE,
        "raw_soft": base["soft"] + STATE,
        "external": STOCK + STATE + EXT,
        "flow": STOCK + STATE + ["flow_z", "ratio"],
        "hard": STOCK + ["hard0", "hard1", "hard2"],
    }
    for name in ("separate", "ols", "logit", "forest", "lightgbm", "momentum"):
        v[name] = STOCK
    for name in ("gmm2", "gmm4", "hmm3", "kmeans3"):
        v[name] = STOCK + [name + "_p" + str(j) for j in range(int(name[-1]))]
    for suffix in ("depth2", "depth4", "seed7", "rolling", "h5"):
        for name, cols in base.items():
            v[name + "_" + suffix] = cols
    return v


def estimator(name, cfg):
    opt = dict(
        random_state=7 if name.endswith("seed7") else cfg["seed"],
        n_jobs=1,
        n_estimators=cfg["rounds"],
    )
    if name == "ols":
        model = LinearRegression()
    elif name == "logit":
        model = LogisticRegression(max_iter=500, random_state=cfg["seed"])
    elif name == "forest":
        model = RandomForestRegressor(**opt, max_depth=6, min_samples_leaf=30, max_features=0.6)
    elif name == "lightgbm":
        model = LGBMRegressor(**opt, num_leaves=8, learning_rate=cfg["rate"], verbosity=-1)
    else:
        model = XGBRegressor(
            **opt,
            max_depth=int(name[-1]) if "_depth" in name else cfg["depth"],
            learning_rate=cfg["rate"],
            subsample=0.85,
            colsample_bytree=0.9,
            tree_method="hist",
        )
    return make_pipeline(
        SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(), model
    )


def scored(pipe, x, name):
    if name == "logit":
        return pipe.predict_proba(x)[:, 1]
    return pipe.predict(x)


def assemble(f, m, t):
    optional = [c for c in ("flow_z", "ratio") if c in m]
    a = f.merge(m[["date"] + STATE + EXT + optional], on="date", validate="m:1")
    for fam, z in t.groupby("family"):
        cols = ["p" + str(i) for i in range(int(fam[-1]))]
        p = z.set_index("date")[cols].add_prefix(fam + "_")
        if fam == "gmm3":
            p["state"] = z.set_index("date").state
        a = a.join(p, on="date", validate="m:1")
    a = a[a.state.notna()].copy()
    for j in range(3):
        a["hard" + str(j)] = a.state.eq(j).astype(int)
    dates = m.date
    a["monthly"] = a.date.isin(dates.groupby(dates.dt.to_period("M")).max())
    a["weekly"] = a.date.isin(dates.groupby(dates.dt.to_period("W-FRI")).max())
    return a


def train(a, labels, cfg, out, specifications=None):
    rows = []
    folds = []
    for name, features in (variants(cfg) if specifications is None else specifications).items():
        if name == "flow" and not set(features).issubset(a.columns):
            continue
        h = 5 if name.endswith("_h5") else cfg["horizon"]
        data = a.merge(labels[h], on=KEY, validate="1:1")
        require(not set(features) & set(labels[h]), "target leakage")
        target = "target_class" if name == "logit" else "target_return"
        for year in cfg["years"]:
            tic = time.monotonic()
            start = pd.Timestamp(year, 1, 1)
            validation = start - pd.DateOffset(months=3)
            rolling = name.endswith("rolling")
            train = data[split(data, start, rolling)]
            inner = data[split(data, validation, rolling)]
            valid = train[train.date >= validation]
            test = data[data.date.dt.year.eq(year) & (data.monthly | data.weekly)]
            require(
                train.label_end_date.max() < test.date.min()
                and inner.label_end_date.max() < valid.date.min(),
                "purge",
            )
            pred = test[
                list(labels[h].columns) + ["sector", "state", "monthly", "weekly", "vol20"]
            ].copy()
            pred["model"] = name
            pred["year"] = year
            fallback = []
            if name == "momentum":
                pred["score"] = test.momentum.fillna(train.momentum.median())
                loss = np.nan
            else:
                pipe = estimator(name, cfg)
                pipe.fit(inner[features], inner[target])
                diagnostics = scored(pipe, valid[features], name)
                if name == "separate":
                    for j, sub in inner.groupby("state"):
                        sel = valid.state.eq(j)
                        if sub.date.nunique() >= 60 and sel.any():
                            local = estimator(name, cfg).fit(sub[features], sub[target])
                            diagnostics[sel.to_numpy()] = local.predict(valid.loc[sel, features])
                loss = float(np.mean((diagnostics - valid[target]) ** 2))
                pipe.fit(train[features], train[target])
                pred["score"] = scored(pipe, test[features], name)
                bundle = {"global": pipe}
                if name == "separate":
                    for j in range(3):
                        sub = train[train.state.eq(j)]
                        sel = test.state.eq(j)
                        if sub.date.nunique() < 60:
                            fallback.append(j)
                            continue
                        local = estimator(name, cfg).fit(sub[features], sub[target])
                        bundle[j] = local
                        if sel.any():
                            pred.loc[sel, "score"] = local.predict(test.loc[sel, features])
                joblib.dump((features, bundle), out / f"{name}_{year}.joblib", compress=2)
            require(np.isfinite(pred.score).all(), "scores")
            rows.append(pred)
            folds.append(
                dict(
                    model=name,
                    year=year,
                    horizon=h,
                    train_start=train.date.min(),
                    train_end=train.date.max(),
                    last_label=train.label_end_date.max(),
                    inner_last_label=inner.label_end_date.max(),
                    inner_n=len(inner),
                    val_start=valid.date.min(),
                    val_end=valid.date.max(),
                    validation_loss=loss,
                    train_n=len(train),
                    valid_n=len(valid),
                    test_n=len(test),
                    test_start=test.date.min(),
                    test_end=test.date.max(),
                    fallback=str(fallback),
                    features=" ".join(features),
                    seconds=time.monotonic() - tic,
                    status="PASS_WITH_LIMITATIONS",
                    params=str(pipe[-1].get_params()) if name != "momentum" else "60 sessions",
                )
            )
        print("trained", name, flush=True)
    p = pd.concat(rows, ignore_index=True)
    p["rank"] = p.groupby(["model", "date"]).score.rank(ascending=False, method="first")
    p.to_parquet(out / "predictions.parquet", index=False)
    p[["model", "date", "ticker", "rank", "score", "sector", "state"]].to_parquet(
        out / "rankings.parquet", index=False
    )
    pd.DataFrame(folds).to_csv(out / "folds.csv", index=False)
    return p
