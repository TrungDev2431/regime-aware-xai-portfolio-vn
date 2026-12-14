"""Build the integrated edition from archived Core pages and verified aggregates."""

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from src.vnresearch.audit import sha
from src.vnresearch.figures import BLUE, RED, TEAL, canvas, save
from src.vnresearch.report import compile_pdf

D = Path("docs/audit")
S = D / "scope"
R = Path("reports/scope")
T = Path("slides/scope")
F = R / "figures"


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


def charts(c, models, paths):
    fig, axes = canvas()
    x = c.tail(5).iloc[::-1]
    for ax, k, title in zip(
        axes, ["ic", "sr"], ["Change in monthly Rank IC", "Change in net Sharpe"]
    ):
        ax.axvline(0, color=BLUE, lw=1)
        for i, (_, row) in enumerate(x.iterrows()):
            color = RED if row["high_" + k] < 0 else TEAL
            ax.plot([row["low_" + k], row["high_" + k]], [i, i], color=color, lw=2)
            ax.scatter(row["delta_" + k], i, s=65, color=color, zorder=3)
        ax.set_yticks(
            range(5),
            [
                "All + expanded HMM",
                "All + expanded GMM",
                "All + original GMM",
                "Domestic + original GMM",
                "Stocks + original GMM",
            ]
            if ax == axes[0]
            else [""] * 5,
        )
        ax.set_ylim(-0.55, 4.55)
        ax.set_title(title)
    save(fig, F / "paired")
    fig, axes = canvas()
    for ax, key, title in zip(axes, ["ic", "sharpe"], ["Monthly Rank IC", "Net Sharpe at 20 bp"]):
        for j, (n, label, color) in enumerate(
            [("global", "Global", BLUE), ("soft", "Regime-aware", TEAL)]
        ):
            tab = models if key == "ic" else paths
            vals = [
                tab.loc[p + n + ("" if key == "ic" else "-20"), key]
                for p in ["", "lag60_", "lag90_", "lag120_", "lag180_"]
            ]
            ax.scatter(np.arange(5) + 0.18 * j - 0.09, vals, s=75, color=color, label=label)
        ax.set_xticks(range(5), ["Stocks", "60 d", "90 d", "120 d", "180 d"])
        ax.set_title(title)
        ax.set_ylim(0, 0.085 if key == "ic" else 0.8)
        ax.legend(ncol=2, loc="upper left")
    save(fig, F / "delays")
    d = pd.read_csv(S / "tree_diagnostics.csv")
    fig, axes = canvas()
    for ax, k, title in zip(
        axes,
        ["regime_centered", "interaction"],
        ["Centered regime contribution", "Stock × regime interaction"],
    ):
        for n, label, color in [
            ("soft", "Stocks", BLUE),
            ("raw_soft", "Domestic", TEAL),
            ("all_soft", "All", RED),
        ]:
            z = d[d.model == n]
            ax.plot(z.year, z[k] * 100, "o-", color=color, label=label)
        ax.set_xticks(range(2021, 2025))
        ax.set_ylim(bottom=0)
        ax.set_title(title)
        ax.set_ylabel("Mean magnitude (return percentage points)")
        ax.legend(loc="upper left", ncol=3, fontsize=9)
    save(fig, F / "interaction")


