---
title: "Do market regimes improve stock selection in Vietnam?"
subtitle: "A walk-forward study of historical VN30 constituents"
author: "Quantitative research project · DATA v1.0"
date: "2018–2024 sample"
---

# Abstract

We compare identical gradient-boosted stock models with and without market regime probabilities. Across 47 evaluable month ends, the mean change in cross-sectional rank correlation was +0.0341 [-0.0111, +0.0783] (paired 95% block interval). Adding probabilities to a model that already saw the market inputs changed the correlation by +0.0022 [-0.0374, +0.0415]. After 20 basis points per traded notional, the first comparison changed annualized Sharpe by +0.0649 [-0.4102, +0.5067]. A simple 60-session momentum strategy earned a higher sample Sharpe of 0.777. We find insufficient evidence for a distinct regime advantage. A short history, vendor adjustments and uncertain execution constrain generalization.

# 1. Motivation and prior evidence

Market volatility and correlations can change together. Ang and Bekaert [1] examine how changing investment opportunities affect asset allocation. A cross-sectional ranking problem asks a narrower question. Does representing the same market information as state probabilities help identify which stocks will outperform their peers?

Jegadeesh and Titman [2] motivate a past-return benchmark. Our long-only 60-session sort differs from their portfolio design. We use gradient-boosted trees [3] to permit interactions between stock characteristics and market state, with the additive explanation framework of Lundberg and Lee [4] and its tree implementation [5].

The primary comparison fixes the learner and portfolio construction. A second comparison gives both learners the underlying state variables. Together these tests separate additional information from its representation. All conclusions describe this historical experiment. There is no live investment recommendation.

# 2. Research questions and protocol

H1 and H2 concern market-state differences and conditional return relationships. H3 asks whether ranking improves in at least some states. H4 concerns changing attribution. H5 concerns Sharpe or drawdown improvement and H6 concerns cost drag. The protocol in commit 5501dda predates the original fitted outcomes. The primary comparison is M2 versus M0. Additional contrasts, influence checks and centered explanations are exploratory.

\newpage

# 3. Data and quality control

We reconstructed 1,748 trading sessions and 50 historical members using dated constituent lists and changes. All 1,748 sampled weights agree with the reconstructed roster. They cover one name per date. The 49 original Alpha stocks omit ROS, which CafeF covers. We retain 50,076 eligible stock-days. Each needs membership, positive price, volume and value for 60 consecutive sessions and no absolute daily adjusted move above 10% over 252 sessions. The last rule is a conservative screen and may exclude genuine volatility. No full-sample survival test is used.

![VNINDEX and trailing market measures. Prices are in index points. Daily volatility is unannualized.](figures/market.pdf){width=98%}

The Alpha VNINDEX ended with 115 stale exchange sessions. CafeF index data replace the series. A contemporaneous FHSC bulletin fills an absent index close and matched value. Ten early VN30 gaps use Alpha. The CafeF adjusted field resolves a conflicting February 2021 VN30 level. Repository source links are in DATA_LINEAGE.md and config/membership.csv.

Trung’s stock data contain raw and vendor-adjusted closes. Additional dated CafeF queries recovered year-end records. We mask 153 inconsistent intraday ranges, retaining separately quoted closes. 10 missing member quotes remain absent. They can restrict trailing eligibility. Neither forecasts nor orders use knowledge of future missing outcomes.

\newpage

# 4. Information timing and features

The Alpha transition audit reconciles 103 flags with 102 empirical adjustments and one initial GVR bar. No official factor register was available. The working returns use a separate vendor proxy. MWG on 30 August 2021 requires a forward correction for one additional share per two held and VND 500 cash. Its reference price is the prior close less cash, divided by 1.5. We never add separate dividend cash. Future constant scale factors cancel in ratios subject to rounding and revisions.

![The initial eligibility gap reflects the history requirement. Distributions use eligible observations. Correlations are descriptive.](figures/coverage.pdf){width=98%}

Predictors include returns from one to 120 sessions, skipped-month momentum, drawdowns, volatility, downside risk, normalized range and ATR, beta, correlation, residual risk, turnover value, volume, Amihud illiquidity, RSI, MACD, Bollinger position and moving-average ratios. Each date uses its own eligible stocks, 1st and 99th percentile clipping and sample z-scores. Undefined or thin cross-sections remain missing before training-median imputation. Static sector information supports diagnostics only.

