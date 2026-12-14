"""Map the original requirements to inspected runs. Run from the project root after publication."""

import hashlib
import json
import re
from pathlib import Path

import pandas as pd

audit = Path("docs/audit")
out = Path("outputs/replay-full")
tables = Path("reports/full/tables")
data = next(Path(".").glob("KE_HOACH*.md"))
design = Path("regime_aware_quant_research_full_report.md")
src = "src/vnresearch/"
log = "docs/audit/evidence/"
P, L, B, N = "PASS", "PASS_WITH_LIMITATIONS", "BLOCKED", "NOT_EXECUTED"
groups = {}
requirements = []
experiments = []


def group(
    key, implementation, verification, artifact, limitation="", action="", scope="Core", status=None
):
    groups[key] = {
        "scope": scope,
        "implementation": implementation,
        "verification": verification,
        "artifact": artifact,
        "status": status or (L if limitation else P),
        "remaining_work": action or "None in scope",
        "limitation": limitation or "None observed for this check",
    }


def blocked(key, evidence, limitation, action):
    group(
        key,
        "docs/audit/REMAINING_LIMITATIONS.md",
        evidence,
        "No validated experiment",
        limitation,
        action,
        "Extension",
        B,
    )


def add(uid, source, title, key, **fields):
    row = dict(id=uid, source=str(source), requirement=title, **groups[key])
    row.update(fields)
    requirements.append(row)
    return row


