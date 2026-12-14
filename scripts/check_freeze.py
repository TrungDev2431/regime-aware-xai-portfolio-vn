"""Rebuild DATA v1.0 on copies of the authorized inputs and compare every hash."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    manifest = Path("qc/DATA_v1.0.json")
    expected = json.loads(manifest.read_text())
    Path("outputs").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="outputs") as d:
        root = Path(d)
        (root / "qc").mkdir()
        for folder in (
            "src",
            "scripts",
            "config",
            "quant_research_data",
            "data/snapshots",
            "data/raw_external",
        ):
            shutil.copytree(folder, root / folder)
        subprocess.run(
            [
                sys.executable,
                "-c",
                "from src.vnresearch.data import freeze,check_gate; freeze(); print(check_gate())",
            ],
            cwd=root,
            check=True,
            env={
                **os.environ,
                "OPENBLAS_NUM_THREADS": "1",
                "OMP_NUM_THREADS": "1",
                "MKL_NUM_THREADS": "1",
                "NUMEXPR_NUM_THREADS": "1",
            },
        )
        actual = json.loads((root / manifest).read_text())
        for k in ("inputs", "processing", "products"):
            delta = [
                p
                for p in expected[k].keys() | actual[k].keys()
                if expected[k].get(p) != actual[k].get(p)
            ]
            print(k, len(actual[k]), "differences", sorted(delta))
        if manifest.read_bytes() != (root / manifest).read_bytes():
            raise ValueError("DATA v1.0 manifest mismatch")
        print("PASS identical manifest")


if __name__ == "__main__":
    main()