The primary market inputs are VNINDEX return, trend, two volatility windows, drawdown, positive fraction, fraction above MA50, average 20-day pair correlation, dispersion and volume z-score. External series enter only exploratory variants. Prior-date joins prohibit same-day US closes. FX and overnight release vintages remain uncertain. Observed market foreign flow is lagged. Regulatory-lag accounts, generated flows, estimated yields and imputed publication calendars are excluded.

\newpage

# 5. Market states

Annual expanding fits begin with 2018 history after an 80-session warm-up. Each fit learns its imputer, scaler and latent states before the assignment year. This also cross-fits the supervised training inputs. The main model uses a diagonal Gaussian mixture with three components, four initializations and covariance regularization of 0.01. States 0, 1 and 2 are ordered by training-period probability-weighted trend. These relative labels can change meaning across folds.

![Out-of-fit assignments from 2019. The color order follows increasing training trend. A probability is an inferred state weight.](figures/states.pdf){width=98%}

|   State |   Days |    Ret |   Vol |      DD |     Up |   Corr |   Disp |   Value |
|--------:|-------:|-------:|------:|--------:|-------:|-------:|-------:|--------:|
|       0 |    530 | -0.177 | 1.627 | -21.776 | 44.937 |  0.476 |  1.825 | 113.246 |
|       1 |    219 | -0.057 | 0.669 | -20.448 | 40.852 |  0.252 |  1.276 | 122.034 |
|       2 |    751 |  0.203 | 0.789 | -16.060 | 47.913 |  0.261 |  1.389 | 112.792 |

Ret, Vol, DD, Up and Disp are percentage units for contemporaneous mean return, trailing daily volatility, drawdown, positive breadth and dispersion. Value is mean cross-sectional median trading value in billion VND. Corr is average pair correlation.

The low-trend state combines greater volatility and stronger correlation. Breadth is lowest in the middle state. These are conditional descriptions of inputs used to construct the states. They do not independently establish a predictive relationship.

\newpage

# 6. Regime validation and supervised learning

![Observed assignments from 2019 through 2024. Transition rows are the current state and columns are the next session.](figures/transitions.pdf){width=98%}

K-means provides a hard baseline. The Gaussian HMM uses forward filtering with parameters fitted on prior history. No smoothed or Viterbi paths enter the regressions. We retain two, three and four states for diagnostics. Mean GMM silhouette was 0.286 for two states and 0.168 for three. The mean three-state adjusted Rand index across adjacent training refits was 0.607. Three states were fixed in advance. An early three-state HMM fit reported a small likelihood decrease. Model diagnostics include occupancy, durations, transition frequencies, Davies–Bouldin, AIC and BIC where defined.

M0 uses stock features. M1 adds raw market inputs. M2 adds three GMM probabilities to M0. M3 adds them to M1. Each uses 60 trees, depth three, learning rate 0.05, row sampling 0.85, column sampling 0.9 and seed 42. No search on test outcomes was performed. Separate-state fits require 60 training dates or use the global fallback. OLS, logistic top-30% classification, random forests and LightGBM provide additional controls.

Daily training samples begin in 2019. Before each 2021–2024 test year, the preceding fourth quarter serves as a validation diagnostic. We purge any label reaching the next window, then refit on the available history through year-end with the same purge. Cross-sections remain together. The final year is a chronological fold. It cannot serve as a new independent holdout after this analysis.

\newpage

# 7. Prediction results

Signals use information through 17:00 Vietnam time. The label measures the adjusted return from the next close through 20 further sessions. We retain censored predictions and omit missing outcomes from evaluation. The final month lacks an exit. The primary evaluation contains 1401 labeled rows. Each monthly correlation receives equal weight.

| Model    |    IC |   P@5 |   Decile | RMSE   | R²     |
|:---------|------:|------:|---------:|:-------|:-------|
| M0       | 0.011 | 0.298 |    0.005 | 0.096  | -0.033 |
| M1       | 0.056 | 0.268 |   -0.005 | 0.099  | -0.105 |
| M2       | 0.045 | 0.302 |    0.009 | 0.098  | -0.085 |
| M3       | 0.058 | 0.277 |    0.001 | 0.1    | -0.109 |
| Momentum | 0.043 | 0.379 |    0.010 | —      | —      |

P@5 counts future top-30% names among the five selected. Decile is the average top-decile return. Regression errors use fractional returns and pooled test-mean R². A momentum score has no comparable regression scale. Negative R² cautions against interpreting these scores as calibrated returns.

![Mean monthly Rank IC and top-five precision. Marginal intervals differ from the paired contrast intervals.](figures/ranking.pdf){width=98%}

