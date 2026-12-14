# Matched negative controls

The [protocol](final/PROTOCOL.md) holds dates, names, horizons, expanding splits, training window, random seed and estimator settings fixed. Each model has 6,882 scores, 1,401 labeled stocks at 47 month ends and 978 daily returns. Precision is the proportion of top-five selections in the positive target class. Turnover is annualized. Each implemented month has five equal targets at 20 bp per unit traded.

|Control|Comparison|
|---|---|
|F0|Original stock model with or without GMM probabilities|
|F1|Two balance features added to the corresponding F0|
|F2|Two constant zero columns added to F0|
|F3|Joint pairs permuted among covered names within each day|
|F4|Two absent-value flags with identical coverage masks|
|F5|F0 restricted to the exact F1 keys. All keys survive, so F0 and F5 coincide.|

A singleton admits no nontrivial within-day permutation. For that case F3 draws without replacement from a shuffled bag of already observed balance pairs, refreshing when empty and holding the draw until the issuer pair changes. This is a causal resampling placebo for singletons. It cannot preserve the full-history marginal frequencies and can repeat actual values. In the first FPT fold it changes zero training values. The checks verify every same-day multiset when two or more names are covered, every singleton against its known pool and every missing cell. One prespecified shuffle gives a sensitivity comparison, not a randomization test.

## FPT alone

Constants, permuted pairs and flags all reproduce the 6,882 regime scores, ranks and 235 selected positions exactly. The apparent gain of 0.0126 IC over F0 also arises with constants. The extra dimensions affect the pool of columns sampled by the learner. There is no distinct FPT value contribution to this regime model. Global scores differ from constants in 3,480 cases and replace 15 positions. F1 minus F3 Global IC is +0.0079 [−0.0036, 0.0191]. Its Sharpe difference is +0.044 [−0.114, 0.199].

## Four issuers including conservative observations

|Model|Control|Rank IC|P@5|Sharpe|Turnover|Positions replaced vs F1|
|---|---|---:|---:|---:|---:|---:|
|Global|F0 / F5|0.0112|0.298|0.397|13.55|59|
|Global|F1|0.0257|0.319|0.543|11.64|0|
|Global|F2|0.0026|0.298|0.398|14.43|51|
|Global|F3|0.0312|0.315|0.450|13.08|39|
|Global|F4|0.0178|0.315|0.469|12.95|37|
|Regime|F0 / F5|0.0453|0.302|0.462|14.71|53|
|Regime|F1|0.0678|0.328|0.614|13.60|0|
|Regime|F2|0.0579|0.306|0.485|13.90|53|
|Regime|F3|0.0527|0.319|0.546|14.92|47|
|Regime|F4|0.0493|0.340|0.612|14.40|44|

Global gains 0.0231 IC [0.0044, 0.0409] over constants but loses 0.0055 [−0.0251, 0.0143] against permuted values. Regime F1 exceeds F3 by 0.0151 IC [−0.0111, 0.0403] and F4 by 0.0022 Sharpe [−0.2395, 0.2051]. Flag-only precision is higher. Observed values affect choices, but a reliable incremental benefit over issuer availability is unresolved.

Regime minus Global F1 gains 0.0421 IC [0.0049, 0.0815] and 0.0709 Sharpe [−0.2065, 0.3410]. This is a representation comparison with three additional columns. It cannot isolate a causal regime effect. Intervals are nominal paired circular block percentiles, 2,000 draws with blocks of three month ends or 63 sessions. The same draws pair each daily path. Repeated comparisons, sparse coverage and reuse of test years limit inference.

The [original results](final/original_controls.csv), [expanded results](final/expanded_controls.csv), [original intervals](final/original_effects.csv), [expanded intervals](final/expanded_effects.csv) and [regime comparisons](final/regime.csv) retain full precision. Changed-score and ranking counts compare each row with F1. Position counts measure replacements on the F1 side of the set difference. SHAP and split counts are in the [utilization audit](FUNDAMENTAL_FEATURE_UTILIZATION.md).
