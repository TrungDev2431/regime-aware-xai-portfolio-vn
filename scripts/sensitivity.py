"""Exploratory sidecar only. Never overwrite a baseline or promote fiscal assumptions."""

from src.vnresearch.utilization import BASE, MACRO, FULL, P, STOCK
from src.vnresearch import data, models, regime, evaluation, portfolio, verify
from src.vnresearch.audit import dump, sha, KEY, PROC
from hmmlearn.hmm import GaussianHMM
from pathlib import Path
import json, sys, joblib, copy, shutil, time, subprocess
import numpy as np
import pandas as pd

EXT = Path("outputs/extended-v11")
OUT = Path("outputs/sensitivity")
Q = Path("data/snapshots/Trung/data/processed/fundamental_pit.parquet")
DOC = Path("docs/audit")
LAGS = [60, 90, 120, 180]
FIN = ["profit_assets", "liabilities_assets", "log_assets", "growth_assets"]
ALT = ["alt_p0", "alt_p1", "alt_p2"]


def accounts(q):
    q = q.copy()
    q.period_end = q.period_end.astype("datetime64[ns]")
    assert not q.duplicated(["ticker", "period_end"]).any()
    a = q.total_assets
    valid = (
        a.gt(0)
        & ((a - q.total_liabilities - q.total_equity).abs() / a).le(0.001)
        & q.period_end.dt.to_period("Q").astype(str).eq(q.fiscal_period)
    )
    a = a.where(valid)
    q["profit_assets"] = q.net_income / a
    q["liabilities_assets"] = q.total_liabilities / a
    q["log_assets"] = np.log(a)
    prior = a.set_axis(pd.MultiIndex.from_arrays([q.ticker, q.period_end + pd.DateOffset(years=1)]))
    q["growth_assets"] = (
        a / prior.reindex(pd.MultiIndex.from_frame(q[["ticker", "period_end"]])).values - 1
    )
    print("balance screen", valid.sum(), len(q))
    return q[["ticker", "period_end"] + FIN]


def lagged(keys, q, n):
    z = data.asof(
        keys, q.assign(assumed=q.period_end + pd.Timedelta(days=n)), "assumed", by="ticker", days=120
    )
    assert (z.assumed.isna() | (z.date > z.assumed)).all()
    return z.rename(columns={c: f"{c}_{n}" for c in FIN + ["period_end", "assumed"]})


def change(a, b):
    return max(
        float(np.max(abs(getattr(a, c) - getattr(b, c))))
        for c in ["means_", "covars_", "startprob_", "transmat_"]
    )


def hmm(panel, out):
    im, sc, orig, order, cut = joblib.load(EXT / "expanded/regime_hmm3_2023.joblib")
    m = panel.drop_duplicates("date").iloc[80:].query("date<'2024-01-01'")
    x = sc.transform(im.transform(m[MACRO]))
    train = x[m.date <= cut]
    assert len(train) == 1169
    rows = []

    def inspect(model, label):
        nxt = copy.deepcopy(model)
        stats, _ = nxt._do_estep(train, [len(train)])
        nxt._do_mstep(stats)
        p = regime.filtered(model, x)
        assert np.isfinite(model.means_).all() and np.all(model._covars_ > 0)
        for dist in [model.startprob_, model.transmat_, p]:
            assert (dist >= 0).all()
            np.testing.assert_allclose(dist.sum(axis=-1), 1, atol=1e-9)
        idx = np.argsort(
            np.average(x[: len(train), 1, None] * p[: len(train)], axis=0)
            / p[: len(train)].mean(axis=0)
        )
        test = p[len(train) :, idx]
        rows.append(
            dict(
                fit=label,
                ll=model.score(train),
                next_ll=nxt.score(train),
                max_change=change(nxt, model),
                min_variance=model._covars_.min(),
                min_train_mass=p[: len(train)].sum(axis=0).min(),
            )
        )
        return test

    base = inspect(orig, "original")
    z = copy.deepcopy(orig)
    for i in range(500):
        prev = copy.deepcopy(z)
        stats, _ = z._do_estep(train, [len(train)])
        z._do_mstep(stats)
        if change(prev, z) < 1e-7:
            break
    print("extra EM steps", i + 1)
    alt = GaussianHMM(**{**orig.get_params(), "random_state": 7, "n_iter": 500, "tol": 1e-6}).fit(
        train
    )
    for model, name in [(z, "continued"), (alt, "seed7")]:
        test = inspect(model, name)
        rows[-1].update(
            flips=int((base.argmax(1) != test.argmax(1)).sum()),
            mean_abs_change=abs(base - test).mean(),
            delta_from_orig=change(orig, model),
        )
    pd.DataFrame(rows).to_csv(out / "hmm.csv", index=False)
    joblib.dump((z, alt), out / "hmm.joblib")
    t = (
        pd.read_parquet(EXT / "expanded/regimes.parquet")
        .query("family=='hmm3'")
        .set_index("date")[["p0", "p1", "p2"]]
    )
    mask = t.index.year == 2023
    np.testing.assert_allclose(t.loc[mask], base)
    t.loc[mask] = test
    t.columns = ALT
    return t


def run(out):
    start = time.monotonic()
    gate = data.check_gate()
    meta = json.load(open(EXT / "manifest.json"))
    assert meta["parent"] == gate and meta["base"] == sha(BASE / "run.json")
    for r in [meta, json.load(open(BASE / "run.json"))]:
        assert all(sha(k) == v for k, v in r["artifacts"].items())
    cfg = meta["config"]
    out.mkdir()
    panel = pd.read_parquet(EXT / "panel.parquet")
    a = pd.read_parquet(EXT / "design.parquet").join(hmm(panel, out), on="date", validate="m:1")
    q = accounts(pd.read_parquet(Q))
    specs = {}
    for n in LAGS:
        a = a.merge(lagged(a[KEY], q, n), on=KEY, how="left", validate="1:1")
        for model, cols in [("global", STOCK), ("soft", STOCK + P)]:
            specs[f"lag{n}_{model}"] = cols + [f"{k}_{n}" for k in FIN]
    specs.update(alt_macro=STOCK + ALT, alt_all=FULL + ALT)
    a.to_parquet(out / "design.parquet", index=False)
    for file in ["targets5", "targets20", "regimes"]:
        shutil.copyfile(BASE / (file + ".parquet"), out / (file + ".parquet"))
    p = models.train(a, {20: pd.read_parquet(out / "targets20.parquet")}, cfg, out, specs)
    controls = pd.read_parquet(BASE / "predictions.parquet").query("model in ['global','soft']")
    p = pd.concat([controls, p], ignore_index=True)
    p.to_parquet(out / "predictions.parquet", index=False)
    evaluation.evaluate(p, out, cfg)
    portfolio.portfolios(p, panel, pd.read_parquet(PROC / "market_features.parquet"), cfg, out)
    print(verify.verify(out))
    dump(
        out / "manifest.json",
        dict(
            classification="assumed reporting lag and exploratory HMM stress",
            base=gate,
            extension=sha(EXT / "manifest.json"),
            fiscal=sha(Q),
            cfg=cfg,
            specs=specs,
            commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            seconds=time.monotonic() - start,
            code=data.digest_map(
                [
                    Path(__file__),
                    DOC / "SENSITIVITY_PROTOCOL.md",
                    *Path("src/vnresearch").glob("*.py"),
                ]
            ),
            packages=subprocess.check_output(
                [sys.executable, "-m", "pip", "freeze"], text=True
            ).splitlines(),
            artifacts=data.digest_map(out.glob("*")),
        ),
    )


if __name__ == "__main__":
    run(OUT)