M2 minus M0 was +0.0341 [-0.0111, +0.0783]. M1 minus M0 was +0.0450 [-0.0261, +0.1125]. M2 minus M1 was -0.0108 [-0.0698, +0.0439]. M3 minus M1 was +0.0022 [-0.0374, +0.0415]. The model receiving raw information scores at least as well as the soft representation in this sample. The evidence cannot separate the small incremental M3 difference from noise.

\newpage

# 8. Uncertainty and influence

![Monthly Spearman correlations across stocks. Positive bars favor the probability model. The final censored month is excluded.](figures/ic.pdf){width=98%}

|   Year |   M0 IC |   M2 IC |   Mom IC |   Omit IC Δ |   Omit SR Δ |
|-------:|--------:|--------:|---------:|------------:|------------:|
|   2021 |   0.066 |   0.080 |    0.052 |       0.041 |       0.206 |
|   2022 |  -0.084 |  -0.002 |   -0.069 |       0.018 |      -0.176 |
|   2023 |   0.033 |   0.065 |    0.097 |       0.035 |       0.164 |
|   2024 |   0.032 |   0.037 |    0.095 |       0.043 |       0.051 |

The first three columns after year use only that year's signals. The last two omit that year from the full comparison. SR is annualized net Sharpe. Dropping 2022 changes the M2 minus M0 Sharpe difference to -0.176. The ranking contrast remains positive when each year is left out in turn.

We resample aligned dates using 2,000 circular block draws, seed 42. Equal-length three-month blocks preserve nearby dependence and possible overlap of 20-session targets. Six-month sensitivity is reported separately. For Sharpe we recompute both ratios on common daily blocks of 63 sessions and check 21 and 126 sessions. The intervals are percentile estimates conditional on the fitted forecasts. They omit retraining uncertainty. Approximately 16 non-overlapping monthly blocks and 16 quarterly trading blocks provide limited information. Repeated holdings, market cycles and multiple exploratory comparisons further restrict inference.

\newpage

# 9. What the model uses

![Absolute contributions and within-date deviations in return percentage points. Centering removes the common shift in each feature attribution.](figures/shap.pdf){width=98%}

TreeSHAP uses each actual fold's fitted XGBoost trees and their training path statistics. Explanation contributions plus the base prediction recover the score within one millionth in return units. No test reference panel enters the model. We include all monthly predictions for interpretation, even when no label is available.

For the low-trend state, the mean absolute sum for the probability group is 1.87%. Removing the within-date common component reduces it to 0.18%. State variables are identical for all stocks on a given day. They can move the return level together, while interactions may still change relative scores. Amihud illiquidity's mean within-date contribution is 0.45%, larger than any one centered probability contribution.

|   State |   IC M0 |   IC M2 |   IC Mom |   SR M0 |   SR M2 |   SR Mom |
|--------:|--------:|--------:|---------:|--------:|--------:|---------:|
|       0 |   0.024 |   0.114 |   -0.012 |   1.001 |   0.998 |    1.058 |
|       1 |  -0.059 |  -0.076 |    0.181 |  -0.222 |  -0.534 |    1.337 |
|       2 |   0.020 |   0.027 |    0.047 |  -0.317 |  -0.086 |    0.296 |

The first triplet is monthly rank correlation grouped by signal state. SR uses daily returns by the previous session's state. These subsets answer different questions. In particular, contemporaneous low-trend losses need not imply negative next-session returns. The middle state has only 6 evaluable monthly signals.

\newpage

# 10. Stability and local explanations

![First annual M2 top pick and the largest predictor distribution shifts. Bar colors denote signed contribution. The drift scale is unitless.](figures/drift.pdf){width=98%}

We select the first monthly M2 leader of each year before considering its outcome. For STB on 2021-01-29, contributions move the baseline of 0.74% to 9.62%. These values explain a forecast. They cannot identify the effect of an intervention.

The M2 importance rank correlation between the first and last years is 0.745. Distribution checks compare each training sample with that year's monthly observations using training-decile bins, a half-count correction for PSI and the two-sample KS distance. The different sampling frequencies and repeated stock observations also affect drift. We do not use IID significance tests.

Amihud's feature Rank IC moves from +0.034 in the low-trend state to -0.032 in the high-trend state. Its importance remains appreciable in both. A change in the sign of association need not change an absolute attribution. The evidence for changing relationships is descriptive. A new sample would be required to validate an adaptive factor rule.

\newpage

# 11. Portfolio construction and performance

