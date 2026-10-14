"""
Run the offline part of the fundamental pipeline end-to-end (no network):
    s02_standardize -> s03_calculate_features -> s04_qc_fundamental
Crawling (s01 / s01b) is run separately because it needs network access.
Usage:  python scripts/run_all.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = ["s02_standardize.py", "s03_calculate_features.py", "s04_qc_fundamental.py"]


def main():
    for step in STEPS:
        print(f"\n===== {step} =====", flush=True)
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / step)], cwd=ROOT, check=False)
        if r.returncode != 0:
            sys.exit(f"Step {step} failed with code {r.returncode}")
    print("\nPipeline finished OK")


if __name__ == "__main__":
    main()
