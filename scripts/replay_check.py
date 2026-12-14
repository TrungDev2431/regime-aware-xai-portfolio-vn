"""Compare two fresh executions to the pre-interruption record, without importing any fit."""

import hashlib, json
from pathlib import Path
import pandas as pd


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(out, core):
    old = Path("outputs/full")
    orig = json.loads((old / "run.json").read_text())
    replay = json.loads((out / "run.json").read_text())
    assert replay["manifest"] == orig["manifest"] == digest(Path("qc/DATA_v1.0.json"))
    assert replay["config"] == json.loads(
        Path("config/" + ("core" if core else "full") + ".json").read_text()
    )
    assert replay["packages"] == Path("requirements.lock").read_text().splitlines()
    assert not replay.get("cached") and replay["status"] == "PASS_WITH_LIMITATIONS"
    for run in (orig, replay):
        assert all(digest(Path(k)) == v for k, v in run["artifacts"].items())
    names = "features targets5 targets20 regimes predictions rankings trades holdings target_weights executed_weights benchmark_returns transaction_costs portfolio_returns portfolio_nav shap".split()
    for file in [n + ".parquet" for n in names] + [
        n + ".csv"
        for n in "folds performance performance_year performance_state predictive ic importance importance_state importance_year".split()
    ]:
        read = pd.read_parquet if file.endswith(".parquet") else pd.read_csv
        a = read(old / file)
        b = read(out / file)
        if core:
            for col in ["family", "model", "strategy"]:
                if col in b:
                    a = a[a[col].isin(b[col].unique())]
            if file == "regimes.parquet":
                a = a[b.columns]
            if file == "predictive.csv":
                assert a[a.columns.difference(b.columns)].isna().all().all()
                a = a[b.columns]
            if "score" in b:
                b["score"] = b.score.astype("float64")
        if file == "folds.csv":
            for df in [a, b]:
                df.drop(columns="seconds", inplace=True)
                # Earlier separate validation used its global fallback on all states.
                df.loc[df.model.eq("separate"), "validation_loss"] = None
        if "strategy" in b:
            cols = ["strategy", "bps"] + [
                c for c in ["date", "execution_date", "ticker", "year", "state"] if c in b
            ]
            a = a.sort_values(cols)
            b = b.sort_values(cols)
        a = a.reset_index(drop=True)
        b = b.reset_index(drop=True)
        pd.testing.assert_frame_equal(a, b, check_exact=True)
        print(out.name, file, len(b), "EXACT", digest(out / file), flush=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--core", type=Path, default=Path("outputs/final-core"))
    parser.add_argument("--full", type=Path, default=Path("outputs/replay-full"))
    args = parser.parse_args()
    compare(args.core, True)
    compare(args.full, False)
