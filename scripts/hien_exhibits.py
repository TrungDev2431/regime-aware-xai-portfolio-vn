"""Public, deterministic exhibit build and cross-check of the matched experiments."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch

from scripts.hien_data import CMP, RES, require
from src.vnresearch.figures import BLUE, TEAL, plt, save

FIG = Path("report/figures")
TABLE = Path("report/tables")
NAMES = ["all_global", "asia_global", "all_soft", "asia_soft"]
LABELS = ["Global, original", "Global, regional", "GMM, original", "GMM, regional"]


def verify_public():
    ic = pd.read_csv(RES / "monthly_ic.csv", index_col=0)
    nav = pd.read_csv(RES / "wealth.csv", index_col=0)
    r = nav.pct_change(fill_method=None)
    r.iloc[0] = nav.iloc[0] - 1
    m = pd.read_csv(RES / "metrics.csv", index_col="model")
    require(
        len(ic) == 47 and len(nav) == 978 and ic.index.is_unique and nav.index.is_unique, "sample"
    )
    for metric, s in [
        ("rank_ic", ic.mean()),
        ("ic_sd", ic.std()),
        ("sharpe", r.mean() * np.sqrt(252) / r.std()),
        ("volatility", r.std() * np.sqrt(252)),
        ("cumulative", nav.iloc[-1] - 1),
        ("drawdown", (nav / nav.cummax().clip(lower=1) - 1).min()),
        ("cagr", nav.iloc[-1] ** (252 / len(nav)) - 1),
    ]:
        np.testing.assert_allclose(s.loc[m.index], m[metric], atol=1e-10, rtol=0)
    pairs = pd.read_csv(RES / "paired.csv")
    for metric, frame, size in [("rank_ic", ic, 3), ("sharpe", r, 63)]:
        n = len(frame)
        starts = np.random.default_rng(42).integers(n, size=(2000, (n + size - 1) // size))
        idx = ((starts[..., None] + np.arange(size)) % n).reshape(2000, -1)[:, :n]
        for t in pairs[pairs.metric == metric].itertuples():
            draws = []
            for k in [t.left, t.right]:
                sample = frame[k].values[idx]
                means = sample.mean(axis=1)
                draws.append(
                    means if size == 3 else means * np.sqrt(252) / sample.std(axis=1, ddof=1)
                )
            np.testing.assert_allclose(
                [t.delta, t.low, t.high],
                [
                    m.at[t.left, metric] - m.at[t.right, metric],
                    *np.percentile(draws[0] - draws[1], [2.5, 97.5]),
                ],
                atol=1e-10,
                rtol=0,
            )
    print(
        "Public replay verified", len(m), "score and portfolio pairs,", len(pairs), "paired intervals"
    )
    return m, pairs


def flowchart():
    fig, ax = plt.subplots(figsize=(7.65, 2.43))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.axis("off")
    ax.set(xlim=(0, 3), ylim=(0, 2))
    blocks = [
        ("1   Dated observations", "VN30 membership, prices,\nprior closes, released filings"),
        ("2   Signal date", "Screen and normalize stocks\nBuild market variables"),
        ("3   Annual estimation", "Fit on earlier dates only\nPurge incomplete labels"),
        ("6   Evaluation", "Rank IC, net returns, SHAP\nPaired intervals and controls"),
        ("5   Next close", "Target five equal positions\nCharge costs on both sides"),
        ("4   Held-out forecasts", "Score and rank stocks\nwith and without states"),
    ]
    for i, (title, body) in enumerate(blocks):
        x = i % 3
        y = 1 - i // 3
        color = BLUE if y else TEAL
        ax.add_patch(
            FancyBboxPatch(
                (x + 0.05, y + 0.12),
                0.9,
                0.76,
                boxstyle="round,pad=0.008,rounding_size=.032",
                ec=color,
                fc="#F6FAFB",
                lw=0.95,
            )
        )
        ax.text(x + 0.5, y + 0.664, title, fontsize=9.1, ha="center", weight="bold", color=color)
        ax.text(x + 0.5, y + 0.37, body, ha="center", va="center", fontsize=8.6, linespacing=1.4)
    for a, b in [
        ((0.95, 1.5), (1.05, 1.5)),
        ((1.95, 1.5), (2.05, 1.5)),
        ((2.5, 1.12), (2.5, 0.88)),
        ((2.05, 0.5), (1.95, 0.5)),
        ((1.05, 0.5), (0.95, 0.5)),
    ]:
        ax.annotate(
            "", b, a, arrowprops=dict(arrowstyle="-|>", color=BLUE, shrinkA=1, shrinkB=1, lw=1)
        )
    save(fig, FIG / "pipeline")


def coverage():
    s = pd.read_csv(CMP / "coverage_summary.csv").set_index("metric")
    cols = {
        "historical roster": "Historical constituents",
        "verified balance sheets": "Issuer-quarters with balances",
        "fixed experiment issuers": "Issuers in financial test",
        "scores with balances": "Monthly scores with balances",
        "source index sessions": "Additional regional index sessions",
        "monthly scores with all regional fields": "Monthly scores with six regional returns",
    }
    lines = [
        r"\begin{tabular}{@{}lrr@{}}\toprule",
        r"Coverage measure & Frozen & Updated \\ \midrule",
    ]
    for k, label in cols.items():
        lines.append(f"{label} & {s.at[k, 'baseline']:,} & {s.at[k, 'updated']:,} " + r"\\")
    (TABLE / "update_coverage.tex").write_text(
        "\n".join(lines + [r"\bottomrule\end{tabular}"]) + "\n"
    )
    a = pd.read_csv(CMP / "security_coverage.csv").query("feature=='pooled_log_assets'")
    a = a[a.present.gt(0)].pivot(index="ticker", columns="version", values="present")
    f = pd.read_csv(CMP / "filing_quarters.csv")
    fig, (ax, b) = plt.subplots(1, 2, figsize=(7.55, 2.55), layout="constrained")
    y = np.arange(len(a))
    ax.barh(y + 0.16, a.baseline, height=0.28, color=BLUE, label="Frozen")
    ax.barh(y - 0.16, a.updated, height=0.28, color=TEAL, label="Updated")
    ax.set_yticks(y, a.index)
    ax.invert_yaxis()
    ax.legend(loc="lower right", fontsize=8.5)
    ax.set(xlim=(0, 50), xlabel="Month-end scores")
    ax.set_title("(a) Scores with balances", fontsize=10)
    b.plot(f.index, f.baseline, color=BLUE, lw=2.5, label="Frozen")
    b.plot(f.index, f.updated, "o", ms=3.8, color=TEAL, label="Updated")
    ticks = f.index[f.fiscal_period.str.endswith("Q4")][::2]
    b.set_xticks(ticks, f.fiscal_period[ticks].str[:4])
    b.set(ylim=(-0.25, 5.45), yticks=range(6), xlabel="Fiscal quarter (year-end ticks)")
    b.set_title("(b) Issuers with usable balances", fontsize=10)
    b.legend(loc="upper right", fontsize=8)
    for axis in [ax, b]:
        axis.tick_params(labelsize=8.5)
    save(fig, FIG / "filings")


def comparisons(m, pairs):
    lines = [
        r"\begin{tabular}{@{}lrrrrrr@{}}\toprule",
        r"Specification & Rank IC & Net return & Vol. & Sharpe & Max DD & Turn. \\ \midrule",
    ]
    for name, label in zip(NAMES, LABELS, strict=True):
        v = m.loc[name]
        lines.append(
            f"{label} & {v.rank_ic:.4f} & {v.cumulative * 100:.1f} & {v.volatility * 100:.1f} & {v.sharpe:.3f} & {v.drawdown * 100:.1f} & {v.annual_turnover:.2f} "
            + r"\\"
        )
    (TABLE / "regional.tex").write_text("\n".join(lines + [r"\bottomrule\end{tabular}"]) + "\n")
    labels = [
        "Regional − original, global",
        "Regional − original, GMM",
        "GMM − global, regional",
        "Values − flags, global",
        "Values − flags, GMM",
    ]
    keys = ["asia_global", "asia_soft", "asia_soft", "F1_global", "F1_soft"]
    comp = ["all_global", "all_soft", "asia_global", "F4_global", "F4_soft"]
    fig, axes = plt.subplots(1, 2, figsize=(7.65, 2.7), sharey=True, layout="constrained")
    for ax, metric, title in zip(
        axes, ["rank_ic", "sharpe"], ["(a) Mean rank IC", "(b) Net Sharpe ratio"], strict=True
    ):
        ax.axvline(0, color="#728188", ls="--", lw=0.9)
        ax.grid(axis="y", visible=False)
        ax.axhline(2.5, color="#BCCBD5", lw=0.8)
        for i, (l, r) in enumerate(zip(keys, comp, strict=True)):
            x = pairs[(pairs.left == l) & (pairs.right == r) & (pairs.metric == metric)].iloc[0]
            ax.errorbar(
                x.delta,
                i,
                xerr=[[x.delta - x.low], [x.high - x.delta]],
                color=BLUE if i < 3 else TEAL,
                fmt="o",
                capsize=3,
                ms=4,
            )
        ax.set_ylim(4.55, -0.55)
        ax.set_yticks(range(len(labels)), labels, fontsize=9)
        ax.locator_params(axis="x", nbins=4)
        ax.tick_params(axis="x", labelsize=8.7)
        ax.set_title(title, fontsize=10)
    save(fig, FIG / "incremental")


def build():
    os.environ["SOURCE_DATE_EPOCH"] = "1797292800"
    m, pairs = verify_public()
    flowchart()
    coverage()
    comparisons(m, pairs)


if __name__ == "__main__":
    build()
