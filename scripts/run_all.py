"""
Run the offline fundamental & valuation pipeline end-to-end:
    s01c_prepare_price_inputs -> s02_standardize -> s03_calculate_features -> s05_valuation_daily -> s04_qc_fundamental
Crawling (s01 / s01b) is run separately because it requires network access.
Usage:  python scripts/run_all.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    ["s01c_prepare_price_inputs.py"],
    ["s02_standardize.py"],
    ["s03_calculate_features.py"],
    ["s05_valuation_daily.py"],
    ["s04_qc_fundamental.py"],
]


def main():
    for step in STEPS:
        cmd_name = step[0]
        cmd = [sys.executable, str(ROOT / "scripts" / cmd_name)] + step[1:]
        print(f"\n===== {' '.join(step)} =====", flush=True)
        r = subprocess.run(cmd, cwd=ROOT, check=False)
        if r.returncode != 0:
            sys.exit(f"Step {cmd_name} failed with code {r.returncode}")
    print("\nFundamental pipeline finished OK (all steps completed successfully).")


if __name__ == "__main__":
    main()
