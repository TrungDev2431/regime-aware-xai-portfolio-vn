"""Check the private checkpoint after transfer. Optionally separate shared inodes."""

import argparse
import csv
import hashlib
import shutil
import tempfile
from pathlib import Path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def audit(detach=False):
    root = Path("docs/audit")
    hashes = {}
    for register in ["FINAL_ARTIFACT_MANIFEST.csv", "REVISION_ARTIFACT_MANIFEST.csv"]:
        with (root / register).open() as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            if row["classification"] != "EXTERNAL_RESTRICTED_STORAGE":
                continue
            path = Path(row["path_or_private_group"])
            paths = sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path]
            group = hashlib.sha256()
            for p in paths:
                hashes[str(p)] = digest(p)
                group.update(f"{hashes[str(p)]}  {p.as_posix()}\n".encode())
            if group.hexdigest() != row["sha256"] or len(paths) != int(row["files"]):
                raise ValueError(f"Changed private group {path}")
    with (root / "FILE_CLEANUP_MANIFEST.csv").open() as stream:
        links = [r for r in csv.DictReader(stream) if "hard link" in r["reason"]]
    if len(links) != 225:
        raise ValueError("Incomplete link inventory")
    for row in links:
        for key in ["path", "retained_reference"]:
            if hashes[row[key]] != row["sha256"]:
                raise ValueError(row[key])
    copies = 0
    for row in links:
        p = Path(row["path"])
        if detach and p.stat().st_nlink > 1:
            with tempfile.TemporaryDirectory(dir=p.parent) as tmp:
                new = Path(tmp) / p.name
                shutil.copy2(p, new)
                if digest(new) != row["sha256"]:
                    raise ValueError(p)
                new.replace(p)
                copies += 1
    shared = sum(p.is_file() and p.stat().st_nlink > 1 for p in Path("outputs").rglob("*"))
    print(
        len(hashes),
        "private paths verified,",
        len(links),
        "pairs verified,",
        copies,
        "detached,",
        shared,
        "shared output paths remaining",
    )
    if shared:
        raise ValueError("Shared outputs remain. Run --detach on a verified private copy.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--detach", action="store_true")
    audit(parser.parse_args().detach)
