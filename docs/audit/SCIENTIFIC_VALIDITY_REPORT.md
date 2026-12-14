# Scientific validity

## Final evidence supplement · 15 December 2026

The [inventory](ACTUAL_ALPHA_INVENTORY.md) limits inference to a historical roster union. Retrospective entrants account for 84 monthly scores before first observed entry. Four issuers provide balances to the pooled test and the sample includes conservative dates. Three additional KDC quarters overlap training only. Full-panel median imputation fixes sample composition while allowing financial features to identify firms. Missingness and within-date permutation are therefore essential comparisons.

The [fitted-tree audit](FUNDAMENTAL_FEATURE_UTILIZATION.md) explains exact score invariance for the original regime model. In the pooled test, distinct predictions and 54 splits coexist with a negligible Sharpe difference versus missing flags. The positive regime ranking contrast is exploratory and unadjusted for multiplicity. [Paired intervals](FUNDAMENTAL_NEGATIVE_CONTROLS.md) provide no convincing net advantage. Neither full daily valuation nor the externally described broader universe is identified. See the [submission decision](FINAL_DATA_COMPLETION_REPORT.md).

## What is identified

The population is the eligible historical VN30 cross-section. The comparison measures the effect of changing a fitted learner's inputs under fixed simulation rules. It cannot identify the causal effect of a market state or the performance of a deployable mandate. The pre-outcome [protocol](PROTOCOL.md) fixes M2 versus M0. The additional diagnostics and all secondary comparisons are exploratory.

### Audit of the four information sets

All four have the same 27 stock variables. M1 adds ten contemporaneous market variables, M2 adds three training-ordered GMM probabilities, and M3 adds both sets. The regimes are a nonlinear transformation learned from earlier market observations. They can affect splits, forecast levels and interactions. They supply no independent new release beyond the underlying market history. Changing column count also changes the feature pool sampled by the learner.

In the regenerated data, comparison.py matches ticker, date, monthly and weekly flags, state, execution, horizon end, return and class, every fold boundary, training and validation counts, and XGBoost parameters. Same depth, rounds, seed, fit windows and zero search budget. The primary five stocks are equal weighted each month. Orders use next close, drift, available cash and proportional fees. Comparisons use aligned net returns. The momentum factor needs no fitted trees.

|Model|Mean monthly Rank IC|Top-five precision|20 bp Sharpe|CAGR|Max drawdown|
|---|---:|---:|---:|---:|---:|
|M0 stock only|0.0112|29.8%|0.397|7.28%|−54.45%|
|M1 raw controls|0.0561|26.8%|0.349|5.87%|−51.10%|
|M2 probabilities|0.0453|30.2%|0.462|9.12%|−43.66%|
|M3 both|0.0583|27.7%|0.261|3.44%|−50.37%|
|60-session momentum|0.0428|37.9%|0.777|17.88%|−41.65%|

[Comparison](../../reports/full/tables/comparison.csv) and [paired estimates](../../reports/full/tables/paired.csv) preserve full precision. December 2024 has predictions without a complete forward label. The 47 labeled monthly dates, January 2021 through November 2024, contain 1,401 names across dates per model. The 978 aligned sessions run from 1 February 2021 through 31 December 2024. A label starts at the next close and ends 20 sessions later. A realized holding interval ends at the next rebalance. Those intervals can differ.

### Uncertainty and economic relevance

Paired circular blocks keep same-date observations together. Twenty-session targets can overlap between monthly signals. Repeated positions, common training histories and cycles create further dependence. With 2,000 draws at seed 42, three monthly dates per block for IC and 63 daily observations for Sharpe, the approximate numbers of nonoverlapping blocks are both about 16. These are descriptive guides to information content. Ratios are recomputed within draws. Percentile intervals are conditional on the fitted scores. They omit retraining, source revisions, model search and cross-comparison multiplicity.

