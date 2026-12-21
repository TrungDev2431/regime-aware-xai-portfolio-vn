"""Build both publications offline, either from checked-in exhibits or the local replay."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import pandas as pd

REPORT = Path("report")
TABLES = REPORT / "tables"
FINAL = Path("docs/audit/final")
SOURCE = Path("outputs/replay-full")


def exhibits():
    def table(name):
        return pd.read_csv(TABLES / f"{name}.csv")

    def write(name, header, rows):
        lines = [r"\begin{tabular}{@{}l" + "r" * (len(header) - 1) + r"@{}}", r"\toprule"]
        for i, row in enumerate([header, *rows]):
            assert len(row) == len(header)
            lines.append(" & ".join(str(x) for x in row) + r" \\")
            if i == 0:
                lines.append(r"\midrule")
        lines.extend([r"\bottomrule", r"\end{tabular}"])
        (TABLES / f"{name}.tex").write_text("\n".join(lines) + "\n")

    groups = table("feature_sets")
    write(
        "feature_sets",
        ["Inputs", "Base IC", "State IC", "Base SR", "State SR"],
        [
            [
                r.inputs,
                f"{r.base_ic:.4f}",
                f"{r.plus_ic:.4f}",
                f"{r.base_sharpe:.3f}",
                f"{r.plus_sharpe:.3f}",
            ]
            for r in groups.itertuples()
        ],
    )
    states = table("states")
    write(
        "states",
        ["Trend", "Days", "Return", "Vol.", "DD", "Breadth", "Corr.", "Value"],
        [
            [
                label,
                r.days,
                f"{100 * r.daily:.2f}",
                f"{100 * r.vol:.2f}",
                f"{100 * r.dd:.1f}",
                f"{100 * r.breadth:.1f}",
                f"{r.corr:.2f}",
                f"{r.value / 1e9:.1f}",
            ]
            for label, r in zip(["Low", "Middle", "High"], states.itertuples(), strict=True)
        ],
    )
    comp = table("comparison")
    write(
        "scores",
        ["Signal", "Rank IC", "P@5", "CAGR", "Vol.", "Sharpe", "Max DD", "Turn."],
        [
            [
                r.model,
                f"{r.ic:.4f}",
                f"{r.precision5:.3f}",
                f"{100 * r.cagr:.1f}",
                f"{100 * r.vol:.1f}",
                f"{r.sharpe:.3f}",
                f"{100 * r.drawdown:.1f}",
                f"{r.annual_turnover:.2f}",
            ]
            for r in comp.itertuples()
        ],
    )
    pred = table("predictive").set_index("model")
    perf = table("performance").query("bps==20").set_index("strategy")
    alternatives = {
        "ols": "Linear regression",
        "logit": "Logistic class score",
        "forest": "Random forest",
        "lightgbm": "LightGBM",
        "hard": "Hard GMM",
        "separate": "Separate trees",
        "gmm2": "GMM (2)",
        "gmm4": "GMM (4)",
        "kmeans3": "K-means (3)",
        "hmm3": "Filtered HMM (3)",
    }
    write(
        "alternatives",
        ["Specification", "Rank IC", "P@5", "Sharpe", "Max DD (\\%)"],
        [
            [
                label,
                f"{pred.loc[key, 'ic']:.4f}",
                f"{pred.loc[key, 'precision5']:.3f}",
                f"{perf.loc[key, 'sharpe']:.3f}",
                f"{100 * perf.loc[key, 'drawdown']:.1f}",
            ]
            for key, label in alternatives.items()
        ],
    )
    variants = {
        "10": "Ten holdings",
        "20pct": "Top fifth",
        "inverse": "Inverse volatility",
        "minvar": "Minimum variance",
        "exposure": "Variable exposure",
        "h5": "Five-day target",
        "weekly": "Weekly trading",
        "rolling": "Two-year window",
        "depth2": "Depth two",
        "depth4": "Depth four",
        "seed7": "Seed seven",
    }
    write(
        "variants",
        ["Change", "M0 SR", "M2 SR", "M0 turnover", "M2 turnover"],
        [
            [
                label,
                *[
                    f"{perf.loc[n + '_' + key, col]:.3f}"
                    for col in ["sharpe", "annual_turnover"]
                    for n in ["global", "soft"]
                ],
            ]
            for key, label in variants.items()
        ],
    )
    ctr = pd.read_csv(FINAL / "expanded_controls.csv")
    write(
        "controls",
        ["Inputs", "Method", "Rank IC", "P@5", "Sharpe", "Turn.", "Swaps"],
        [
            [
                {"global": "M0", "soft": "M2"}[r.family],
                r.control,
                f"{r.ic:.4f}",
                f"{r.precision5:.3f}",
                f"{r.sharpe:.3f}",
                f"{r.turnover:.2f}",
                r.replaced_positions,
            ]
            for r in ctr.itertuples()
            if r.control != "F5"
        ],
    )
    byyear = table("ic_year").pivot(index="year", columns="model", values="ic")
    influence = table("influence").query("left=='soft' and right=='global'").set_index("omitted_year")
    annual = (
        table("performance_year")
        .query("bps==20")
        .pivot(index="year", columns="strategy", values="sharpe")
    )
    write(
        "years",
        ["Year", "M0 IC", "M2 IC", "M0 SR", "M2 SR", r"Excl. $\Delta$IC", r"Excl. $\Delta$SR"],
        [
            [
                y,
                *[f"{df.loc[y, n]:.3f}" for df in [byyear, annual] for n in ["global", "soft"]],
                f"{influence.loc[y, 'delta_ic']:.3f}",
                f"{influence.loc[y, 'delta_sharpe']:.3f}",
            ]
            for y in byyear.index
        ],
    )


def compile_pdf(folder, job):
    with TemporaryDirectory(dir=folder) as build:
        output = Path(build)
        subprocess.run(
            [
                "latexmk",
                "-pdf",
                "-interaction=nonstopmode",
                "-halt-on-error",
                "-jobname=" + job,
                "-outdir=" + output.name,
                "main.tex",
            ],
            cwd=folder,
            check=True,
        )
        log = (output / f"{job}.log").read_text(errors="replace")
        problems = [
            line
            for line in log.splitlines()
            if any(
                s in line
                for s in (
                    "Overfull",
                    "undefined",
                    "multiply defined",
                    "Missing character",
                    "destination with the same identifier",
                )
            )
        ]
        if problems:
            raise ValueError(problems)
        shutil.copyfile(output / f"{job}.pdf", folder / f"{job}.pdf")


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def manifest():
    paths = [
        p
        for root in [
            REPORT,
            Path("slides"),
            Path("results/v12"),
            Path("results/data_comparison"),
            Path("data_audit"),
            Path("docs/audit/scope"),
            Path("docs/audit/recovered"),
            FINAL,
        ]
        for p in root.rglob("*")
        if p.is_file()
        and p.suffix in {".tex", ".pdf", ".png", ".csv", ".bib", ".json"}
        and p.name != "publication.json"
    ]
    paths.extend(Path("qc").glob("RECOVERY_*_v1.json"))
    paths.extend(Path("dashboard").rglob("*.py"))
    paths.extend(
        map(
            Path,
            [
                "docs/audit/EXTENDED_CONTRASTS.csv",
                "scripts/recovery.py",
                "scripts/replay_scope.py",
                "scripts/scope_check.py",
                "scripts/trace_scope.py",
                "scripts/trace_recovery.py",
                "scripts/publish.py",
                "scripts/revision_exhibits.py",
                "config/hien-v12.json",
                "scripts/hien_data.py",
                "scripts/hien_fit.py",
                "scripts/hien_results.py",
                "scripts/hien_exhibits.py",
                "src/vnresearch/figures.py",
                "src/vnresearch/report.py",
            ],
        )
    )
    paths.extend(
        Path("qc") / name
        for name in "available_daily.csv disclosure_recovery_status.csv fundamental_pit_qc.json macro_recovery.csv recovered_shap.csv final_period_status.csv valuation_points.csv".split()
    )
    record = {
        "data": digest(Path("qc/DATA_v1.0.json")),
        "source": str(SOURCE),
        "files": {str(p): digest(p) for p in sorted(paths)},
    }
    (REPORT / "publication.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Verify the full replay and regenerate charts and source CSVs",
    )
    args = parser.parse_args()
    os.environ["SOURCE_DATE_EPOCH"] = "1797292800"
    if args.refresh:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "src.vnresearch",
                "generate-report",
                "--config",
                "full",
                "--output",
                SOURCE.name,
            ],
            check=True,
        )
        subprocess.run([sys.executable, "-m", "scripts.revision_exhibits"], check=True)
    subprocess.run([sys.executable, "-m", "scripts.hien_exhibits"], check=True)
    exhibits()
    compile_pdf(REPORT, "report")
    compile_pdf(Path("slides"), "presentation")
    manifest()
