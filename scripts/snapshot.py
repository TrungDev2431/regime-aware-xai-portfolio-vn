"""Materialize pinned contributor trees locally without touching raw inputs."""

import subprocess, json, hashlib, csv, pathlib, re, ast
from pathlib import Path


def git(*args):
    return subprocess.check_output(["git", *args])


def snapshot():
    pins = json.loads(Path("config/sources.json").read_text())
    rows = []
    review = []
    for name, sha in pins.items():
        base = git("merge-base", pins["main"], sha).decode().strip()
        changes = {
            s.split("\t")[1]: s.split("\t")[0]
            for s in git("diff", "--name-status", base, sha).decode().splitlines()
        }
        tree = git("ls-tree", "-rl", sha).decode().splitlines()
        for entry in tree:
            meta, path = entry.split("\t")
            _, kind, blob, size = meta.split()
            if kind != "blob" or ".." in Path(path).parts or Path(path).is_absolute():
                raise ValueError(path)
            dst = Path("data/snapshots") / name / path
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(git("cat-file", "blob", blob))
            b = dst.read_bytes()
            if hashlib.sha1(f"blob {len(b)}\0".encode() + b).hexdigest() != blob:
                raise ValueError(f"Modified snapshot {dst}")
            if b.startswith(b"version https://git-lfs"):
                raise ValueError(f"Missing LFS object {dst}")
            rows.append(
                [
                    "origin/" + name,
                    sha,
                    base,
                    path,
                    changes.get(path, "unchanged"),
                    size,
                    blob,
                    hashlib.sha256(b).hexdigest(),
                ]
            )
            if path.endswith(".py"):
                src = b.decode("utf-8-sig")
                mod = ast.parse(src)
                flags = [
                    k
                    for k, pat in dict(
                        paths=r"[A-Z]:[/\\]|/home/",
                        synthetic="random|mock",
                        timing="shift|lag|asof|fillna|ffill|bfill",
                        network="requests|http",
                        secrets=r'(?i)(api.key|token|password)\s*=\s*["\x27][^"\x27]{8}',
                    ).items()
                    if re.search(pat, src)
                ]
                review.append(
                    [
                        name,
                        path,
                        len(src.splitlines()),
                        " ".join(x.name for x in ast.walk(mod) if isinstance(x, ast.FunctionDef)),
                        " ".join(flags),
                    ]
                )
    for file, header, data in [
        ("branch_file_inventory", "branch sha base path change bytes blob sha256", rows),
        ("code_review", "branch path lines functions review_flags", review),
    ]:
        with open("qc/" + file + ".csv", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header.split())
            w.writerows(data)


if __name__ == "__main__":
    snapshot()
