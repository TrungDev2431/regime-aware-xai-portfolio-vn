"""Refit the original research configurations and the two prespecified regional variants."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

from scripts import adversarial as controls
from scripts.hien_data import AUD, BASE, FIN, KEY, NEW, OUT, balances, require, save_json, sha
from src.vnresearch import evaluation, models, portfolio, verify
from src.vnresearch import utilization as u

FULL = Path("outputs/hien-v12-full")
EXT = OUT / "replay"
POOL = OUT / "balances"
ASIA = OUT / "regional"
FROZEN = Path("outputs/replay-full")
SPECS = {
    "asia_global": u.FULL + NEW,
    "asia_soft": u.FULL + NEW + u.P,
    "F2_global": u.STOCK + ["null_assets", "null_debt"],
    "F2_soft": u.STOCK + u.P + ["null_assets", "null_debt"],
}


def exact(new, old, names):
    for name in names:
        frames = [pd.read_parquet(f / (name + ".parquet")) for f in [new, old]]
        pd.testing.assert_frame_equal(*frames, check_exact=True)
        print(new.name, name, len(frames[0]), "EXACT", flush=True)


def regional(out):
    cfg = json.loads(Path("config/full.json").read_text())
    data = pd.read_parquet(OUT / "design.parquet")
    data["null_assets"] = data["null_debt"] = 0.0
    replay = pd.read_parquet(EXT / "design.parquet")
    pd.testing.assert_frame_equal(replay, data[replay.columns], check_exact=True)
    out.mkdir()
    data.to_parquet(out / "design.parquet", index=False)
    for name in ["targets20", "targets5", "regimes"]:
        shutil.copyfile(FULL / (name + ".parquet"), out / (name + ".parquet"))
    p = models.train(data, {20: pd.read_parquet(out / "targets20.parquet")}, cfg, out, SPECS)
    ref = pd.read_parquet(FULL / "predictions.parquet").query("model in ['global','soft']")
    p = pd.concat([ref, p], ignore_index=True)
    p.to_parquet(out / "predictions.parquet", index=False)
    p[KEY + ["model", "score", "rank"]].to_parquet(out / "rankings.parquet", index=False)
    evaluation.evaluate(p, out, cfg)
    portfolio.portfolios(
        p,
        pd.read_parquet(OUT / "panel.parquet"),
        pd.read_parquet("data/processed/market_features.parquet"),
        cfg,
        out,
    )
    print(verify.verify(out))
    save_json(
        out / "manifest.json",
        dict(
            specs=SPECS,
            config=cfg,
            data=sha(AUD / "DATA_v1.2.json"),
            artifacts=u.data.digest_map(out.glob("*.*")),
        ),
    )


def refit(stage):
    if stage == "full":
        if not FULL.exists():
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "src.vnresearch",
                    "run-robustness",
                    "--config",
                    "full",
                    "--output",
                    FULL.name,
                    "--refit",
                ],
                check=True,
            )
        exact(
            FULL,
            FROZEN,
            ["features", "regimes", "targets5", "targets20", "design", "shap", "rankings"],
        )
        location, reference = FULL, FROZEN
    elif stage == "replay":
        if not EXT.exists():
            u.run(EXT)
        location, reference = EXT, BASE
    elif stage == "balances":
        controls.VAL = FIN
        if not POOL.exists():
            controls.run(POOL, balances(pd.read_parquet("data/recovery/field/daily.parquet")))
        location, reference = POOL, Path("outputs/field-expanded")
    elif stage == "regional":
        if not ASIA.exists():
            regional(ASIA)
        location, reference = ASIA, None
        for name, key in [("predictions", "model"), ("portfolio_returns", "strategy")]:
            x = pd.read_parquet(ASIA / (name + ".parquet"))
            y = pd.read_parquet("outputs/placebo/" + name + ".parquet")
            for m in ("global", "soft"):
                a = x[x[key] == "F2_" + m].reset_index(drop=True)
                b = y[y[key] == m].reset_index(drop=True)
                if key == "strategy":
                    b = b[b.bps == 20].reset_index(drop=True)
                pd.testing.assert_frame_equal(
                    a.drop(columns=key), b.drop(columns=key), check_exact=True, check_dtype=False
                )
        print("F2 constants EXACT")
    else:
        raise ValueError(stage)
    manifest = location / ("run.json" if stage == "full" else "manifest.json")
    meta = json.loads(manifest.read_text())
    require(all(sha(p) == v for p, v in meta["artifacts"].items()), "stale fit")
    if stage == "regional":
        require(
            meta["data"] == sha(AUD / "DATA_v1.2.json") and meta["specs"] == SPECS, "stale design"
        )
    if reference:
        exact(
            location,
            reference,
            ["design", "predictions", "trades", "portfolio_returns", "target_weights", "holdings"],
        )
    print(verify.verify(location, persist=False), flush=True)


if __name__ == "__main__":
    refit(sys.argv[1])


def replication():
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(dir=OUT) as tmp:
        target = Path(tmp) / "second"
        regional(target)
        exact(
            target,
            ASIA,
            [
                "design",
                "predictions",
                "rankings",
                "trades",
                "portfolio_returns",
                "target_weights",
                "holdings",
            ],
        )
