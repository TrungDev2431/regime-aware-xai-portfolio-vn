"""Exploratory supplement. Run with python -m src.vnresearch.utilization NAME."""

import os

for var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[var] = "1"
import json, sys, time, subprocess, shutil
from pathlib import Path
import pandas as pd
import numpy as np
from . import data, models, regime, portfolio, evaluation, verify
from .features import STATE, STOCK, PRICE, LIQ, RISK, EXT
from .audit import alpha, sha, dump, PROC, KEY

BASE = Path("outputs/replay-full")
FLOW = ["flow_z", "ratio"]
MORE = ["dji_change", "vxx_change", "gold_change", "futures_volume_z", "net_volume_ratio"]
P = ["gmm3_p" + str(i) for i in range(3)]
MACRO = STATE + EXT + MORE + FLOW
FULL = STOCK + MACRO
SPECS = {
    "price_soft": PRICE + P,
    "liquid_soft": PRICE + LIQ + P,
    "risk_soft": PRICE + LIQ + RISK + P,
    "flow_soft": STOCK + STATE + FLOW + P,
    "external_soft": STOCK + STATE + EXT + P,
    "joint": STOCK + STATE + EXT + FLOW,
    "joint_soft": STOCK + STATE + EXT + FLOW + P,
    "all_global": FULL,
    "all_soft": FULL + P,
}
for fam in ("gmm3", "hmm3"):
    prob = ["expanded_" + fam + "_p" + str(i) for i in range(3)]
    SPECS["macro_" + fam] = STOCK + prob
    SPECS["all_" + fam] = FULL + prob


def augment(m):
    # Only prior calendar dates. Gold gets an extra calendar day for provider timezone uncertainty.
    for k, path, delay in [
        ("vxx", "03_index_global/vxx", 0),
        ("gold", "04_commodity/xauusd", 1),
        ("futures", "02_index_vn/vn30f1m_raw", 0),
    ]:
        a = alpha(path)
        assert a.date.is_monotonic_increasing and a.date.is_unique
        field = "volume" if k == "futures" else "close"
        assert a[field].gt(0).all()
        a = a[a.date.dt.weekday < 5].copy()
        obs = k + "_obs"
        val = k + "_input"
        a[obs] = a.date.astype("datetime64[ns]")
        a[k + "_cut"] = a[obs] + pd.Timedelta(days=delay)
        a[val] = a[field]
        m = data.asof(m, a[[k + "_cut", obs, val]], k + "_cut")
        if k == "futures":
            roll = m[val].rolling(20)
            m["futures_volume_z"] = (m[val] - roll.mean()) / roll.std()
        else:
            m[k + "_change"] = m[val].pct_change(fill_method=None)
    f = pd.read_parquet(PROC / "foreign_flow.parquet").set_index("date")
    m["net_volume_ratio"] = m.flow_obs.map(f.net_volume / (f.KLMua + f.KLBan).replace(0, np.nan))
    assert all((m[c].isna() | (m[c] < m.date)).all() for c in m.filter(regex="_obs$"))
    assert np.isfinite(m[MACRO].dropna().values).all() and m[MACRO].count().min() > 900
    return m


def run(out):
    start = time.monotonic()
    key = data.check_gate()
    base = json.loads((BASE / "run.json").read_text())
    assert base["manifest"] == key and all(sha(k) == v for k, v in base["artifacts"].items())
    cfg = base["config"]
    out.mkdir()
    m = augment(pd.read_parquet(PROC / "market_features.parquet"))
    x = pd.read_parquet(data.PANEL)
    extra = [c for c in m if c not in x]
    panel = x.merge(m[["date"] + extra], on="date", validate="m:1")
    pd.testing.assert_frame_equal(x, panel[x.columns])
    panel.to_parquet(out / "panel.parquet", index=False)
    sub = out / "expanded"
    sub.mkdir()
    t = regime.regime(m, {**cfg, "families": ["gmm", "hmm"], "counts": [3]}, sub, MACRO)
    a = pd.read_parquet(BASE / "design.parquet").merge(m[["date"] + MORE], on="date", validate="m:1")
    for fam, g in t.groupby("family"):
        a = a.join(
            g.set_index("date")[["p0", "p1", "p2"]].add_prefix("expanded_" + fam + "_"),
            on="date",
            validate="m:1",
        )
    a.to_parquet(out / "design.parquet", index=False)
    for file in ["targets5", "targets20", "regimes"]:
        shutil.copyfile(BASE / (file + ".parquet"), out / (file + ".parquet"))
    p = models.train(a, {20: pd.read_parquet(out / "targets20.parquet")}, cfg, out, SPECS)
    old = pd.read_parquet(BASE / "predictions.parquet")
    ref = old[old.model.isin(["global", "soft"])]
    p = pd.concat([ref, p], ignore_index=True)
    p.to_parquet(out / "predictions.parquet", index=False)
    p[KEY + ["model", "score", "rank"]].to_parquet(out / "rankings.parquet", index=False)
    evaluation.evaluate(p, out, cfg)
    portfolio.portfolios(p, x, m, cfg, out)
    print(verify.verify(out))
    dump(
        out / "manifest.json",
        dict(
            version="DATA v1.1 exploratory",
            parent=key,
            base=sha(BASE / "run.json"),
            config=cfg,
            commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            packages=subprocess.check_output(
                [sys.executable, "-m", "pip", "freeze"], text=True
            ).splitlines(),
            inputs=MACRO,
            specs=SPECS,
            seconds=time.monotonic() - start,
            code=data.digest_map(Path("src/vnresearch").glob("*.py")),
            artifacts=data.digest_map(f for f in out.rglob("*") if f.is_file()),
        ),
    )


if __name__ == "__main__":
    name = sys.argv[1]
    assert name.replace("-", "").isalnum()
    run(Path("outputs") / name)
