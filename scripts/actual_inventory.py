"""Search project files by content and schema. Virtual environments are out of scope."""

import json
import re
import subprocess
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from src.vnresearch.audit import sha


def git(*args):
    return subprocess.check_output(["git", *args], text=True).splitlines()


def run():
    roots = {"outputs", "data/recovery", "report", "slides", "qc", "docs"}
    files = set(
        git("ls-files", "--cached", "--others", "--exclude-standard")
        + git("ls-files", "--others", "--ignored", "--exclude-standard")
    )
    old = pd.read_csv("qc/alpha_inventory.csv")
    base = Path("data/snapshots/Trung/data")
    manifest = json.loads((base / "quant_research_data/_MANIFEST.json").read_text())["sections"][
        "01_stock_vn30"
    ]
    tickers = {t.upper() for t in manifest["details"]}
    assert tickers == set(old.ticker)
    rows = []
    archives = []
    count = 0
    for name in sorted(files):
        p = Path(name)
        if p.parts[0] in {".venv", ".pytest_cache", ".ruff_cache", ".mpl"} or not p.is_file():
            continue
        with p.open("rb") as f:
            head = f.read(265)
        if (
            head.startswith(
                (
                    b"PK\x03\x04",
                    b"7z\xbc",
                    b"Rar!",
                    b"\x1f\x8b",
                    b"BZh",
                    b"\xfd7zXZ",
                    b"\x28\xb5\x2f\xfd",
                )
            )
            or head[257:262] == b"ustar"
        ):
            archives.append(name)
        if head[:4] == b"PAR1":
            count += 1
            cols = set(pq.ParquetFile(p).schema_arrow.names)
        elif name.lower().endswith(".csv"):
            cols = (
                set(head.decode(errors="ignore").splitlines()[0].lstrip("\ufeff").split(","))
                if head
                else set()
            )
        else:
            continue
        if not {c.lower() for c in cols} & {
            "close",
            "close_unadjusted",
            "adj_close",
            "adjusted_close",
            "close_adjusted",
            "giadongcua",
        }:
            continue
        if name in set(old.path):
            r = old[old.path == name].iloc[0]
            assert sha(p) == r.sha256
            rows.append(
                [
                    name,
                    "Alpha mirror" if r.duplicate_content else "Alpha core",
                    r.ticker,
                    1,
                    r.start,
                    r.end,
                    r.rows,
                    r.sha256,
                ]
            )
            continue
        x = pd.read_parquet(p) if head[:4] == b"PAR1" else pd.read_csv(p)
        dates = next((x[c] for c in ["date", "datetime", "signal_date", "Ngay"] if c in x), None)
        ids = sorted(set(x.ticker.dropna().astype(str).str.upper())) if "ticker" in x else []
        role = (
            "derived"
            if any(name.startswith(k + "/") for k in roots)
            or "/processed/" in name
            or "/research/" in name
            else "other"
        )
        if "/cafef_prices/" in name:
            role = "CafeF"
        if name.endswith("raw/market/stock_daily.parquet"):
            assert set(ids) == tickers
            role = "Trung compiled same roster"
        if not ids and "quant_research_data" in name:
            role = "non-stock Alpha series"
        rows.append(
            [
                name,
                role,
                " ".join(ids),
                len(ids),
                dates.min() if dates is not None else None,
                dates.max() if dates is not None else None,
                len(x),
                sha(p),
            ]
        )
    x = pd.DataFrame(
        rows, columns=["path", "source", "tickers", "count", "start", "end", "rows", "sha256"]
    )
    print("Parquet", count, "archives", archives)
    print("other", x[x.source == "other"].path.tolist())
    print(x.groupby("source").size())
    x.to_csv("qc/actual_alpha_inventory.csv", index=False)
    for b in git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin"):
        names = git("ls-tree", "-r", "--name-only", b)
        print(
            b,
            git("rev-parse", b)[0],
            len(names),
            sum(n.endswith(".parquet") for n in names),
            sum("01_stock" in n for n in names),
        )
    print(
        "History archives",
        [
            s
            for s in git("rev-list", "--objects", "--all")
            if re.search(r"\.(zip|rar|7z|gz|tar|xz|zst)$", s, re.IGNORECASE)
        ],
    )
    print(
        "LFS",
        git("log", "--all", "--oneline", "-Sversion https://git-lfs.github.com/spec/v1"),
        len(list(Path(".git/lfs/objects").rglob("*"))),
    )
    selection_bias()


def selection_bias():
    a = pd.read_parquet("outputs/available-v2/panel.parquet")
    first = a[a.index_member].groupby("ticker").date.min()
    a["prior"] = a.date < a.ticker.map(first)
    p = pd.read_parquet("outputs/available-v2/predictions.parquet").query(
        "model=='global' and monthly"
    )
    a = a.merge(p[["date", "ticker", "monthly"]], how="left")
    a["pre_entry"] = a.eligible & a.prior
    a["pre_score"] = a.pre_entry & a.monthly.eq(True)
    a["outside_score"] = ~a.index_member & a.monthly.eq(True)
    print(
        first.size,
        a.pre_entry.sum(),
        a.pre_score.sum(),
        a.outside_score.sum(),
        a.monthly.eq(True).sum(),
    )
    a.groupby("ticker")[["pre_entry", "pre_score", "outside_score"]].sum().join(
        first.rename("first_membership")
    ).to_csv("qc/selection_bias.csv")


if __name__ == "__main__":
    run()
