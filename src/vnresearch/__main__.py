import os

for env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[env] = "1"
os.environ.setdefault("MPLCONFIGDIR", "/tmp/vnresearch-mpl")
import argparse, json, subprocess, time, warnings, sys, traceback
from pathlib import Path
import pandas as pd
from . import data, features, models, regime
from .audit import PROC, sha, dump, inventory


def model_code():
    return data.digest_map(
        Path("src/vnresearch") / s for s in ["features.py", "models.py", "regime.py"]
    )


def analyze(task, x, m, a, p, cfg, out):
    from .evaluation import evaluate, explain
    from .portfolio import portfolios
    from .verify import verify

    evaluate(p, out, cfg)
    if task == "run-shap":
        explain(a, p, pd.read_parquet(out / "targets20.parquet"), cfg, out)
        return
    portfolios(p, x, m, cfg, out)
    if task == "run-backtest":
        return
    explain(a, p, pd.read_parquet(out / "targets20.parquet"), cfg, out)
    verify(out)
    if task == "run-all":
        from .report import report

        report(out, cfg)


def cache_ok(out, key, cfg, packages):
    if not (out / "fit.json").exists():
        return False
    fit = json.loads((out / "fit.json").read_text())
    return (
        fit["code"] == model_code()
        and fit["manifest"] == key
        and fit["config"] == cfg
        and fit["packages"] == packages
        and all(Path(k).exists() and sha(k) == v for k, v in fit["files"].items())
    )


def verified_run(out, cfg):
    record = json.loads((out / "run.json").read_text())
    if not (
        record["manifest"] == data.check_gate()
        and record["config"] == cfg
        and record["status"].startswith("PASS")
        and all(Path(p).exists() and sha(p) == s for p, s in record["artifacts"].items())
    ):
        raise ValueError("stale or altered results")
    from .verify import verify

    return verify(out, persist=False)


