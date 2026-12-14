"""Rebuild the evidence matrices for this experiment stage."""

import shutil
from pathlib import Path

import pandas as pd


D = Path("docs/audit")
S = D / "scope"


def trace(models, paths):
    old = pd.read_csv(D / "REQUIREMENTS_TRACEABILITY.csv", keep_default_na=False)
    old["edition"] = "original checkpoint"
    rows = []
    for kind, names, table in [
        ("Score", models.index[models.snapshot.ne("DATA v1.0")], "MODEL_FEATURE_USAGE_MATRIX"),
        (
            "Portfolio",
            paths.index[paths.source_model.isin(models.index[models.snapshot.ne("DATA v1.0")])],
            "PORTFOLIO_EXPERIMENT_USAGE_MATRIX",
        ),
    ]:
        assert len(names) == 23
        for name in names:
            key = name if kind == "Score" else paths.loc[name, "source_model"]
            ext = models.loc[key, "snapshot"] == "DATA v1.1"
            rows.append(
                [
                    kind + "-" + name,
                    "Supplement",
                    name,
                    "Exploratory",
                    "src/vnresearch/utilization.py" if ext else "scripts/sensitivity.py",
                    "scripts/usage_check.py" if ext else "scripts/scope_check.py",
                    str(S / (table + ".csv")),
                    "VERIFIED_CALCULATION",
                    "Independent validation",
                    "Unresolved accounting vintages"
                    if name.startswith("lag")
                    else "Post-protocol analysis",
                    "current",
                ]
            )
    for r in pd.read_csv(S / "MISSING_FILE_REQUEST.csv").itertuples():
        rows.append(
            [
                f"Input-{r.Index + 1}",
                "Recovery",
                r.filename,
                "Full",
                "scripts/recovery.py",
                "docs/audit/evidence/recovery-scope.log",
                str(S / "MISSING_FILE_REQUEST.csv"),
                "BLOCKED",
                r.owner + " — " + r.minimum_action,
                "Original data or provenance absent",
                "current",
            ]
        )
    for i, (task, file) in enumerate(
        [
            ("HMM stability", "hmm.csv"),
            ("Interactions", "tree_diagnostics.csv"),
            ("State overlap", "overlap.csv"),
            ("Rank stability", "stability.csv"),
            ("Paired effects", "contrasts.csv"),
            ("Accounting coverage", "coverage.csv"),
        ]
    ):
        rows.append(
            [
                f"Diag-{i + 1}",
                "Supplement",
                task,
                "Exploratory",
                "scripts/sensitivity.py" if i == 0 else "scripts/scope_check.py",
                "tests/test_scope.py and scripts/scope_check.py",
                str(S / file),
                "VERIFIED_CALCULATION",
                "Independent validation",
                "Four test years",
                "current",
            ]
        )
    pd.concat([old, pd.DataFrame(rows, columns=old.columns)]).to_csv(
        S / "REQUIREMENTS_TRACEABILITY.csv", index=False
    )


if __name__ == "__main__":
    for name in ["hmm.csv", "manifest.json", "verification.json"]:
        shutil.copyfile(Path("outputs/sensitivity") / name, S / name)
    models = pd.read_csv(S / "MODEL_FEATURE_USAGE_MATRIX.csv").set_index("experiment_id")
    paths = pd.read_csv(S / "PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv").set_index("id")
    trace(models, paths)