def register():
    qc = "qc/FINAL_QC_REPORT.json"
    info = "docs/audit/DATA_VERIFICATION_REPORT.md"
    test = log + "pytest.log"
    cmp = str(tables / "paired.csv")
    verify = log + "full-verification.json"
    proxy = "Historical adjusted-price proxy and sparse membership checks"
    extra = "Independent action and membership audit before broader use"
    group(
        "repo",
        "scripts/snapshot.py",
        "qc/branch_file_inventory.csv",
        "docs/audit/BRANCH_INTEGRATION_REPORT.md",
    )
    group(
        "raw",
        src + "audit.py",
        log + "freeze-replay.log",
        "qc/dataset_inventory.csv",
        "Authorized local inputs required",
        "Retain source archive",
    )
    group("data", src + "data.py", qc, "data/research/research_panel_core.parquet", proxy, extra)
    group("qc", src + "data.py", log + "freeze-replay.log", "qc/DATA_v1.0.json", proxy, extra)
    group(
        "stock",
        src + "data.py",
        "qc/DATA_ISSUES.csv",
        "data/processed/stock_daily_core_clean.parquet",
        "10 missing member quotes and 153 masked ranges",
        "Obtain independent bars",
    )
    group(
        "index",
        src + "data.py",
        "docs/DATA_LINEAGE.md",
        "data/processed/market_features.parquet",
        "Index series spliced on documented dates",
        "Confirm against exchange archive",
    )
    group(
        "universe",
        "config/membership.csv",
        qc,
        "data/processed/universe_vn30_daily.parquet",
        "Historical VN30 only. One weight per day",
        "Obtain full dated weights",
    )
    group(
        "master",
        src + "audit.py",
        "qc/alpha_market_inventory.csv",
        "data/processed/stock_master_alpha.parquet",
        "Alpha identifiers only. ROS added in panel",
        "Require issuer IDs for expansion",
    )
    group(
        "action",
        src + "audit.py",
        "docs/DATA_LINEAGE.md",
        "qc/transition_reconciliation.csv",
        "Empirical adjustments and MWG correction. Two unresolved transitions",
        "Verify against official events",
    )
    group(
        "market",
        src + "data.py",
        qc,
        "data/processed/market_features.parquet",
        "Eligible roster and market proxies",
        "Check sensitivity with more history",
    )
    group(
        "accounts",
        src + "audit.py",
        qc,
        "qc/fundamental_qc.csv",
        "Regulatory lag only. Audit of contributor tables",
        "Obtain original filings and timestamps",
        "Extension",
    )
    group(
        "flow",
        src + "data.py",
        qc,
        "data/processed/foreign_flow.parquet",
        "Observed aggregate flow only with gaps",
        "Obtain complete symbol-level records",
        "Extension",
    )
    group(
        "ext",
        src + "data.py",
        "qc/macro_external_qc.csv",
        "data/processed/external_market_features.parquet",
        "Prior date cannot guarantee release vintage",
        "Verify publication records",
        "Extension",
    )
    group(
        "sector",
        src + "portfolio.py",
        test,
        "outputs/replay-full/sector.csv",
        "Static mapping for attribution only",
        "Obtain effective-dated classifications",
        "Extension",
    )
    for key, reason, action, evidence in [
        (
            "broad",
            "1,921-security archive absent",
            "Source full historical panel with entry and exit events",
            "qc/branch_file_inventory.csv",
        ),
        (
            "events",
            "Official action history incomplete",
            "Reconcile amount and ex-date per security",
            info,
        ),
        ("list", "Listing and exit events unavailable", "Acquire dated lifecycle records", qc),
        (
            "pit",
            "Original publication and revision history missing",
            "Recover contemporaneous filing vintages",
            "qc/fundamental_qc.csv",
        ),
        (
            "value",
            "Share history and financial vintages unverified",
            "Reconcile effective shares, prices and releases",
            qc,
        ),
        (
            "macro",
            "No verified publication-time history",
            "Obtain as-released economic series",
            "qc/macro_external_qc.csv",
        ),
        (
            "commodity",
            "No validated continuous tradable series",
            "Verify contract rolls, timestamps and units",
            "qc/macro_external_qc.csv",
        ),
        (
            "micro",
            "No bid, ask or order book",
            "Obtain historical quotes and fills",
            "qc/dataset_inventory.csv",
        ),
        (
            "prop",
            "No reliable proprietary flow",
            "Acquire observed transactions",
            "qc/dataset_inventory.csv",
        ),
        (
            "symflow",
            "No verified stock-level foreign trades",
            "Source dated per-stock transactions",
            qc,
        ),
        ("pitsector", "Only static mapping", "Obtain sector histories", info),
        ("weight", "Sparse weights", "Acquire full dated weights", qc),
    ]:
        blocked(key, evidence, reason, action)
    group("contract", "docs/DATA_DICTIONARY.md", log + "freeze-replay.log", "docs/DATA_LINEAGE.md")
    group("test", "tests/test_research.py", test, log + "equality.log")
    group(
        "repro",
        "scripts/replay_check.py",
        log + "equality.log",
        "docs/audit/REPRODUCIBILITY_REPORT.md",
        "Exact comparisons need original local artifacts",
        "Retain archived run",
    )
    group(
        "decision", "docs/audit/PROTOCOL.md", "docs/audit/RECOVERY.md", "docs/audit/DECISION_LOG.md"
    )
    group("dashboard", "dashboard/app.py", test, log + "dashboard-startup.log")
    group("slides", src + "manuscript.py", log + "final-render.log", "slides/full/presentation.pdf")
    group(
        "paper",
        src + "manuscript.py",
        log + "final-render.log",
        "reports/full/report.pdf",
        proxy,
        extra,
    )
    group("fig", src + "figures.py", test, "reports/full/figures")
    group("summary", src + "report.py", test, str(tables / "comparison.csv"), proxy, extra)
    group(
        "interpret",
        src + "comparison.py",
        cmp,
        "reports/full/report.md",
        "Only 47 labeled monthly dates. See sections 8 and 14",
        "Validate on new dates",
    )
    for key, module, evidence, artifact, limitation in [
        (
            "features",
            "features",
            test,
            "features.parquet",
            "Same-date eligible population with missing features",
        ),
        ("target", "features", verify, "targets20.parquet", "December 2024 right censored"),
        (
            "regime",
            "regime",
            test,
            "regime_diagnostics.csv",
            "Annual label alignment imperfect. Early HMM3 likelihood warning",
        ),
        ("fit", "models", log + "equality.log", "folds.csv", "Four test years"),
        (
            "prediction",
            "models",
            log + "equality.log",
            "predictions.parquet",
            "Fixed budget and short OOS sample",
        ),
        ("metric", "evaluation", verify, "predictive.csv", "Dependent observations"),
        ("allocation", "portfolio", test, "target_weights.parquet", "Long-only, friction proxy"),
        ("portfolio", "portfolio", verify, "performance.csv", "End-of-day execution assumed"),
        (
            "account",
            "portfolio",
            verify,
            "portfolio_returns.parquet",
            "Execution proxy. Price-only indices",
        ),
        (
            "cost",
            "portfolio",
            verify,
            "transaction_costs.parquet",
            "Flat cost per absolute traded amount",
        ),
        ("explain", "evaluation", test, "shap.parquet", "M0 and M2 only. Associational"),
        (
            "stability",
            "evaluation",
            test,
            "importance_year.csv",
            "Sparse states and sampling frequency differences",
        ),
        (
            "ablate",
            "models",
            log + "equality.log",
            "predictive.csv",
            "Exploratory comparisons, no multiplicity correction",
        ),
        (
            "robust",
            "portfolio",
            verify,
            "performance.csv",
            "One-factor sensitivities on the same test dates",
        ),
    ]:
        group(
            key,
            src + module + ".py",
            evidence,
            str(out / artifact),
            limitation,
            "Independent future validation",
        )
    group(
        "crawl",
        "scripts/supplement.py",
        "qc/branch_file_inventory.csv",
        "No full crawl log",
        "No broad crawl executed",
        "Requires authorized archive access",
        "Extension",
        N,
    )


