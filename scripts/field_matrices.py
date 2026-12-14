"""Append unique configurations and paths to a separate publication edition."""

from scripts.adversarial import DOC, OUT, json, pd
from scripts.available import sha
from scripts.field_sources import STORE
from scripts.pooled_controls import OUT as EXP


def matrices():
    prev = DOC.parent / "recovered"
    model, portfolio, inputs, trace = names = [
        "MODEL_FEATURE_USAGE_MATRIX",
        "PORTFOLIO_EXPERIMENT_USAGE_MATRIX",
        "DATASET_UTILIZATION_MATRIX",
        "REQUIREMENTS_TRACEABILITY",
    ]
    tables = {
        k: pd.read_csv(prev / (k + ".csv"), low_memory=False).replace(
            {
                "available Alpha(?! A–V)": "historical VN30-roster-union",
                "actual available Alpha A–V identifiers": "available historical VN30-roster-union identifiers",
            },
            regex=True,
        )
        for k in names
    }
    additions = {k: [] for k in names}

    def requirement(key, description, script, check, artifact, remaining):
        additions[trace].append(
            {
                "id": key,
                "source": "Final audit",
                "requirement": description,
                "scope": "Exploratory",
                "implementation": "scripts/" + script + ".py",
                "verification": check,
                "artifact": artifact,
                "status": "PASS_WITH_LIMITATIONS" if remaining else "PASS",
                "remaining_work": remaining,
                "limitation": remaining,
                "edition": "final",
            }
        )

    for folder in [OUT, EXP]:
        tab = pd.read_csv(folder / "predictive.csv").set_index("model")
        perf = pd.read_csv(folder / "performance.csv").set_index("strategy")
        for name, features in json.loads((folder / "manifest.json").read_text())["specs"].items():
            if folder == OUT and name.startswith("F1"):
                continue
            key = folder.name + "/" + name
            orig = "disclosure/strict_" + name.split("_")[1]
            record = tables[model].set_index("experiment_id").loc[orig].to_dict()
            group = (
                ("FPT only" if folder == OUT else "FPT REE HPG PNJ")
                + " "
                + {"F1": "balances", "F3": "permuted", "F4": "missingness"}[name[:2]]
            )
            pred = str(folder / "predictions.parquet")
            record.update(tab.loc[name].to_dict())
            record.update(
                experiment_id=key,
                features=" ".join(features),
                snapshot=folder.name,
                groups=group,
                sources=str(folder / "design.parquet"),
                predictions=pred,
                folds=str(folder / "folds.csv"),
            )
            additions[model].append(record)
            path = tables[portfolio].query("source_model==@orig and bps==20").iloc[0].to_dict()
            path.update(perf.loc[name].to_dict())
            path.update(
                id=key + "-20",
                source_model=key,
                predictions=pred,
                artifact=str(folder / "portfolio_returns.parquet"),
                strategy=name,
                groups=group,
            )
            additions[portfolio].append(path)
            requirement(
                "FEAT/" + key,
                group + " " + name,
                "adversarial",
                "scripts/field_checks.py",
                pred,
                "Sparse issuer coverage, retrospective",
            )
            requirement(
                "PATH/" + key,
                group + " monthly 20 bp",
                "adversarial",
                "src/vnresearch/verify.py",
                path["artifact"],
                "Historical fills",
            )
    for f, use, fit in [
        ("issuer_fields", "Balance gate with issuer dates. Flow checks only", False),
        ("daily", "Pooled balances", True),
        ("indications", "Event snapshots only", False),
        ("stock_flows", "Sample with missing dates", False),
        ("additional_daily", "KDC balance audit only, no scored observations", False),
        ("extra_fields", "Subsequent catalog audit", False),
    ]:
        path = STORE / (f + ".parquet")
        a = pd.read_parquet(path)
        dates = a.date if "date" in a else a.publication_date
        additions[inputs].append(
            {
                "local_path": str(path),
                "dataset": f,
                "rows": len(a),
                "tickers": a.ticker.nunique() if "ticker" in a else a.Symbol.nunique(),
                "start": dates.min(),
                "end": dates.max(),
                "schema": " ".join(a.columns),
                "sha256": sha(path),
                "source": "qc/field_requests.csv and qc/publication_date_evidence.csv",
                "processing": use,
                "scope": "Exploratory",
                "global_ml": fit,
                "regime_aware_ml": fit,
                "training": fit,
                "oos": fit,
                "experiments": "field-expanded" if fit else "audit",
                "new_use": use,
                "limitations": "See FUNDAMENTAL_RECOVERY_COVERAGE.md",
                "pit": "mixed A/B" if fit else "field-specific or excluded",
            }
        )
    for name, script, check, path, lim in [
        (
            "Inventory",
            "actual_inventory",
            "qc/selection_bias.csv",
            "qc/actual_alpha_inventory.csv",
            "External inventory unknown",
        ),
        (
            "Recovery",
            "field_values",
            "qc/issuer_fields.csv",
            "qc/final_period_status.csv",
            "Missing filings and release dates",
        ),
        (
            "Additional filings",
            "extra_catalog",
            "qc/additional_fields.csv",
            "qc/additional_archives.csv",
            "See period status",
        ),
        (
            "Controls",
            "adversarial",
            "scripts/field_checks.py",
            "docs/audit/final/expanded_controls.csv",
            "Exploratory attribution",
        ),
        (
            "Valuation",
            "remaining_inputs",
            "qc/valuation_points.csv",
            "data/recovery/field/indications.parquet",
            "Need share intervals",
        ),
        (
            "Macro and flow",
            "remaining_inputs",
            "docs/audit/evidence/remaining.log",
            "qc/stock_flows.csv",
            "Missing sessions and release vintages",
        ),
        (
            "Core replay",
            "replay_check",
            "scripts/check_freeze.py",
            "docs/audit/evidence/final-replay.log",
            "",
        ),
    ]:
        requirement("Final/" + name, name, script, check, path, lim)
    for name in names:
        result = pd.concat([tables[name], pd.DataFrame(additions[name])], ignore_index=True)
        if name in [portfolio, model]:
            assert result.iloc[:, 0].is_unique
        print(name, len(result))
        result.to_csv(DOC / (name + ".csv"), index=False)


if __name__ == "__main__":
    matrices()
