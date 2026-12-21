"""Build a fresh distribution from public project files and verify it in isolation."""

import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from scripts.hien_data import AUD, LOCK, require, sha

DESTINATION = Path("VN30-research-v1.2.zip")
CHECKSUM = "SUBMISSION_SHA256.csv"


def inventory():
    paths = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")[:-1]
    require(
        all(
            not p.startswith(
                ("data/", "outputs/", "quant_research_data/", ".venv/", ".aws/", ".git/")
            )
            and not p.endswith((".zip", ".key", ".pem", ".parquet", ".joblib", ".env", ".pyc"))
            for p in paths
        ),
        "private or generated input in tracked set",
    )
    return sorted(set(paths) - {CHECKSUM})


def manifest(paths):
    data = io.StringIO()
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow(["path", "bytes", "sha256"])
    for name in paths:
        p = Path(name)
        require(p.is_file() and not p.is_symlink(), name)
        writer.writerow([name, p.stat().st_size, sha(p)])
    return data.getvalue()


def verify(path):
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None, "CRC failure")
        files = list(csv.DictReader(io.StringIO(z.read(CHECKSUM).decode())))
        names = [x["path"] for x in files]
        require(
            len(set(names)) == len(names) and sorted(z.namelist()) == sorted(names + [CHECKSUM]),
            "archive inventory",
        )
        for required in [
            "report/report.pdf",
            "slides/presentation.pdf",
            "config/hien-v12.json",
            "data_audit/new_data_inventory.csv",
            "results/v12/metrics.csv",
            "scripts/run_updated_experiments.py",
            "README.md",
            "EXPERIMENT_REPRODUCIBILITY.md",
            "FINAL_SCIENTIFIC_AUDIT.md",
            "DEFENSE_NOTES.md",
        ]:
            require(required in names, required)
        for row in files:
            name = row["path"]
            require(
                not Path(name).is_absolute() and ".." not in Path(name).parts and "\\" not in name,
                "invalid path",
            )
            content = z.read(name)
            require(
                hashlib.sha256(content).hexdigest() == row["sha256"]
                and len(content) == int(row["bytes"]),
                name,
            )
        print(len(names), "payload files verified, plus manifest")


def build():
    require(
        sha("regime-aware-xai.zip") == LOCK["sha256"]["regime-aware-xai.zip"], "old package changed"
    )
    for file in ["report/report.pdf", "slides/presentation.pdf", "report/publication.json"]:
        data = subprocess.check_output(["git", "show", LOCK["commit"] + ":" + file])
        require(hashlib.sha256(data).hexdigest() == LOCK["sha256"][file], file)
    for name, digest in json.loads(Path("report/publication.json").read_text())["files"].items():
        require(sha(name) == digest, name)
    require(
        sha(AUD / "frozen_submission.csv")
        == LOCK["sha256"]["docs/audit/FINAL_SUBMISSION_MANIFEST.csv"],
        "baseline register",
    )
    paths = inventory()
    payload = manifest(paths)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        archive = folder / DESTINATION.name
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=8) as z:
            for name in paths:
                z.write(name)
            z.writestr(CHECKSUM, payload)
        verify(archive)
        with zipfile.ZipFile(archive) as z:
            z.extractall(folder)
        subprocess.run(
            [sys.executable, "-m", "scripts.run_updated_experiments", "public"],
            cwd=folder,
            check=True,
        )
        for file in ["report/report.pdf", "slides/presentation.pdf", "report/publication.json"]:
            require(sha(folder / file) == sha(file), file)
        print("Isolated build identical for both PDFs and publication register")
        with DESTINATION.open("xb") as dest:
            dest.write(archive.read_bytes())
        Path(CHECKSUM).write_text(payload)
        print(DESTINATION, sha(DESTINATION))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        verify(Path(sys.argv[1]))
    else:
        build()