def specifications():
    rows = [
        (
            data,
            "data raw raw qc decision raw raw raw accounts accounts accounts accounts ext ext ext data data data repo decision broad pit flow broad broad contract contract raw contract repo qc qc decision decision decision",
        ),
        (
            design,
            "paper paper interpret interpret interpret interpret data raw stock index universe sector action accounts pit value value flow prop market market ext ext macro commodity micro decision contract data data features target market regime prediction prediction fit regime metric explain stability allocation allocation allocation account account cost portfolio ablate robust contract decision test interpret qc prediction summary fig dashboard repo decision repro test paper paper decision decision interpret raw data raw contract slides interpret paper decision",
        ),
    ]
    checkkeys = [
        "raw",
        "broad",
        "broad",
        "stock",
        "raw",
        "crawl",
        "raw",
        "stock",
        "stock",
        "accounts",
        "accounts",
        "pit",
        "pit",
        "value",
        "value",
        "value",
        "accounts",
        "contract",
        "ext",
        "flow",
        "ext",
        "macro",
        "ext",
        "ext",
        "commodity",
        "macro",
        "contract",
        "master",
        "action",
        "action",
        "action",
        "stock",
        "broad",
        "universe",
        "broad",
        "market",
        "market",
        "data",
        "contract",
        "contract",
        "qc",
        "action",
        "universe",
        "pit",
        "fit",
        "fit",
        "regime",
        "fit",
        "account",
        "cost",
        "fit",
        "stock",
        "action",
        "stock",
        "stock",
        "index",
        "index",
        "universe",
        "list",
        "list",
        "sector",
        "events",
        "events",
        "events",
        "events",
        "accounts",
        "accounts",
        "accounts",
        "pit",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "flow",
        "prop",
        "market",
        "market",
        "market",
        "ext",
        "ext",
        "macro",
        "commodity",
    ]
    i = 0
    for file, keys in rows:
        text = file.read_text()
        for (n, title), key in zip(
            re.findall(r"^# (\d+)\. (.+)$", text, re.MULTILINE), keys.split(), strict=True
        ):
            add(("D" if file == data else "R") + n, file, title, key)
        for item in re.findall(r"^- \[ \] (.+)$", text, re.MULTILINE):
            add(f"Check{i + 1}", file, item, checkkeys[i])
            i += 1
    assert i == len(checkkeys)
    steps = "raw qc universe action features market target prediction regime prediction fit allocation cost explain pit regime prediction allocation allocation stability ablate robust dashboard paper"
    for (n, title), key in zip(
        re.findall(r"^(\d\d)\. (.+)$", text.split("# 76.")[1], re.MULTILINE),
        steps.split(),
        strict=True,
    ):
        add("Step" + n, design, title, key)
    for tag, pattern, keys in [
        (
            "RQ",
            r"^\*\*RQ(\d)\.\*\* (.+)$",
            "regime market stability interpret explain portfolio cost stability",
        ),
        ("H", r"^- H(\d): (.+)$", "regime stability interpret explain portfolio cost"),
    ]:
        for (n, title), key in zip(
            re.findall(pattern, text, re.MULTILINE), keys.split(), strict=True
        ):
            add(
                tag + n,
                design,
                title,
                key,
                artifact="reports/full/report.md",
                verification=groups[key]["artifact"],
            )
    figures = "market coverage market market market missing coverage coverage states states state_returns state_returns transitions transitions ic ranking shap shap drift nav nav turnover turnover exposure cost"
    items = re.findall(r"^\d+\. (.+)$", text.split("# 58.")[1].split("# 59.")[0], re.MULTILINE)
    for j, (item, fig) in enumerate(zip(items, figures.split(), strict=True), 1):
        add(f"Fig{j}", design, item, "fig", artifact=f"reports/full/figures/{fig}.pdf")
    for (letter, name), key in zip(
        re.findall(r"^## Experiment ([A-H])\n(.+)$", text, re.MULTILINE),
        [
            "prediction",
            "prediction",
            "fit",
            "portfolio",
            "portfolio",
            "allocation",
            "cost",
            "stability",
        ],
        strict=True,
    ):
        experiments.append(add("Exp" + letter, design, name, key))
    for key, title in [
        ("pit", "PIT fundamental model"),
        ("value", "Valuation model"),
        ("broad", "Dynamic expanded universe"),
        ("macro", "Release-vintage macro model"),
        ("symflow", "Foreign flow by stock"),
        ("events", "Certified total returns"),
        ("pitsector", "Sector features as of signal date"),
        ("weight", "Official weight replication"),
        ("prop", "Proprietary trading"),
        ("commodity", "Commodity extension"),
        ("micro", "Order-book execution"),
    ]:
        experiments.append(add("Excluded-" + key, design, title, key))
    for j, key in enumerate(
        [
            "repo",
            "repo",
            "qc",
            "target",
            "fit",
            "regime",
            "prediction",
            "portfolio",
            "explain",
            "robust",
            "test",
            "paper",
        ]
    ):
        add(
            "Phase" + str(j),
            "Master task",
            [
                "Audit",
                "Integration",
                "Verification",
                "Features and labels",
                "Validation",
                "States",
                "ML",
                "Portfolio",
                "XAI",
                "Robustness",
                "Acceptance",
                "Delivery",
            ][j],
            key,
        )
    for j, key in enumerate(
        [
            "repo",
            "qc",
            "decision",
            "interpret",
            "interpret",
            "robust",
            "test",
            "repro",
            "explain",
            "fig",
            "dashboard",
            "paper",
            "slides",
            "interpret",
            "decision",
        ]
    ):
        add(
            "Delivery" + str(j + 1),
            "Continuation",
            [
                "Recovery",
                "Data limits",
                "Traceability",
                "M0 to M3",
                "Inference",
                "Extensions",
                "Tests",
                "Clean rerun",
                "SHAP",
                "Figures",
                "Dashboard",
                "Report",
                "Deck",
                "Scientific audit",
                "Repository",
            ][j],
            key,
        )

    for label in ["Elastic Net", "CatBoost", "Probability-weighted expert mixture"]:
        experiments.append(
            add(
                "Optional-" + label.replace(" ", "-"),
                design,
                label,
                "prediction",
                status=N,
                scope="Extension",
                implementation="docs/audit/PROTOCOL.md",
                verification=str(out / "folds.csv"),
                artifact="Outside the fixed model set",
                limitation="No predeclared incremental test for this optional learner",
                remaining_work="Use a future protocol and new test period if justified",
            )
        )
    for j, key in enumerate(
        ["data", "features", "prediction", "pit", "regime", "allocation", "robust", "dashboard"], 1
    ):
        title = re.search(rf"^## Phase {j} — (.+)$", text.split("# 66.")[1], re.MULTILINE)[1]
        add(f"DesignPhase{j}", design, title, key)
    for row in requirements:
        uid = row["id"]
        if uid in {"D30", "D19"}:
            row.update(
                status=L,
                limitation="Independent computational review only",
                remaining_work="Human cross-review is separate",
            )
        if uid in {"R65", "R52", "R8", "D32", "Delivery6"}:
            row.update(
                status=L,
                limitation="Only supported inputs included. See individual blocked rows",
                remaining_work="Obtain missing extension sources",
            )
        if uid == "Delivery3":
            row.update(
                implementation="scripts/trace.py",
                verification=log + "delivery-equality.log",
                artifact="docs/audit/REQUIREMENTS_TRACEABILITY.csv",
            )
        if uid == "Delivery1":
            row.update(verification=log + "equality.log", artifact="docs/audit/RECOVERY.md")
        if uid == "Delivery14":
            row.update(artifact="docs/audit/SCIENTIFIC_VALIDITY_REPORT.md")
        if uid == "Delivery15":
            row.update(artifact="README.md", verification="docs/audit/FINAL_PROJECT_AUDIT.md")
        if uid in {
            "Step16",
            "Step17",
            "Step18",
            "Step19",
            "Step20",
            "Step21",
            "Step22",
            "Step23",
            "R59",
            "R41",
            "R44",
            "DesignPhase5",
            "DesignPhase6",
            "DesignPhase7",
        }:
            row["scope"] = "Extension"


