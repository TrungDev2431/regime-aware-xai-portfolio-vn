"""Publish a new edition alongside the two prior publications."""

from scripts.check_recovery import (
    S,
    OLD,
    QC,
    PROC,
    OUT,
    FIN,
    RUNS,
    Path,
    pd,
    np,
    sha,
    json,
    dump,
    ROOT,
    data,
)
from src.vnresearch.report import compile_pdf
from src.vnresearch.figures import canvas, save, BLUE, TEAL, RED

R = Path("reports/recovered")
T = Path("slides/recovered")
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


def publish():
    trace()
    T.mkdir(exist_ok=True, parents=True)
    m = pd.read_csv(S / (M + ".csv")).set_index("experiment_id")
    p = pd.read_csv(S / (P + ".csv")).set_index("id")

    def metrics(n):
        return (
            m.loc[n, "ic"],
            m.loc[n, "precision5"],
            p.loc[n + "-20", "sharpe"],
            p.loc[n + "-20", "cagr"],
            p.loc[n + "-20", "drawdown"],
        )

    def table(entries):
        v = "|Specification|Rank IC|Precision|Sharpe|CAGR|Drawdown|\n|---|---:|---:|---:|---:|---:|\n"
        for name, n in entries:
            a, b, c, d, e = metrics(n)
            v += f"|{name}|{a:.4f}|{b:.3f}|{c:.3f}|{d:.1%}|{e:.1%}|\n"
        return v

    labels = ["Momentum", "Global", "GMM", "Raw", "Raw + GMM"]
    names = ["momentum", "global", "soft", "raw", "raw_soft"]
    fig, (a, b) = canvas()
    z = pd.read_csv(QC / "available_daily.csv", parse_dates=["date"])
    a.fill_between(z.date, 0, z.outside, color=TEAL, alpha=0.8, label="Outside dated VN30")
    a.plot(z.date, z.eligible, color=BLUE, label="All eligible")
    a.set_title("Daily eligible securities")
    a.legend(loc="center right")
    for j, (prefix, label, color) in enumerate(
        [
            ("", "Dated VN30", BLUE),
            ("available/", "Available", TEAL),
            ("liquid20/", "Higher floor", RED),
        ]
    ):
        ns = names if j < 2 else names[:3]
        b.scatter(
            [metrics(prefix + n)[2] for n in ns],
            np.arange(len(ns)) + 0.16 * (j - 1),
            color=color,
            label=label,
            s=50,
        )
    b.set_yticks(range(5), labels)
    b.set_ylim(-0.6, 6)
    b.legend(loc="upper left", fontsize=9, ncol=2)
    b.set_title("Net Sharpe at 20 bp")
    save(fig, R / "figures/universe")
    fig, (a, b) = canvas()
    for key, label, color in [("verified", "FPT · A", BLUE), ("conservative", "HPG · B", TEAL)]:
        v = pd.read_parquet(PROC / f"fundamental_pit_{key}.parquet")
        a.scatter(v.date, v.leverage, label=label, color=color, s=3)
    a.legend(markerscale=4)
    a.set_title("Disclosed liabilities / assets")
    ns = ["global", "soft"]
    for i, (k, label, color) in enumerate(
        [
            ("", "Stocks", BLUE),
            ("disclosure/strict_", "FPT balances", TEAL),
            ("placebo/", "Two constants", RED),
        ]
    ):
        b.scatter(
            [metrics(k + n)[0] for n in ns],
            np.arange(2) + 0.12 * (i - 1),
            color=color,
            label=label,
            s=60,
        )
    b.set_yticks([0, 1], ["Global", "GMM"])
    b.set_ylim(-0.4, 1.8)
    b.set_title("Mean monthly Rank IC")
    b.legend(ncol=2, fontsize=9)
    save(fig, R / "figures/fiscal")
    additions = (
        Path("scripts/recovery_sections.md")
        .read_text()
        .replace("@available", table([(label, "available/" + n) for label, n in zip(labels, names)]))
        .replace(
            "@accounting",
            table(
                [
                    (label, k + n)
                    for label, k, n in [
                        ("A global", "disclosure/strict_", "global"),
                        ("A mixture", "disclosure/strict_", "soft"),
                        ("B global", "disclosure/bydate_", "global"),
                        ("B mixture", "disclosure/bydate_", "soft"),
                        ("Constant global", "placebo/", "global"),
                        ("Constant mixture", "placebo/", "soft"),
                    ]
                ]
            ),
        )
    )
    paper = (
        Path("reports/scope/report.md")
        .read_text()
        .replace("](figures/", "](../scope/figures/")
        .replace("# 14. Answers", additions + "\n# 14. Answers")
    )
    paper = (
        paper.replace(
            "The absent market-wide archive and incomplete action register limit these results to the historical roster.",
            "The accounting sensitivity uses the dated roster. Sections 13E and 13F extend the study.",
        )
        .replace(
            "The integrated edition links 53 scores and 103 distinct portfolio paths in the audit matrices under docs/audit/scope.",
            "The recovery edition links 81 scores and 264 portfolio scenarios in docs/audit/recovered.",
        )
        .replace(
            "The file set contains neither verified statement publication vintages nor a market-wide security history. No fundamental, valuation or broad-universe trial can establish a result here.",
            "The original freeze lacked dated statement vintages. The later recovery is reported separately.",
        )
        .replace(
            "Accounting tests remain sensitive to assumed delays.",
            "With membership relaxed, momentum led the available sample. Sparse issuer evidence cannot establish an accounting benefit.",
        )
    )
    (R / "report.md").write_text(paper)
    deck = Path("slides/scope/presentation.md").read_text()
    pages = ""
    for title, caption, key in [
        (
            "Relaxing membership changes the sample",
            "All 49 names came from the historical roster union. Momentum leads at both liquidity floors. The ordering of the two stock models reverses.",
            "universe",
        ),
        (
            "Two issuers provide usable balance sheets",
            "FPT has dated disclosures. Hòa Phát uses conservative dates. Replacing the two FPT fields with constants reproduces every regime-aware score.",
            "fiscal",
        ),
    ]:
        pages += f"## {title}\n\n{caption}\n\n\\centering\n\n![](../../reports/recovered/figures/{key}.pdf){{height=61%}}\n\n"
    (T / "presentation.md").write_text(
        deck.replace(
            "## What the evidence supports", pages + "## What the evidence supports"
        ).replace(
            "No reliable accounting vintages or broad-universe validation",
            "Sparse accounting coverage and a selected universe",
        )
    )
    compile_pdf(R, "report")
    compile_pdf(T, "presentation", True)
    dump(
        R / "publication.json",
        data.digest_map(
            [
                *S.glob("*.csv"),
                *T.glob("*"),
                *R.glob("report.*"),
                *(R / "figures").glob("*"),
                *QC.glob("RECOVERY_*json"),
                QC / "fundamental_pit_qc.json",
                QC / "recovered_shap.csv",
                QC / "available_daily.csv",
                QC / "macro_recovery.csv",
                QC / "disclosure_recovery_status.csv",
            ]
        ),
    )


if __name__ == "__main__":
    publish()
