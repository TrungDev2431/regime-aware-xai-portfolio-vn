# Did XGBoost consume the financial values?

**Yes for Global in two FPT folds. No for the FPT-only regime-aware fits.** Both columns reach the estimator. The latter fits contain zero financial splits in all 240 trees. Their total gain, exact mean absolute TreeSHAP and score response to replacing each field by the training minimum versus maximum are all zero. The 6,882 constant-control matches therefore have a direct fitted-model explanation.

|Test year|Purged training rows|FPT present|Distinct values per field|Test present|Global splits|Regime splits|
|---|---:|---:|---:|---:|---:|---:|
|2021|14,326|79|1|51|0|0|
|2022|21,504|276|6|57|0|0|
|2023|28,974|525|11|58|5|0|
|2024|36,444|774|15|55|5|0|

The added fields are log VND assets and liabilities divided by assets. No cross-sectional standardization is applied to these columns. They follow 27 stock inputs at zero-based positions 27–28 for Global and three additional GMM probabilities at 30–31 for the regime model. The annual split requires the training label to end before January 1. The fold median fills missing cells and the training scaler standardizes the completed matrix. The audit recomputes this transform, checks stored feature order and dimensions, scores the saved trees directly and verifies additive SHAP predictions including the bias term.

The 2021 imputed columns are constant. Later folds retain variance but only one issuer supplies 1.3–2.1% of training rows. All other names share the imputed value. A split can identify an issuer or vintage. The Global fits use leverage five times in 2023 and leverage three times plus assets twice in 2024. Sparsity and weak variation are plausible explanations for low use. The experiment cannot establish why every unused candidate lost a split or that other learners would ignore the fields.

## Four-issuer diagnostic

The pooled panel supplies 957, 1,689, 2,257 and 2,755 training rows and 172, 127, 116 and 113 test rows. FPT and REE use issuer posting days. HPG and PNJ use conservative issuer archive dates. The pooled experiment inherits that weaker assurance. Only 112 of 1,431 monthly scores have observed values. REE contributes seven monthly scores and PNJ thirteen. Neither contributes test values in 2023–24. Global makes 109 splits and the regime model makes 54, including 8, 5, 20 and 21 by year. Tree use demonstrates a change in fitted predictions. Missingness, issuer identity and financial information remain entangled.

Inspect [original usage](final/original_usage.csv), [expanded usage](final/expanded_usage.csv), [original column order](final/original_order.csv), [expanded column order](final/expanded_order.csv) and [version counts by ticker, fold and sample](final/coverage.csv). Gain is the sum over split nodes. SHAP is the mean absolute raw-score contribution over every test prediction. The perturbation is a model sensitivity check with potentially unrealistic joint inputs. All fits use seed 42, 60 rounds, depth 3 and 90% column sampling. Full estimator parameters are checked against folds.csv.