At month end the strategy ranks the historical eligible universe and allocates equal capital to the first five names. It trades at the following close and holds until the next execution. This calendar period can differ from the label horizon. Valuation uses adjusted price relatives, with raw closes recorded for execution. Untradable positions retain their last available mark. Missed new orders remain in cash until the next rebalance. Costs apply to total absolute buys plus sells against drifted holdings. A fixed point allocates post-cost wealth. No borrowing or terminal liquidation is assumed.

| Portfolio   |   CAGR |   Vol |   Sharpe |    MDD |   Turnover |
|:------------|-------:|------:|---------:|-------:|-----------:|
| M0          |  0.073 | 0.267 |    0.397 | -0.545 |     13.554 |
| M1          |  0.059 | 0.263 |    0.349 | -0.511 |     14.412 |
| M2          |  0.091 | 0.265 |    0.462 | -0.437 |     14.711 |
| M3          |  0.034 | 0.262 |    0.261 | -0.504 |     16.183 |
| momentum    |  0.179 | 0.253 |    0.777 | -0.417 |     11.333 |
| universe    |  0.087 | 0.205 |    0.508 | -0.402 |      1.115 |
| vnindex     |  0.053 | 0.190 |    0.368 | -0.403 |      0.000 |
| vn30        |  0.071 | 0.204 |    0.439 | -0.425 |      0.000 |

![Wealth and drawdown from 1 February 2021 to 31 December 2024. Portfolios pay 20 bp per unit traded.](figures/nav.pdf){width=98%}

Returns, volatility and drawdowns are fractions. Annual turnover is traded notional divided by pre-trade NAV, annualized using 252 sessions. Risk-free and cash rates are zero. Sharpe uses daily sample standard deviation. Price indices pay no implementation costs and lack equivalent dividend treatment. The eligible-universe portfolio is a closer investable control.

\newpage

# 12. Momentum and costs

![Annual compounded returns and annualized growth by trading cost. The first calendar year begins in February.](figures/cost.pdf){width=98%}

|   bp |    M0 |   Momentum |    M2 |
|-----:|------:|-----------:|------:|
|    0 | 0.499 |      0.866 | 0.573 |
|    5 | 0.474 |      0.843 | 0.546 |
|   10 | 0.448 |      0.821 | 0.518 |
|   20 | 0.397 |      0.777 | 0.462 |
|   30 | 0.347 |      0.732 | 0.407 |
|   50 | 0.245 |      0.642 | 0.295 |

The table gives annualized Sharpe by cost in basis points. The M2 minus M0 Sharpe contrast at 20 bp is +0.0649 [-0.4102, +0.5067]. Adding probabilities to M1 changes Sharpe by -0.0880 [-0.5095, +0.3984]. Momentum minus M2 is +0.3143 [-0.3513, +0.9641]. These contrasts leave substantial uncertainty.

Momentum and M2 have close average ranking correlations, yet top-five precision is 37.9% versus 30.2%. Mean top-five 20-session outcomes are 1.44% versus 0.70%. Momentum also trades less, 11.3 versus 14.7 times NAV annually. The zero-cost Sharpe gap of 0.292 shows that fees explain only part of the difference. Momentum captured more of the 2023 and 2024 gains but lost more in 2022. These are retrospective diagnostics of realized selections.

An exploratory stress test rejects orders on single-price bars or missing ranges. It blocks a ROS purchase on 1 February 2021. Momentum Sharpe becomes 0.808. Neither M0 nor M2 changes. This cannot establish actual order-book availability.

\newpage

# 13. Ablations and robustness

![Each row changes one design choice. The right panel uses the same test years. All variants are exploratory.](figures/robustness.pdf){width=98%}

The top-ten comparison changes the M2 minus M0 Sharpe difference to -0.077. Five-day targets change it to -0.148. The two-year rolling comparison yields +0.191. Weekly rebalancing reduces M2 Sharpe to 0.146. The original positive result therefore depends on the design.

Inverse volatility uses 20 complete observations. Minimum variance uses up to 60 past observations, diagonal shrinkage, a ridge term and a 40% cap, with equal weighting on solver failure. Timing variants use 40%, 70% and 100% equity in increasing trend order for both prediction systems. M2 with this rule earned a Sharpe of 0.086. Comparing the same timing rule prevents attributing cash exposure to stock selection.

Secondary learners also temper the case for complexity. Mean Rank IC is 0.073 for OLS, 0.015 for the random forest and 0.006 for LightGBM. Logistic regression achieves ROC AUC 0.526 and average precision 0.323. Its recall at a fixed 0.5 threshold is just 0.47%. The separate-state regression yields IC 0.023.

