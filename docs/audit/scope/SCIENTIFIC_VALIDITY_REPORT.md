# Scientific validity · integrated edition

## Evidence hierarchy

1. **Verified primary calculation.** The [original protocol](../PROTOCOL.md) fixes M2 versus M0. Mean Rank IC increases by 0.0341 with paired interval [−0.0111, 0.0783]. Net Sharpe increases by 0.0649 [−0.4102, 0.5067]. Both intervals contain zero.
2. **Verified additional calculations.** Giving each model raw domestic controls reduces the IC difference to 0.0022. Momentum's realized 0.777 Sharpe exceeds the original 0.462 and 0.397. Coverage, execution and price adjustments remain conditional. See the [original validity report](../SCIENTIFIC_VALIDITY_REPORT.md).
3. **Exploratory calculations.** DATA v1.1 controls, the HMM stress, attribution and all lag models follow inspection of earlier outcomes. The [supplemental rules](../SENSITIVITY_PROTOCOL.md) preceded the ten new fits. The [23 earlier](../EXTENDED_CONTRASTS.csv) and [19 current](contrasts.csv) comparisons overlap. They use paired circular blocks with 2,000 draws and fixed predictions, without multiplicity correction.
4. **Blocked research.** Strict accounting and valuation timing, complete security-level flow, verified domestic macro releases and the dynamic wider universe require the [missing evidence](RECOVERY_REPORT.md). No new snapshot qualified.

## Attribution and influence

See [paper sections 13A–D](../../../reports/scope/report.md) for matched results and methods. The 27 stock features and 23 common controls produce IC 0.0743. Original mixture probabilities lower it to 0.0445, expanded mixture to 0.0279 and expanded HMM to 0.0612. Only the expanded mixture's two negative paired intervals exclude zero among these three comparisons. Shared predictors can affect selection through interactions. Under a fixed split budget the centered contribution and stock interactions of original mixture probabilities become small. SHAP allocations can shift between dependent predictors. Treat this as a diagnostic association.

[Feature importances](importance.csv), [annual interactions](tree_diagnostics.csv) and [stock-only rank persistence](stability.csv) use held-out monthly scores. Centering removes common daily shifts. The earlier M2 value of 0.745 uses uncentered absolute contributions across all inputs. The new 0.634 uses centered stock features only. [Occupancy and overlap](overlap.csv) use daily filtered states. Small state counts and poor transfer of the raw-input approximation preclude a general claim of redundancy. The 47 labeled dates span four annual fits. Even 1,401 labels cannot supply 1,401 independent market observations.

The [2023 check](hmm.csv) finds an acceptable nearby fixed point for the regularized updates. The saved fit still moves by 0.000716 on another update. The continuation reduces that to 1.69e−8 and increases the training log likelihood less the covariance penalty (half the prior times summed inverse variances). Unpenalized likelihood declines slightly. Seed 7 still warns and reverses the small all-input Sharpe lead. The stress changes only 2023 probabilities, which also enter 2024 training. Omitting 2023 returns without refitting addresses a different question. Retain the original with reduced confidence.

## Accounting sensitivity

[Coverage](coverage.csv) counts all 1,431 monthly scores including censored outcomes. Missing ratios are imputed within folds. Of 1,781 records, 96 fail the balance, period or positive-asset screen. Profit divided by assets is a quarterly proxy. Fiscal statement templates, restatements and unresolved publication dates constrain comparability. No assumed lag removes vintage bias. Across 60, 90, 120 and 180 days, global IC improves relative to stock-only global by 0.0348, 0.0337, 0.0500 and 0.0328. The corresponding changes for the regime model are 0.0059, −0.0126, 0.0163 and 0.0061. No paired Sharpe interval for either accounting addition excludes zero. Selecting 120 days on its favorable regime comparison would reuse the test sample.