def run(task, cfg, out, refit=False):
    if task in ("verify-results", "generate-report"):
        print(verified_run(out, cfg))
        if task == "generate-report":
            from .report import report

            if cfg["full"]:
                # The fill stress writes Parquets. Keep those writes out of the verified run.
                import shutil
                import tempfile

                with tempfile.TemporaryDirectory() as folder:
                    for path in out.iterdir():
                        if path.suffix in {".csv", ".parquet"} and path.is_file():
                            shutil.copyfile(path, Path(folder) / path.name)
                    report(Path(folder), cfg)
            else:
                report(out, cfg)
        return
    # The default destinations are also names of retained research evidence.
    if out.is_symlink() or (
        out.exists()
        and out.name
        in {
            "adversarial",
            "available",
            "available-v2",
            "clean-smoke",
            "disclosure",
            "extended-v11",
            "field-expanded",
            "final-core",
            "full",
            "placebo",
            "replay-full",
            "sensitivity",
        }
    ):
        raise FileExistsError("Protected study run. Choose a new --output name.")
    key = data.check_gate()
    start = time.monotonic()
    out.mkdir(parents=True, exist_ok=True)
    meta = dict(
        id=out.name,
        config=cfg,
        version="DATA v1.0",
        manifest=key,
        commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        packages=subprocess.check_output(
            [sys.executable, "-m", "pip", "freeze", "--disable-pip-version-check"], text=True
        ).splitlines(),
        code=data.digest_map(Path("src/vnresearch").glob("*.py")),
        path=str(out),
        task=task,
        status="NOT_EXECUTED",
    )
    if (
        task in ("run-all", "run-robustness")
        and (out / "fit.json").exists()
        and not refit
        and not cache_ok(out, key, cfg, meta["packages"])
    ):
        raise ValueError("Stale fit. Use a new --output or --refit.")
    # Archived runs can share identical files. Detach before any writer opens them.
    for path in out.iterdir():
        if path.is_file() and path.stat().st_nlink > 1:
            from tempfile import NamedTemporaryFile
            import shutil

            with NamedTemporaryFile(dir=out, delete=False) as copy, path.open("rb") as original:
                shutil.copyfileobj(original, copy)
            Path(copy.name).replace(path)
    dump(out / "run.json", meta)
    with warnings.catch_warnings(record=True) as log:
        try:
            x = pd.read_parquet(data.PANEL)
            m = pd.read_parquet(PROC / "market_features.parquet")
            if task == "run-eda":
                from .report import eda

                eda(out, m, features.stock_features(x))
                return
            if (
                not refit
                and cache_ok(out, key, cfg, meta["packages"])
                and task not in ["build-features", "build-targets", "run-regimes"]
            ):
                meta["cached"] = True
                if task not in ["train-models", "run-walk-forward"]:
                    analyze(
                        task,
                        x,
                        m,
                        pd.read_parquet(out / "design.parquet"),
                        pd.read_parquet(out / "predictions.parquet"),
                        cfg,
                        out,
                    )
                return
            f = features.normalize(features.stock_features(x))
            f.to_parquet(out / "features.parquet", index=False)
            if task == "build-features":
                return
            labels = {h: features.targets(x, h) for h in [5, 20]}
            for h, y in labels.items():
                y.to_parquet(out / f"targets{h}.parquet", index=False)
            if task == "build-targets":
                return
            t = regime.regime(m, cfg, out)
            if task == "run-regimes":
                return
            a = models.assemble(f, m, t)
            a.to_parquet(out / "design.parquet", index=False)
            p = models.train(a, labels, cfg, out)
            files = [
                out / n
                for n in "features.parquet targets5.parquet targets20.parquet regimes.parquet predictions.parquet rankings.parquet design.parquet folds.csv state_summary.csv durations.csv regime_diagnostics.csv training_characteristics.csv transitions.csv".split()
            ]
            dump(
                out / "fit.json",
                dict(
                    code=model_code(),
                    manifest=key,
                    config=cfg,
                    packages=meta["packages"],
                    commit=meta["commit"],
                    files=data.digest_map([*files, *out.glob("*.joblib")]),
                ),
            )
            if task in ("train-models", "run-walk-forward"):
                return
            analyze(task, x, m, a, p, cfg, out)
        except Exception:
            meta.update(status="FAIL", error=traceback.format_exc())
            raise
        finally:
            if meta["status"] != "FAIL":
                meta["status"] = "PASS_WITH_LIMITATIONS"
            meta.update(
                seconds=time.monotonic() - start,
                warnings=list(set(str(w.message) for w in log)),
                artifacts=data.digest_map(
                    q for q in out.iterdir() if q.is_file() and q.name != "run.json"
                ),
            )
            dump(out / "run.json", meta)


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "task",
        choices="audit-data build-data freeze-data build-features build-targets run-eda run-regimes train-models run-walk-forward run-backtest run-shap run-robustness generate-report verify-results run-all".split(),
    )
    p.add_argument("--config", choices=["full", "core", "smoke"], default="core")
    p.add_argument("--refit", action="store_true")
    p.add_argument("--output", help="New run name under outputs/")
    args = p.parse_args()
    cfg = json.loads(Path("config/" + args.config + ".json").read_text())
    if args.task in ["audit-data", "build-data", "freeze-data", "run-all"]:
        subprocess.run([sys.executable, "scripts/snapshot.py"], check=True)
        if args.task == "audit-data":
            inventory()
            return
        if args.task == "build-data":
            data.build()
            return
        if args.task == "freeze-data":
            data.freeze()
            return
        try:
            data.check_gate()
        except FileNotFoundError:
            if data.GATE.exists() and data.PANEL.exists():
                raise
            data.freeze()
    name = (
        args.output
        or {"core": "final-core", "smoke": "clean-smoke", "full": "replay-full"}[args.config]
    )
    if not name.replace("-", "").replace("_", "").isalnum() or name == "full":
        p.error("Choose a new output name. The original full run is archived.")
    run(args.task, cfg, Path("outputs") / name, args.refit)


if __name__ == "__main__":
    main()