def publish():
    T.mkdir(parents=True, exist_ok=True)
    for name in ["hmm.csv", "manifest.json", "verification.json"]:
        shutil.copyfile(Path("outputs/sensitivity") / name, S / name)
    models = pd.read_csv(S / "MODEL_FEATURE_USAGE_MATRIX.csv").set_index("experiment_id")
    paths = pd.read_csv(S / "PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv").set_index("id")
    trace(models, paths)
    c = pd.read_csv(S / "contrasts.csv")
    charts(c, models, paths)

    def table(pairs):
        text = "|Inputs|Global IC|With GMM IC|Global Sharpe|With GMM Sharpe|\n|---|---:|---:|---:|---:|\n"
        for label, a, b in pairs:
            text += f"|{label}|{models.loc[a, 'ic']:.4f}|{models.loc[b, 'ic']:.4f}|{paths.loc[a + '-20', 'sharpe']:.3f}|{paths.loc[b + '-20', 'sharpe']:.3f}|\n"
        return text

    stock = ("Stock controls", "global", "soft")
    controls = table(
        [
            stock,
            ("Domestic", "raw", "raw_soft"),
            ("Domestic + flow", "flow", "flow_soft"),
            ("Domestic + external", "external", "external_soft"),
            ("Both additions", "joint", "joint_soft"),
            ("All inputs", "all_global", "all_soft"),
        ]
    )
    lags = table(
        [stock] + [(f"{n} days", f"lag{n}_global", f"lag{n}_soft") for n in (60, 90, 120, 180)]
    )
    paper = (
        Path("reports/full/report.md")
        .read_text()
        .replace("](figures/", "](../full/figures/")
        .replace("project · DATA v1.0", "project · Core and exploratory extensions")
        .replace(
            " constrain generalization.",
            " constrain generalization. In exploratory tests with 23 shared controls, adding state probabilities reduced mean Rank IC. Accounting tests remain sensitive to assumed delays.",
        )
    )
    supplement = (
        Path("scripts/scope_sections.md")
        .read_text()
        .replace("@controls", controls)
        .replace("@lags", lags)
    )
    paper = paper.replace("# 14. Answers", supplement + "\n# 14. Answers").replace(
        "The tables directory", "The original reports/full/tables directory"
    )
    (R / "report.md").write_text(paper)
    deck = Path("slides/full/presentation.md").read_text()
    pages = ""
    for title, caption, fig in [
        (
            "The control set changes the result",
            "Each dot compares adding probabilities to the same inputs. Intervals use paired blocks. Only the first row is primary.",
            "paired",
        ),
        (
            "Less interaction with stock features",
            "With 23 shared controls, original GMM probabilities contribute little to differences between stocks. The tree budget stays fixed.",
            "interaction",
        ),
        (
            "Accounting delays change the portfolio conclusion",
            "Only the 120-day assumption favors the regime portfolio on Sharpe. All four comparisons remain exposed to revision bias.",
            "delays",
        ),
    ]:
        pages += f"## {title}\n\n{caption}\n\n\\centering\n\n![](../../reports/scope/figures/{fig}.pdf){{height=61%}}\n\n"
    pages += """## The 2023 HMM warning matters for interpretation

**Training check.** Ten more updates stabilized parameters. All 249 most probable states stayed the same. Only one session occupied the high-trend state.

**Initialization check.** A second seed still raised a warning. Two states changed. Replacing only 2023 probabilities also affected 2024 training.

**All-input net Sharpe at 20 bp**

- Global control 0.471
- Original expanded HMM 0.516
- Alternative initialization 0.463

Retain the original estimate and treat the ordering as uncertain.

"""
    (T / "presentation.md").write_text(
        deck.replace("## What the evidence supports", pages + "## What the evidence supports")
    )
    compile_pdf(R, "report")
    compile_pdf(T, "presentation", True)
    files = [
        *S.glob("*.csv"),
        *S.glob("*.json"),
        *F.glob("*"),
        *T.glob("*"),
        *R.glob("report.*"),
        *Path("reports/full/figures").glob("*.pdf"),
        Path("reports/full/report.md"),
        Path("slides/full/presentation.md"),
        D / "EXTENDED_CONTRASTS.csv",
        Path(__file__).relative_to(Path.cwd()),
        Path("scripts/scope_sections.md"),
        Path("scripts/scope_check.py"),
        Path("scripts/replay_scope.py"),
        Path("scripts/recovery.py"),
        Path("dashboard/app.py"),
    ]
    (R / "publication.json").write_text(
        json.dumps({str(f): sha(f) for f in files}, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    publish()