|Contrast|Mean IC difference and 95% interval|Net Sharpe difference and 95% interval|
|---|---:|---:|
|M2 minus M0|+0.0341 [−0.0111, +0.0783]|+0.0649 [−0.4102, +0.5067]|
|M1 minus M0|+0.0450 [−0.0261, +0.1125]|−0.0484 [−0.7985, +0.6137]|
|M2 minus M1|−0.0108 [−0.0698, +0.0439]|+0.1133 [−0.3934, +0.6277]|
|M3 minus M1|+0.0022 [−0.0374, +0.0415]|−0.0880 [−0.5095, +0.3984]|
|Momentum minus M2|−0.0025 [−0.0972, +0.0882]|+0.3143 [−0.3513, +0.9641]|

M2 improved observed IC and net growth relative to M0. The raw control already achieved higher IC. The additional M3 contrast is small and adverse on Sharpe. None establishes an incremental benefit of regime encoding. Six-month IC blocks and 21- and 126-session Sharpe blocks preserve the primary uncertainty. Reported Sharpe uses sample volatility, zero risk-free return and square-root-of-252 annualization. Strong serial dependence would also affect this convention.

### Falsification checks

* **Time and selection.** Daily history starts in 2018. Training-only state transforms are cross-fitted annually from 2019. Purged supervised validation precedes each 2021–24 test. HMM filtering uses only the observed prefix. Future changes leave tested earlier features, assignments, scores and decisions unchanged. Unavailable true release times remain a separate source risk. The 2024 fold has already been inspected.
* **Influence.** The annual IC differences were +0.0144, +0.0819, +0.0324 and +0.0055. In 2022 both ICs were negative. M2 lost 28.88% versus 41.85% for M0. [Omitting 2022](../../reports/full/tables/influence.csv) reverses the full Sharpe difference to −0.176. Annual omission keeps historical fits and holdings fixed. This is an influence calculation without refitting.
* **Regimes.** Low, middle and high trend had 17, 6 and 24 labeled signals. M2 versus M0 IC was 0.114 versus 0.024, −0.076 versus −0.059, and 0.027 versus 0.020. This concentration and state construction preclude a reliable conditional claim. Portfolio state subsets condition on the prior session. See [by-state performance](../../reports/full/tables/performance_state.csv) and [yearly performance](../../reports/full/tables/performance_year.csv). Cumulative or drawdown statistics on a state subset describe a concatenation of selected days.
* **Explanations.** Fold-specific native TreeSHAP uses fitted training path statistics. Contribution plus base checks and out-of-sample score reconstruction pass. Centering feature contributions across each date reduces low-trend probability-group magnitude from 1.87 to 0.18 percentage points. Amihud remains prominent. Changes in SHAP order and feature IC are descriptive. The 2021–24 importance rank correlation is 0.745. PSI and KS reflect sampling frequency and dependence as well as distribution shift.
* **Momentum.** Its mean selected 20-session outcome was 1.44% versus 0.70% for M2. Its 11.33 versus 14.71 annual traded NAV multiples reduced fee drag. Gross Sharpe was already 0.866 versus 0.573. In 2023 and 2024 momentum gained 39.44% and 28.97% versus 10.42% and 14.86% for M2. It lost more than M2 in 2022. High top-five concentration explains why similar broad ranking scores can coexist with materially different realizations. [Fill sensitivity](../../reports/full/tables/fill_stress.csv) preserves the ordering. No superior population strategy follows.
* **Trading and design.** Independent reconstruction in verify.py converts trades to units, reprices inventory and subtracts buys, sells and fees from cash. The price-index benchmarks share inception. Charges apply to absolute buys plus sells including entry. The realized M2 advantage over M0 persists across tested costs through 50 bp. It reverses at top ten and the five-session target. The eligible-universe portfolio has higher net Sharpe at 0.508. No regression-based abnormal return is claimed.

[Report section 14](../../reports/full/report.md) gives the eight answers and six hypothesis assessments. H1, H2 and H4 have descriptive support. H3 and H5 remain inconclusive. H6 holds mechanically and empirically under the specified costs. The remaining threats and evidence needed for stronger claims are recorded in the [risk register](REMAINING_LIMITATIONS.md).
