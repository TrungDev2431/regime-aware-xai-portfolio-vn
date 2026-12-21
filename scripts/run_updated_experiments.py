"""Run from the repository root with python -m scripts.run_updated_experiments."""

import argparse
import os
import subprocess
import sys

for var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[var] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["PIP_NO_CACHE_DIR"] = "1"
os.environ.setdefault("MPLCONFIGDIR", "/tmp/vnresearch-mpl")


def run(*args):
    print("python", *args, flush=True)
    subprocess.run([sys.executable, *args], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=["all", "data", "fit", "analysis", "publication", "public"],
        nargs="?",
        default="all",
    )
    parser.add_argument(
        "--replicate",
        action="store_true",
        help="also rebuild the regional and constant fits independently",
    )
    args = parser.parse_args()
    if args.stage in ("data", "all"):
        run("scripts/check_documents.py")
        run("-m", "scripts.hien_data")
    if args.stage in ("fit", "all"):
        for stage in ("full", "replay", "balances", "regional"):
            run("-m", "scripts.hien_fit", stage)
        if args.replicate:
            run("-c", "from scripts.hien_fit import replication; replication()")
    if args.stage in ("analysis", "all"):
        run("-m", "scripts.hien_results")
    if args.stage in ("publication", "public", "all"):
        run("scripts/publish.py", *([] if args.stage == "public" else ["--refresh"]))
    if args.stage in ("publication", "all"):
        run("scripts/check_publication.py", "outputs/hien-v12-full", "--extensions")
        run("scripts/check_extended.py")
        run("scripts/independent_audit.py")
        run("scripts/archive_integrity.py")


if __name__ == "__main__":
    main()
