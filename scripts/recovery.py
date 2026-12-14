"""Read-only inventory of project data locations and machine-readable handoff."""

import json
import re
import subprocess
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

audit = Path("docs/audit/scope")
audit.mkdir(exist_ok=True)


def git(*args):
    return subprocess.check_output(["git", *args], text=True).splitlines()


print(*git("branch", "-avv"), sep="\n")
archive = re.compile(r"\.(zip|tar|gz|tgz|7z|rar|xz|bz2|zst)$", re.IGNORECASE)
history = git("rev-list", "--objects", "--all")
print("History objects", len(history), "archives", [s for s in history if archive.search(s)])
print(
    "LFS pointers",
    git("log", "--all", "--oneline", "-Sversion https://git-lfs.github.com/spec/v1"),
    "objects",
    len(list(Path(".git/lfs/objects").rglob("*"))),
)
lost = git("fsck", "--no-reflogs", "--unreachable")
print("Unreachable", len(lost))
for line in lost:
    _, kind, obj = line.split()
    if kind == "blob":
        b = subprocess.check_output(["git", "cat-file", "blob", obj])
        print(
            obj,
            len(b),
            "candidate archive",
            b.startswith((b"PAR1", b"PK", b"\x1f\x8b", b"Rar!", b"7z")) or b[257:262] == b"ustar",
        )
files = set(
    git("ls-files", "--cached", "--others", "--exclude-standard")
    + git("ls-files", "--others", "--ignored", "--exclude-standard")
)
files = sorted(
    f for f in files if not f.startswith((".venv/", "venv/", ".pytest_cache/", ".ruff_cache/"))
)
print("Project archives", [s for s in files if archive.search(s)])
inputs = json.loads(Path("qc/DATA_v1.0.json").read_text())["inputs"]
parquets = [s for s in files if s.endswith(".parquet")]
print(
    "Parquet outside known inputs or derived folders",
    [
        s
        for s in parquets
        if s not in inputs and not s.startswith(("outputs/", "data/research/", "data/processed/"))
    ],
)
hits = {}
for f in parquets:
    for c in pq.ParquetFile(f).schema_arrow.names:
        if re.search(
            "announ|revis|vintage|publish|disclos|release|effective|shares_outstanding|free_float|ex_date|available_date",
            c,
            re.IGNORECASE,
        ):
            hits.setdefault(c, []).append(f)
print("Parquet count", len(parquets))
for field, paths in sorted(hits.items()):
    print(field, len(paths), paths[:3])
v = pd.read_parquet("data/snapshots/Trung/data/processed/valuation_pit.parquet")
print(
    "Daily",
    v.date_source.value_counts(dropna=False).to_dict(),
    v.shares_outstanding.count(),
    v.market_cap.count(),
)
print("Market cap identity", (v.market_cap - v.shares_outstanding * v.close_unadjusted).abs().max())
rows = []


def add(owner, branch, path, script, span, fields, action):
    rows.append([owner, branch, path, script, span, fields, action])


for r in pd.read_csv("data/snapshots/hien/qc/macro_external_qc.csv").itertuples():
    path = "data/cleaned/external/" if r.folder == "external" else "data/processed/"
    n = r.dataset.split(".")[0]
    producer = {
        "macro_pit": "build_macro_pit",
        "rates": "build_foreign_flow_rates",
        "foreign_flow": "build_foreign_flow_rates",
        "external_market_features": "build_external_features",
    }.get(n, "clean_external_data")
    schema = {
        "macro_pit": "datetime pmi_value pmi_expansion pmi_diff_1m cpi_yoy cpi_diff_1m gdp_growth_yoy dataset_version",
        "rates": "datetime rate_overnight rate_change_1d rate_change_5d rate_change_20d rate_volatility_20d yield_gov_bond_10y yield_curve_10y_overnight",
        "foreign_flow": "datetime foreign_buy_value foreign_sell_value foreign_net_value foreign_buy_volume foreign_sell_volume foreign_net_volume foreign_flow_ratio foreign_flow_zscore",
        "external_market_features": "datetime lagged external returns FX gold overnight curve macro and flow controls dataset_version created_at lead_owner",
    }.get(
        n,
        "datetime rate source clean_status"
        if n.startswith(("fx_", "rate_"))
        else "datetime open high low close volume value source clean_status",
    )
    add(
        "Hien",
        "origin/hien",
        path + r.dataset,
        "src/" + producer + ".py",
        f"{r.start_date} to {r.end_date}, {r.rows} rows, {r.cols} columns reported",
        schema,
        "Supply archived product, original observations, field dictionary, observation timezone, published_at, revision_id and hashes. Separate generated proxies.",
    )
for path, fields in [
    ("stock_master_alpha.parquet", "ticker available_start available_end rows exchange issuer_id"),
    (
        "data/raw_alpha/stock_daily/{ticker}.parquet",
        "datetime open high low close volume value plus adjustment status",
    ),
    ("alpha_inventory.csv", "ticker rows start_date end_date source sha256 crawl_status failures"),
]:
    add(
        "Khoa",
        "workspace",
        path,
        "Alpha export, design sections 7.2–7.4, no bulk crawler found",
        "2018–2024, approximately 1921 including inactive",
        fields,
        "Restore authorized original export with failure log, historical eligibility and field units",
    )
for title, fields in [
    (
        "corporate_actions",
        "ticker action_type announcement_at ex_date effective_date cash ratio subscription_price source_url",
    ),
    (
        "listing_events",
        "issuer_id ticker exchange listed_at delisted_at suspension_start suspension_end",
    ),
    ("vn30_weights", "ticker effective_from effective_to weight announced_at source_url"),
]:
    add(
        "QC owner",
        "origin/qc",
        title + ".parquet",
        "Original exchange export upstream of src/qc/qc_pipeline.py",
        "2018–2024, Core and expanded names",
        fields,
        "Supply official dated register and revisions, retain unresolved entries",
    )
for title, fields in [
    (
        "filing_vintages",
        "ticker fiscal_period scope statement_type published_at timezone revision_id replaces_id metric value unit document_hash",
    ),
    (
        "capital_history",
        "ticker announced_at effective_from effective_to issued_shares treasury_shares outstanding_shares free_float price_basis source_url",
    ),
]:
    add(
        "Trung",
        "origin/Trung",
        title + ".parquet",
        "Original issuer disclosures upstream of scripts/s02_standardize.py and s05_valuation_daily.py",
        "2016Q4–2024Q4, 54 requested issuers",
        fields,
        "Supply each first and revised document with dissemination time and original values",
    )
for title, fields in [
    (
        "security_foreign_flow",
        "ticker date buy_volume sell_volume buy_value sell_value ownership room",
    ),
    (
        "domestic_macro_vintages",
        "series observation_period published_at timezone vintage_id value unit source_url",
    ),
]:
    add(
        "Hien",
        "origin/hien",
        title + ".parquet",
        "Observed inputs for build_foreign_flow_rates.py or build_macro_pit.py",
        "2018–2024",
        fields,
        "Supply original security observations or dated CPI PMI GDP credit and bond releases",
    )
pd.DataFrame(
    rows,
    columns="owner source_branch filename producer coverage minimum_schema minimum_action".split(),
).to_csv(audit / "MISSING_FILE_REQUEST.csv", index=False)
