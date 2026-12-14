# 13A. Does the comparison survive richer controls?

These exploratory tests use the original annual purges and portfolio rules. DATA v1.1 retains the 27 stock inputs. The domestic specification adds ten market controls. We then add lagged market-wide value flows, six external variables or both. The final row also includes changes in DJI, VXX and gold, standardized futures volume and an aggregate foreign volume imbalance. These 23 shared controls rely on timing and coverage assumptions. They supply no security-level foreign trades.

@controls

![Change from the matched global model. The first three rows use the original three-state Gaussian mixture. The last two use all 23 market controls to estimate states.](figures/paired.pdf){width=98%}

The expanded mixture yields IC 0.0279 and Sharpe 0.101. Both losses versus the all-input control have nominal intervals below zero. The expanded hidden Markov model (HMM) yields IC 0.0612 and Sharpe 0.516. Its two intervals include zero. These 2,000 paired circular draws use three-month and 63-session blocks without refitting or correcting for multiple comparisons. The evidence offers no basis to replace the primary specification.

\newpage

# 13B. Where could ranking information enter?

Market probabilities are shared across stocks. A common additive forecast shift disappears from ranks. An interaction with a stock characteristic can change which firm ranks higher. The original mixture also compresses ten controls into three probabilities with only two free coordinates. For a given annual fit, supplying both representations may offer a tree a convenient split without adding an independent observation.

![Annual test-set TreeSHAP diagnostics for the original mixture. Domestic adds ten controls and All adds 23 to the stock model.](figures/interaction.pdf){width=98%}

We sum probability contributions, subtract each date’s mean and average absolute deviations. For interactions we sum the stock by probability entries, double for symmetry and take the mean absolute value. Averaging years equally, the centered magnitude falls from 0.182 to 0.006 percentage points between stocks and all controls. The interaction falls from 0.372 to 0.016 points. About 420 splits across 60 shallow trees now accommodate 53 inputs instead of 30. Competing splits and correlated features could redistribute attribution. These measurements cannot identify a causal mechanism.

Unlike the overall absolute importance in Section 10, this comparison uses only stock features after centering. The 2021 to 2024 Spearman correlation of centered stock importance ranks is 0.704 for global and 0.634 with the mixture. With all controls the figures are 0.824 and 0.693. Annual all-input mixture IC ranges from −0.062 to 0.126. Explanations include the final scored month. Accuracy excludes its censored outcome.

\newpage

# 13C. State overlap and the 2023 HMM warning

We trained a 60-tree random forest with at least five days per leaf to map each day’s raw controls to the fitted probabilities. Each annual test uses only earlier out-of-fit years for training. Variance-weighted test R-squared for the original mixture was 0.616, 0.507, 0.487 and −0.688. For the expanded mixture it was negative every year. Negative values indicate worse squared error than the test mean. This probe tests transfer across refits. It cannot establish that expanded states contain independent information.

Occupancy shifts sharply. The original mixture assigned the middle state to zero sessions in 2021 and 121 in 2024. The expanded HMM assigned only one of 249 sessions in 2023 to the highest training-trend state. The 1,401 labeled stock observations share just 47 month ends. With 978 portfolio days, each block design spans roughly 16 blocks. Those counts illustrate dependence and supply no exact effective sample size.

## Numerical check on 1,169 training sessions

The 2023 monitor recorded a likelihood decline of 0.00335. At the saved fit, another update changes a parameter by at most 0.000716. Ten additional updates reduce the next maximum change to 0.000000017. The observed log likelihood falls from −26303.8619 to −26303.8657 while the covariance-penalized objective improves. Variances stay positive, with minimum near 0.000019. Transition rows and filtered probabilities sum to one. No modal test label changes and the mean absolute probability shift is 0.000029. This supports a nearby regularized fixed point. The unpenalized optimum remains uncertified.

## How sensitive is the portfolio?

Seed 7, fixed before this stress test, also produces a warning. Two modal labels change. Replacing the 2023 probabilities alone, including in the next training window, moves all-input IC from 0.0612 to 0.0671 and Sharpe from 0.516 to 0.463. The latter crosses the global control of 0.471. With stock inputs, Sharpe moves from 0.482 to 0.512. We retain the original fit.

Omitting 2023 observations without refitting changes the original all-input HMM minus global IC gap from −0.0131 to −0.0004 and the Sharpe gap from +0.046 to +0.153. The fold influences both estimates. The warning alone cannot explain the variation.

\newpage

# 13D. Assumed accounting delays

All 1,781 consolidated records use constructed availability. We screen for positive assets, matching periods and a balance residual within 0.1% of assets. The 1,685 passing records support profit over assets, liabilities over assets, log assets and annual asset growth where prior data exist. We use the latest quarter strictly after its assumed delay and expire it after 120 days of availability. Missing features receive training medians. Each column uses the same monthly sample as its stock control.

@lags

![Hypothetical calendar delays and matched models. Stocks denotes the corresponding model without accounting fields.](figures/delays.pdf){width=98%}

Against stock-only global, adding accounts raises IC by 0.033 to 0.050 across delays. All four nominal IC intervals exclude zero. For the regime model the changes range from −0.013 to +0.016. Only the 120-day assumption favors the mixture over matched global on Sharpe. All four paired Sharpe intervals include zero. Delays cannot remove revisions. No delay is a verified release rule. The 87,698 daily valuation records also lack verified vintages and effective share histories. We exclude multiples. The absent market-wide archive and incomplete action register limit these results to the historical roster.

The integrated edition links 53 scores and 103 distinct portfolio paths in the audit matrices under docs/audit/scope. The original hypotheses below retain their original tests.

\newpage