def executed():
    run = json.loads((out / "run.json").read_text())
    assert run["status"] == L and not run.get("cached")
    for path, value in run["artifacts"].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == value, path
    fold = pd.read_csv(out / "folds.csv")
    perf = pd.read_csv(out / "performance.csv")
    assert len(fold) == 120 and len(perf) == 80 and not perf.duplicated(["strategy", "bps"]).any()
    for name, g in pd.read_csv(out / "regime_diagnostics.csv").groupby("family"):
        assert len(g) == 6
        experiments.append(
            add(
                "State-" + name,
                design,
                name + " annual assignments 2019–24",
                "regime",
                limitation="2019 likelihood dip"
                if g.likelihood_decrease.any()
                else "Relative ordered states",
            )
        )
    for row in pd.read_csv(out / "predictive.csv").itertuples():
        f = fold.loc[fold.model.eq(row.model)]
        assert len(f) == 4 and f.status.eq(L).all()
        key = {
            "flow": "flow",
            "external": "ext",
            "global": "prediction",
            "soft": "prediction",
            "hmm3": "regime",
        }.get(row.model, "ablate")
        experiments.append(
            add(
                "Score-" + row.model,
                "config/full.json",
                f"{row.model} horizon {f.horizon.iloc[0]}, {row.dates} dates, IC {row.ic:.6f}",
                key,
                implementation=src + "models.py",
                verification=str(out / "folds.csv"),
                artifact=str(out / "predictive.csv"),
            )
        )
    for r in perf.itertuples():
        key = {"flow": "flow", "external": "ext", "hmm3": "regime"}.get(r.strategy, "portfolio")
        experiments.append(
            add(
                f"Portfolio-{r.strategy}-{r.bps}",
                "config/full.json",
                f"{r.strategy} at {r.bps} bp, {int(r.days)} sessions, Sharpe {r.sharpe:.6f}",
                key,
                implementation=src + "portfolio.py",
                verification=log + "full-verification.json",
                artifact=str(out / "performance.csv"),
            )
        )
    for r in pd.read_csv(tables / "fill_stress.csv").itertuples():
        experiments.append(
            add(
                "Stress-" + r.strategy,
                "Exploratory",
                f"{r.strategy} reject single-price or incomplete ranges, Sharpe {r.sharpe:.6f}",
                "portfolio",
                implementation=src + "comparison.py",
                verification=log + "pytest.log",
                artifact=str(tables / "fill_stress.csv"),
                scope="Extension",
            )
        )


if __name__ == "__main__":
    register()
    specifications()
    executed()
    for name, entries in [
        ("REQUIREMENTS_TRACEABILITY", requirements),
        ("EXPERIMENT_COMPLETION_MATRIX", experiments),
    ]:
        df = pd.DataFrame(entries)
        assert df.id.is_unique and df.notna().all().all()
        for row in entries:
            for col in ("implementation", "verification", "artifact"):
                if col == "artifact" and row["status"] in {B, N}:
                    continue
                assert Path(row[col]).exists(), row[col]
        df.to_csv(audit / (name + ".csv"), index=False)
        print(name, len(df), df.status.value_counts().to_dict())
