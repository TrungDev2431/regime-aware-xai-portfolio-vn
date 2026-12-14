"""Rebuild the evidence matrices for this experiment stage."""

from scripts.check_recovery import (
    S,
    OLD,
    QC,
    PROC,
    OUT,
    FIN,
    RUNS,
    pd,
    sha,
)

from scripts.disclosures import ROOT
from src.vnresearch import data
from src.vnresearch.audit import dump

M = "MODEL_FEATURE_USAGE_MATRIX"
P = "PORTFOLIO_EXPERIMENT_USAGE_MATRIX"


def trace():
    req = pd.read_csv(OLD / "REQUIREMENTS_TRACEABILITY.csv", keep_default_na=False)

    def replace(ids, status, impl, art, limit):
        mask = req.id.isin(ids)
        req.loc[
            mask,
            [
                "edition",
                "status",
                "implementation",
                "verification",
                "artifact",
                "limitation",
                "remaining_work",
            ],
        ] = ["recovery", status, impl, "scripts/check_recovery.py", art, limit, limit]

    broad = (
        "D21 D24 D25 Check2 Check3 Check33 Check35 Excluded-broad Input-17 Input-18 Input-19".split()
    )
    replace(
        broad,
        "PASS_WITH_LIMITATIONS",
        "scripts/available.py",
        "qc/alpha_inventory.csv",
        "Roster-union selection and vendor proxies",
    )
    req.loc[req.id.isin(broad), "requirement"] = (
        "Inventory, screen and test actual available Alpha A–V identifiers"
    )
    replace(
        ["Excluded-pit", "D22", "Check12", "Check13", "Input-23"],
        "PARTIAL",
        "scripts/vintages.py",
        "qc/disclosure_recovery_status.csv",
        "One issuer per supported tier",
    )
    replace(
        ["Input-24", "Input-20"],
        "PARTIAL",
        "scripts/financial_panel.py",
        "qc/shares_outstanding_reconciliation.csv",
        "Missing continuous effective intervals",
    )
    macro = pd.read_csv(QC / "macro_recovery.csv")
    for i, r in macro.iterrows():
        if r.actual_rows > 0:
            replace(
                [f"Input-{i + 1}"],
                "RECONSTRUCTED" if i < 12 else "PARTIAL",
                "scripts/restore_macro.py",
                "qc/macro_recovery.csv",
                "Contributor binary missing, use provenance of reconstructed fields",
            )
    additions = []
    for table, idcol in [(M, "experiment_id"), (P, "id")]:
        for name in pd.read_csv(S / (table + ".csv"))[idcol]:
            if "/" not in name:
                continue
            key = name.split("/")[0]
            if key not in RUNS:
                continue
            prog = {"disclosure": "recovered_models", "placebo": "placebo"}.get(key, "available")
            additions.append(
                [
                    table[:3] + name,
                    "Recovery",
                    name,
                    "Exploratory",
                    "scripts/" + prog + ".py",
                    "scripts/check_recovery.py",
                    str(S / (table + ".csv")),
                    "VERIFIED_CALCULATION",
                    "Independent validation",
                    "Post-protocol",
                    "recovery",
                ]
            )
    pd.concat([req, pd.DataFrame(additions, columns=req.columns)]).to_csv(
        S / "REQUIREMENTS_TRACEABILITY.csv", index=False
    )
    u = pd.read_csv(OLD / "DATASET_UTILIZATION_MATRIX.csv", keep_default_na=False)
    u["new_use"] = ""
    u.loc[
        u.local_path.str.startswith("quant_research_data/01_stock_vn30_orig_unadjusted/"), "new_use"
    ] = "Alpha daily coverage and activity gate for all available and liquid20 models"
    u.loc[u.local_path.str.contains("03_index_global/(?:nasdaq|oxy).parquet"), "new_use"] = (
        "external2 and augmented"
    )
    u.loc[u.local_path.str.endswith("fundamental_pit.parquet"), "new_use"] = (
        "Reference discrepancies only for recovered fields"
    )
    files = {
        "available": [OUT / "panel.parquet", OUT / "design.parquet"],
        "liquid20": [OUT / "stress/panel.parquet", OUT / "stress/design.parquet"],
        "accounting": [
            PROC / (k + ".parquet")
            for k in [
                "financial_disclosure_registry",
                "financial_statement_vintages",
                "fundamental_pit_verified",
                "fundamental_pit_conservative",
                "fundamental_features_verified",
            ]
        ],
        "capital": [
            PROC / "shares_outstanding_history.parquet",
            PROC / "valuation_pit_verified.parquet",
        ],
        "market": sorted((ROOT / "macro").glob("*.parquet")),
        "combined": [FIN / "design.parquet"],
    }
    for scope, paths in files.items():
        rows = []
        for path in paths:
            x = pd.read_parquet(path)
            use = {
                "accounting": "FPT A strict, HPG B bydate, both tiers in separate columns, A in augmented",
                "market": "See macro_recovery.csv, NASDAQ and OXY changes in external2 and augmented",
                "capital": "audit only, no valuation feature",
                "combined": "all disclosure models",
            }.get(scope, scope + " models")
            rows.append(
                dict(
                    dataset=path.stem,
                    local_path=str(path),
                    sha256=sha(path),
                    rows=len(x),
                    scope=scope,
                    tickers=x.ticker.nunique() if "ticker" in x else None,
                    new_use=use,
                    status="EXCLUDED" if scope == "capital" else "EXPLORATORY",
                    schema=" ".join(x.columns),
                )
            )
        u = pd.concat([u, pd.DataFrame(rows)], ignore_index=True)
        dump(
            QC / f"RECOVERY_{scope}_v1.json",
            dict(scope=scope, parent=data.check_gate(), artifacts=data.digest_map(paths)),
        )
    u.to_csv(S / "DATASET_UTILIZATION_MATRIX.csv", index=False)


if __name__ == "__main__":
    trace()
