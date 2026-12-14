---
title: "Market regimes and stock selection in Vietnam"
subtitle: "Historical VN30 constituents · 2018–2024"
header-includes: |
  \definecolor{ink}{HTML}{203C56}
  \definecolor{teal}{HTML}{007D77}
  \setbeamercolor{structure}{fg=teal}
  \setbeamercolor{frametitle}{fg=white,bg=ink}
  \setbeamercolor{normal text}{fg=ink}
  \setbeamertemplate{footline}{}
---

## The question

Can market-state probabilities improve historical VN30 stock selection?

- Same stocks, targets, learning budget and execution rules
- Four annual walk-forward tests with purged labels
- Fixed XGBoost, 20-session outcomes, 60-session momentum control
- Primary metrics are Rank IC, net Sharpe and drawdown

## Data and timing

50 historical names, 1,748 sessions and 10 missing member quotes. End-of-day signals trade at the next close.


\centering

![](../../reports/full/figures/coverage.pdf){height=62%}

## Fit the market state before each test year

Annual cross-fitting starts in 2019. States are ordered by training trend. HMM inference uses forward filtering.


\centering

![](../../reports/full/figures/states.pdf){height=62%}

## Separate information from representation

M0 uses stocks. M1 adds raw market inputs. M2 adds probabilities to M0. M3 combines both.


\centering

![](../../reports/full/figures/ranking.pdf){height=62%}

## Ranking evidence is inconclusive

Paired 95% intervals. M2 minus M0 mean IC +0.0341 [-0.0111, +0.0783]. M3 minus M1 +0.0022 [-0.0374, +0.0415].


\centering

![](../../reports/full/figures/ic.pdf){height=62%}

## A shared forecast shift need not change ranks

Within-date centering makes Amihud illiquidity more prominent than any individual state probability.


\centering

![](../../reports/full/figures/shap.pdf){height=62%}

## Explanations vary over time

The first M2 pick is STB. The first-to-last annual importance rank correlation is 0.75.


\centering

![](../../reports/full/figures/drift.pdf){height=62%}

## Five stocks, equal weights, monthly trades

Net Sharpe is 0.397 for M0 and 0.462 for M2 at 20 bp. Paired difference +0.0649 [-0.4102, +0.5067].


\centering

![](../../reports/full/figures/nav.pdf){height=62%}

## Momentum leads the sample

Net Sharpe 0.777. Top-five precision 37.9% versus 30.2% for M2. Turnover is lower.


\centering

![](../../reports/full/figures/cost.pdf){height=62%}

## The comparison depends on the sample

Omitting 2022 changes the M2 minus M0 Sharpe gap to -0.176.


\centering

![](../../reports/full/figures/robustness.pdf){height=62%}

## The control set changes the result

Each dot compares adding probabilities to the same inputs. Intervals use paired blocks. Only the first row is primary.

\centering

![](../../reports/scope/figures/paired.pdf){height=61%}

## Less interaction with stock features

With 23 shared controls, original GMM probabilities contribute little to differences between stocks. The tree budget stays fixed.

\centering

![](../../reports/scope/figures/interaction.pdf){height=61%}

## Accounting delays change the portfolio conclusion

Only the 120-day assumption favors the regime portfolio on Sharpe. All four comparisons remain exposed to revision bias.

\centering

![](../../reports/scope/figures/delays.pdf){height=61%}

## The 2023 HMM warning matters for interpretation

**Training check.** Ten more updates stabilized parameters. All 249 most probable states stayed the same. Only one session occupied the high-trend state.

**Initialization check.** A second seed still raised a warning. Two states changed. Replacing only 2023 probabilities also affected 2024 training.

**All-input net Sharpe at 20 bp**

- Global control 0.471
- Original expanded HMM 0.516
- Alternative initialization 0.463

Retain the original estimate and treat the ordering as uncertain.

## Historical VN30 roster union

All 49 names were historical members. Of 2,077 monthly scores, 84 precede first observed entry. Momentum leads at both liquidity floors. The ordering of the two stock models reverses.

\centering

![](../../reports/recovered/figures/universe.pdf){height=61%}

## First recovery stage • FPT and Hòa Phát

FPT has dated disclosures. Hòa Phát uses conservative dates. Replacing the two FPT fields with constants reproduces every regime-aware score.

\centering

![](../../reports/recovered/figures/fiscal.pdf){height=61%}

## Did the model use financial values?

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

## What the evidence supports

The sample shows a modest ranking gain over stock-only XGBoost. The added value beyond raw market information remains uncertain.

- Only 47 labeled month ends and four test years
- Corporate-action proxies and uncertain fills
- Sparse accounting coverage and a selected universe
- Historical evidence only. No claim of persistent outperformance.