The foreign-flow experiment uses only lagged observed market aggregates. Extended macro features rely on assumed availability and remain exploratory. The file set contains neither verified statement publication vintages nor a market-wide security history. No fundamental, valuation or broad-universe trial can establish a result here.

\newpage

# 14. Answers to the research questions

**RQ1 and H1.** Distinct fitted states occur, with limited refit stability. Two states separate more cleanly on average. Three are retained by design.

**RQ2 and H1.** Return, risk, drawdown, breadth and correlation vary descriptively. Median traded values are closer across states. State construction itself induces differences.

**RQ3 and H2.** Feature IC changes, including sign changes for illiquidity. Sparse state samples preclude a firm stability claim.

**RQ4 and H3.** M2 improves sample ranking over M0, particularly in the low-trend subset. The middle subset weakens. Neither the full contrast nor the additional gain over raw controls establishes a reliable improvement.

**RQ5 and H4.** Attribution magnitudes and ordering vary. Shared probability effects dominate absolute forecasts more than relative rankings. This is descriptive support only.

**RQ6 and H5.** M2 has better realized Sharpe and shallower drawdown than M0. The Sharpe interval spans zero. Momentum and the eligible-universe benchmark have higher Sharpe. Superiority is unproven.

**RQ7 and H6.** Gross-to-net degradation occurs under the stated fee rule. M2 retains a positive growth gap over M0 at the tested costs. No risk-adjusted abnormal return is established.

**RQ8.** Importance rankings show partial persistence. Distribution shifts and unstable conditional feature IC make an invariant relationship implausible.

# 15. Limits and conclusion

Coverage spans seven years and four supervised test folds. Daily closes cannot identify locked limits, auction fills, settlement, taxes, order size or market impact. Missingness and vendor revisions can affect returns. Static sector labels and inferred listing status are incomplete. No index replication claim is justified.

Market state is useful for describing risk. The evidence does not establish a separate stock-selection benefit from encoding it as GMM probabilities. Stronger evidence would require genuinely unseen dates and independently verified action, availability and liquidity records.

\newpage

# Appendix A. Trading diagnostics

![Rolling annualized Sharpe and monthly sums of daily traded fractions. Each line follows its own drifted holdings.](figures/turnover.pdf){width=98%}

![Left, fee sensitivity of wealth. Right, descriptive sector weights based on a static mapping.](figures/exposure.pdf){width=98%}

\newpage

# Appendix B. Reproduction and references

Use the locked Python environment and authorized inputs described in README.md. The experiment manifest links the SHA-256 digest of qc/DATA_v1.0.json. Run the full configuration with a fresh output directory, then verify results and regenerate the report. The tables directory includes the complete comparison, date-level IC, uncertainty, omitted-year results, diagnostic tests and feature attributions. The design, fitted models and ledgers remain local.

The separate computational audit reconstructed 80 paths from 37,521 trade ledger lines, including zero order changes. It verified target indexing, paired rank correlations, costs, turnover, returns, cash, wealth and aggregate metrics. The maximum absolute discrepancy for NAV was 2.50e-12. This checks arithmetic conditional on the recorded inputs. It cannot verify vendor truth or market feasibility.

## References

[1] Ang, A. and G. Bekaert (2003). [How Do Regimes Affect Asset Allocation?](https://www.nber.org/papers/w10080) NBER Working Paper 10080.

[2] Jegadeesh, N. and S. Titman (1993). [Returns to Buying Winners and Selling Losers](https://doi.org/10.1111/j.1540-6261.1993.tb04702.x). Journal of Finance 48, 65–91.

[3] Chen, T. and C. Guestrin (2016). [XGBoost, a scalable tree boosting system](https://arxiv.org/abs/1603.02754).

[4] Lundberg, S. and S. Lee (2017). [A Unified Approach to Interpreting Model Predictions](https://arxiv.org/abs/1705.07874).

[5] Lundberg, S., G. Erion and S. Lee (2018). [Consistent Individualized Feature Attribution for Tree Ensembles](https://arxiv.org/abs/1802.03888).

## Data sources

The local Alpha export supplies the session calendar and supporting series. The historical CafeF pages supply primary stock observations and index repairs. Dated exchange notices and contemporaneous reports are linked per interval in config/membership.csv. See docs/DATA_LINEAGE.md for the MWG event and index repair references. Redistribution rights are outside the scope of this study.
