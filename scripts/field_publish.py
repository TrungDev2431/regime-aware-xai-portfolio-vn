"""Build the final paper and slides from the accepted edition and matched controls."""

from pathlib import Path

import numpy as np
import pandas as pd

from src.vnresearch.figures import BLUE, GOLD, TEAL, canvas, save
from src.vnresearch.report import compile_pdf

R = Path("reports/final")
T = Path("slides/final")
A = Path("docs/audit/final")


def publish():
    T.mkdir(parents=True, exist_ok=True)
    fig, (left, right) = canvas()
    years = np.arange(4)
    controls = pd.read_csv(A / "expanded_controls.csv")
    for tag, dx, color, label in [
        ("original", -0.18, BLUE, "FPT"),
        ("expanded", 0.18, TEAL, "Four issuers"),
    ]:
        u = pd.read_csv(A / f"{tag}_usage.csv").query("family=='soft' and control=='F1'")
        n = u.groupby("year").splits.sum()
        bars = left.bar(years + dx, n, width=0.34, color=color, label=label)
        left.bar_label(bars, padding=3)
    left.set_xticks(years, n.index)
    left.set_title("Regime model • financial splits")
    left.legend(loc="upper left")
    left.set_ylim(0, 25)
    z = pd.read_csv(A / "expanded_effects.csv").query(
        "family=='soft' and control in ['F0','F2','F3','F4']"
    )
    right.axvline(0, color=BLUE, lw=1)
    right.errorbar(
        z.delta_sr,
        years,
        xerr=[z.delta_sr - z.low_sr, z.high_sr - z.delta_sr],
        fmt="o",
        color=GOLD,
        capsize=4,
    )
    right.set_yticks(years, ["No fields", "Constants", "Permuted", "Missing flags"])
    right.invert_yaxis()
    right.set_title("Four issuers • net Sharpe difference")
    right.set_xlabel("Observed values minus control, paired 95% interval")
    save(fig, R / "figures/usage")
    paper = (
        Path("reports/recovered/report.md")
        .read_text()
        .replace("](figures/", "](../recovered/figures/")
    )
    paper = (
        paper.replace(
            "The recovery edition links 81 scores and 264 portfolio scenarios in docs/audit/recovered.",
            "The final audit links 91 scores and 274 portfolio scenarios in docs/audit/final.",
        )
        .replace("Available equities beyond dated membership", "Historical VN30 roster union")
        .replace(
            "The owner identified the actual A–V collection as the target.",
            "The local Alpha manifest identifies a VN30 package. No broader export was found.",
        )
        .replace(
            "The three principal portfolios together select 47 distinct names.",
            "Of 2,077 monthly scores, 691 fall outside dated membership and 84 precede first observed entry.",
        )
        .replace(
            "Which financial information was available?", "First recovery stage, FPT and Hòa Phát"
        )
        .replace(
            "We indexed all 54 accounting names",
            "In the initial pass we indexed all 54 accounting names",
        )
    )
    table = (
        controls[controls.control != "F5"][
            ["family", "control", "ic", "precision5", "sharpe", "turnover"]
        ]
        .replace({"global": "Global", "soft": "Regime"})
        .to_markdown(
            index=False,
            headers=["Family", "Control", "Rank IC", "P@5", "Sharpe", "Turnover"],
            floatfmt=".4f",
        )
    )
    extension = (
        r"""# 13G. Why did constant columns reproduce every score?

The FPT regime-aware fits never split on log assets or leverage. Both reach the final matrix. Only 79 training observations have values in the first fold, all identical. In later years up to 15 distinct values survive training-median imputation. TreeSHAP gives both fields zero contribution in every year. Forcing each to its training minimum or maximum leaves every score unchanged. Global XGBoost uses ten financial splits across 2023 and 2024.

Adding two constants changes column sampling relative to Core. Only comparisons of equal width can isolate the effect of replacing those two columns. In the regime model, constants, permutations and missing flags each replicate all 6,882 FPT-only scores.

![The four-issuer model uses balances in every fold. The change in net Sharpe remains uncertain against every control.](figures/usage.pdf){width=98%}

We recovered dated REE statements and conservative PNJ archive dates. The four-issuer panel contains 83 fiscal keys and 103 balance versions. Three additional KDC keys passed later checks. KDC had 23 training rows and no test rows, so we kept its series separate. Only 112 of 1,431 monthly scores have observations. REE and PNJ jointly contribute 20. Neither appears with observed balances in the last two test years. Values can identify the issuer and period. The pooled estimates inherit the weaker timing evidence.

\newpage

# 13H. Matched four-issuer controls

F0 excludes accounting fields. F1 adds balances. F2 uses constants. F3 permutes available pairs within date or draws from previously observed pairs when only one name is covered. F4 uses missing flags. F5 repeats F0 exactly because imputation preserves the entire sample. The table reports 47 labeled month ends, net Sharpe at 20 bp and annualized turnover.

"""
        + table
        + r"""

Against flags alone, the regime-aware portfolio replaces 44 of 235 selected positions. Sharpe changes by +0.002 [−0.240, 0.205]. Against permuted values, Rank IC changes by +0.015 [−0.011, 0.040]. The Global gain over constants does not survive the permutation comparison. These exploratory controls do not establish incremental value from the reported numbers.

Adding regimes to pooled Global changes IC by +0.042 [0.005, 0.082] and Sharpe by +0.071 [−0.206, 0.341]. These nominal intervals use the same test sample as earlier analyses. Multiple comparisons and changed input dimension limit inference.

## Remaining inputs

Four FPT notices support indicative point valuations using unadjusted prices, voting shares and trailing published earnings and sales. Three also support parent book equity. We cannot establish continuous effective share intervals. The partial stock-flow sample misses five December 2024 sessions. Neither source enters training. The historical VN30 package cannot answer the broader-market question.

\newpage

"""
    )
    (R / "report.md").write_text(paper.replace("# 14. Answers", extension + "# 14. Answers"))
    deck = (
        Path("slides/recovered/presentation.md")
        .read_text()
        .replace(
            "## Two issuers provide usable balance sheets",
            "## First recovery stage • FPT and Hòa Phát",
        )
        .replace("## Relaxing membership changes the sample", "## Historical VN30 roster union")
        .replace(
            "All 49 names came from the historical roster union.",
            "All 49 names were historical members. Of 2,077 monthly scores, 84 precede first observed entry.",
        )
    )
    extra = r"""## Did the model use financial values?

The FPT-only model had zero financial splits. Adding HPG, REE and PNJ produced 54. KDC had no test rows. Only 112 of 1,431 monthly scores had balances.

\centering

![](../../reports/final/figures/usage.pdf){height=60%}

## Missingness nearly matches the portfolio result

Four issuers, identical test rows, monthly top five, 20 basis points

|Regime model|Rank IC|Precision at five|Net Sharpe|
|---|---:|---:|---:|
|Observed values|0.0678|0.328|0.614|
|Permuted values|0.0527|0.319|0.546|
|Missing flags|0.0493|0.340|0.612|

The Sharpe difference versus flags is +0.002 [−0.240, 0.205]. The regime versus Global contrast is +0.071 [−0.206, 0.341]. These are exploratory comparisons.

Four FPT share snapshots support indicative valuations only. Historical share intervals remain unresolved.

"""
    (T / "presentation.md").write_text(
        deck.replace("## What the evidence supports", extra + "## What the evidence supports")
    )
    compile_pdf(R, "report")
    compile_pdf(T, "presentation", True)


if __name__ == "__main__":
    publish()
