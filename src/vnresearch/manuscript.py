"""Editable academic documents. Every experimental quantity comes from a run table."""

import json
from pathlib import Path
import pandas as pd
from .audit import QC


def publish(folder, t, table, pairs, out):
    def read(name):
        return pd.read_csv(t / (name + ".csv"))

    def fmt(x):
        return f"{x:.3f}"

    def ci(l, r, metric):
        z = pairs[
            (pairs.left == l)
            & (pairs.right == r)
            & (pairs.metric == metric)
            & pairs.block.isin([3, 63])
        ].iloc[0]
        return f"{z.delta:+.4f} [{z.low:+.4f}, {z.high:+.4f}]"

    def mk(df):
        formats = [".0f" if c in ("Year", "Days", "State", "bp") else ".3f" for c in df]
        return df.to_markdown(index=False, floatfmt=formats, tablefmt="pipe")

    def figure(name, caption):
        return f"![{caption}](figures/{name}.pdf){{width=98%}}"

    q = json.loads((QC / "FINAL_QC_REPORT.json").read_text())
    vr = json.loads((out / "verification.json").read_text())
    p = read("performance")
    net = p[p.bps.eq(20)].set_index("strategy")
    gross = p[p.bps.eq(0)].set_index("strategy")
    state = read("states")
    state["value"] /= 1e9
    state[["daily", "vol", "dd", "breadth", "disp"]] *= 100
    state.columns = ["State", "Days", "Ret", "Vol", "DD", "Up", "Corr", "Disp", "Value"]
    scores = table[["ic", "precision5", "decile", "rmse", "r2"]].reset_index().round(3).fillna("—")
    scores.columns = ["Model", "IC", "P@5", "Decile", "RMSE", "R²"]
    perf = pd.concat(
        [
            net.loc[["global", "raw", "soft", "raw_soft", "momentum", "universe"]],
            gross.loc[["vnindex", "vn30"]],
        ]
    )
    perf = (
        perf[["cagr", "vol", "sharpe", "drawdown", "annual_turnover"]]
        .rename(index={"global": "M0", "raw": "M1", "soft": "M2", "raw_soft": "M3"})
        .reset_index()
    )
    perf.columns = ["Portfolio", "CAGR", "Vol", "Sharpe", "MDD", "Turnover"]
    iy = read("ic_year").pivot(index="year", columns="model", values="ic")
    ir = read("ic_state").pivot(index="state", columns="model", values="ic")
    by = (
        read("performance_state")
        .query("bps==20")
        .pivot(index="state", columns="strategy", values="sharpe")
    )
    by = (
        ir[["global", "soft", "momentum"]]
        .join(by[["global", "soft", "momentum"]], rsuffix="_sr")
        .reset_index()
    )
    by.columns = ["State", "IC M0", "IC M2", "IC Mom", "SR M0", "SR M2", "SR Mom"]
    influence = read("influence").query('left=="soft" and right=="global"').set_index("omitted_year")
    ay = (
        iy[["global", "soft", "momentum"]].join(influence[["delta_ic", "delta_sharpe"]]).reset_index()
    )
    ay.columns = ["Year", "M0 IC", "M2 IC", "Mom IC", "Omit IC Δ", "Omit SR Δ"]
    local = read("local").query('model=="soft"').sort_values("date").iloc[0]
    feat = read("importance_state").query('model=="soft" and feature=="amihud"').set_index("state")
    imp = read("attribution_all").query('model=="soft"').set_index("feature")
    reg = read("regime_contribution").set_index("state")
    drift = read("rank_stability").set_index("year")
    sel = read("selection").set_index("model")
    other = read("predictive").set_index("model")
    stress = read("fill_stress").set_index("strategy")
    dates = table.loc["M2", "dates"]
    M = table.loc["M2"]
    G = table.loc["M0"]
    B = table.loc["Momentum"]
    d = read("regime_diagnostics").groupby("family").mean(numeric_only=True)
    cs = (
        p[p.strategy.isin(["global", "soft", "momentum"])]
        .pivot(index="bps", columns="strategy", values="sharpe")
        .reset_index()
    )
    cs.columns = ["bp", "M0", "Momentum", "M2"]
    icdiff = ci("soft", "global", "ic")
    srdiff = ci("soft", "global", "sharpe")
    ctrl = ci("raw_soft", "raw", "ic")
    text = f"""---
title: "Do market regimes improve stock selection in Vietnam?"
subtitle: "A walk-forward study of historical VN30 constituents"
author: "Quantitative research project · DATA v1.0"
date: "2018–2024 sample"
---

# Abstract

We compare identical gradient-boosted stock models with and without market regime probabilities. Across {dates:.0f} evaluable month ends, the mean change in cross-sectional rank correlation was {icdiff} (paired 95% block interval). Adding probabilities to a model that already saw the market inputs changed the correlation by {ctrl}. After 20 basis points per traded notional, the first comparison changed annualized Sharpe by {srdiff}. A simple 60-session momentum strategy earned a higher sample Sharpe of {B.sharpe:.3f}. We find insufficient evidence for a distinct regime advantage. A short history, vendor adjustments and uncertain execution constrain generalization.

# 1. Motivation and prior evidence

Market volatility and correlations can change together. Ang and Bekaert [1] examine how changing investment opportunities affect asset allocation. A cross-sectional ranking problem asks a narrower question. Does representing the same market information as state probabilities help identify which stocks will outperform their peers?

Jegadeesh and Titman [2] motivate a past-return benchmark. Our long-only 60-session sort differs from their portfolio design. We use gradient-boosted trees [3] to permit interactions between stock characteristics and market state, with the additive explanation framework of Lundberg and Lee [4] and its tree implementation [5].

The primary comparison fixes the learner and portfolio construction. A second comparison gives both learners the underlying state variables. Together these tests separate additional information from its representation. All conclusions describe this historical experiment. There is no live investment recommendation.

# 2. Research questions and protocol

H1 and H2 concern market-state differences and conditional return relationships. H3 asks whether ranking improves in at least some states. H4 concerns changing attribution. H5 concerns Sharpe or drawdown improvement and H6 concerns cost drag. The protocol in commit 5501dda predates the original fitted outcomes. The primary comparison is M2 versus M0. Additional contrasts, influence checks and centered explanations are exploratory.

\\newpage

# 3. Data and quality control

We reconstructed {q["dates"]:,} trading sessions and {q["members"]} historical members using dated constituent lists and changes. All {q["sparse_weights"]:,} sampled weights agree with the reconstructed roster. They cover one name per date. The 49 original Alpha stocks omit ROS, which CafeF covers. We retain {q["eligible_rows"]:,} eligible stock-days. Each needs membership, positive price, volume and value for 60 consecutive sessions and no absolute daily adjusted move above 10% over 252 sessions. The last rule is a conservative screen and may exclude genuine volatility. No full-sample survival test is used.

{figure("market", "VNINDEX and trailing market measures. Prices are in index points. Daily volatility is unannualized.")}

The Alpha VNINDEX ended with 115 stale exchange sessions. CafeF index data replace the series. A contemporaneous FHSC bulletin fills an absent index close and matched value. Ten early VN30 gaps use Alpha. The CafeF adjusted field resolves a conflicting February 2021 VN30 level. Repository source links are in DATA_LINEAGE.md and config/membership.csv.

Trung’s stock data contain raw and vendor-adjusted closes. Additional dated CafeF queries recovered year-end records. We mask {q["invalid_ranges"]} inconsistent intraday ranges, retaining separately quoted closes. {q["missing_member_quotes"]} missing member quotes remain absent. They can restrict trailing eligibility. Neither forecasts nor orders use knowledge of future missing outcomes.

\\newpage

# 4. Information timing and features

The Alpha transition audit reconciles 103 flags with 102 empirical adjustments and one initial GVR bar. No official factor register was available. The working returns use a separate vendor proxy. MWG on 30 August 2021 requires a forward correction for one additional share per two held and VND 500 cash. Its reference price is the prior close less cash, divided by 1.5. We never add separate dividend cash. Future constant scale factors cancel in ratios subject to rounding and revisions.

{figure("coverage", "The initial eligibility gap reflects the history requirement. Distributions use eligible observations. Correlations are descriptive.")}

Predictors include returns from one to 120 sessions, skipped-month momentum, drawdowns, volatility, downside risk, normalized range and ATR, beta, correlation, residual risk, turnover value, volume, Amihud illiquidity, RSI, MACD, Bollinger position and moving-average ratios. Each date uses its own eligible stocks, 1st and 99th percentile clipping and sample z-scores. Undefined or thin cross-sections remain missing before training-median imputation. Static sector information supports diagnostics only.

The primary market inputs are VNINDEX return, trend, two volatility windows, drawdown, positive fraction, fraction above MA50, average 20-day pair correlation, dispersion and volume z-score. External series enter only exploratory variants. Prior-date joins prohibit same-day US closes. FX and overnight release vintages remain uncertain. Observed market foreign flow is lagged. Regulatory-lag accounts, generated flows, estimated yields and imputed publication calendars are excluded.

\\newpage

# 5. Market states

Annual expanding fits begin with 2018 history after an 80-session warm-up. Each fit learns its imputer, scaler and latent states before the assignment year. This also cross-fits the supervised training inputs. The main model uses a diagonal Gaussian mixture with three components, four initializations and covariance regularization of 0.01. States 0, 1 and 2 are ordered by training-period probability-weighted trend. These relative labels can change meaning across folds.

{figure("states", "Out-of-fit assignments from 2019. The color order follows increasing training trend. A probability is an inferred state weight.")}

{mk(state)}

Ret, Vol, DD, Up and Disp are percentage units for contemporaneous mean return, trailing daily volatility, drawdown, positive breadth and dispersion. Value is mean cross-sectional median trading value in billion VND. Corr is average pair correlation.

The low-trend state combines greater volatility and stronger correlation. Breadth is lowest in the middle state. These are conditional descriptions of inputs used to construct the states. They do not independently establish a predictive relationship.

\\newpage

# 6. Regime validation and supervised learning

{figure("transitions", "Observed assignments from 2019 through 2024. Transition rows are the current state and columns are the next session.")}

K-means provides a hard baseline. The Gaussian HMM uses forward filtering with parameters fitted on prior history. No smoothed or Viterbi paths enter the regressions. We retain two, three and four states for diagnostics. Mean GMM silhouette was {d.loc["gmm2", "silhouette"]:.3f} for two states and {d.loc["gmm3", "silhouette"]:.3f} for three. The mean three-state adjusted Rand index across adjacent training refits was {d.loc["gmm3", "stability_ari"]:.3f}. Three states were fixed in advance. An early three-state HMM fit reported a small likelihood decrease. Model diagnostics include occupancy, durations, transition frequencies, Davies–Bouldin, AIC and BIC where defined.

M0 uses stock features. M1 adds raw market inputs. M2 adds three GMM probabilities to M0. M3 adds them to M1. Each uses 60 trees, depth three, learning rate 0.05, row sampling 0.85, column sampling 0.9 and seed 42. No search on test outcomes was performed. Separate-state fits require 60 training dates or use the global fallback. OLS, logistic top-30% classification, random forests and LightGBM provide additional controls.

Daily training samples begin in 2019. Before each 2021–2024 test year, the preceding fourth quarter serves as a validation diagnostic. We purge any label reaching the next window, then refit on the available history through year-end with the same purge. Cross-sections remain together. The final year is a chronological fold. It cannot serve as a new independent holdout after this analysis.

\\newpage

# 7. Prediction results

Signals use information through 17:00 Vietnam time. The label measures the adjusted return from the next close through 20 further sessions. We retain censored predictions and omit missing outcomes from evaluation. The final month lacks an exit. The primary evaluation contains {M.n:.0f} labeled rows. Each monthly correlation receives equal weight.

{mk(scores)}

P@5 counts future top-30% names among the five selected. Decile is the average top-decile return. Regression errors use fractional returns and pooled test-mean R². A momentum score has no comparable regression scale. Negative R² cautions against interpreting these scores as calibrated returns.

{figure("ranking", "Mean monthly Rank IC and top-five precision. Marginal intervals differ from the paired contrast intervals.")}

M2 minus M0 was {icdiff}. M1 minus M0 was {ci("raw", "global", "ic")}. M2 minus M1 was {ci("soft", "raw", "ic")}. M3 minus M1 was {ctrl}. The model receiving raw information scores at least as well as the soft representation in this sample. The evidence cannot separate the small incremental M3 difference from noise.

\\newpage

# 8. Uncertainty and influence

{figure("ic", "Monthly Spearman correlations across stocks. Positive bars favor the probability model. The final censored month is excluded.")}

{mk(ay)}

The first three columns after year use only that year's signals. The last two omit that year from the full comparison. SR is annualized net Sharpe. Dropping 2022 changes the M2 minus M0 Sharpe difference to {influence.loc[2022, "delta_sharpe"]:+.3f}. The ranking contrast remains positive when each year is left out in turn.

We resample aligned dates using 2,000 circular block draws, seed 42. Equal-length three-month blocks preserve nearby dependence and possible overlap of 20-session targets. Six-month sensitivity is reported separately. For Sharpe we recompute both ratios on common daily blocks of 63 sessions and check 21 and 126 sessions. The intervals are percentile estimates conditional on the fitted forecasts. They omit retraining uncertainty. Approximately {dates / 3:.0f} non-overlapping monthly blocks and {M.days / 63:.0f} quarterly trading blocks provide limited information. Repeated holdings, market cycles and multiple exploratory comparisons further restrict inference.

\\newpage

# 9. What the model uses

{figure("shap", "Absolute contributions and within-date deviations in return percentage points. Centering removes the common shift in each feature attribution.")}

TreeSHAP uses each actual fold's fitted XGBoost trees and their training path statistics. Explanation contributions plus the base prediction recover the score within one millionth in return units. No test reference panel enters the model. We include all monthly predictions for interpretation, even when no label is available.

For the low-trend state, the mean absolute sum for the probability group is {reg.loc[0, "absolute"]:.2%}. Removing the within-date common component reduces it to {reg.loc[0, "within_date"]:.2%}. State variables are identical for all stocks on a given day. They can move the return level together, while interactions may still change relative scores. Amihud illiquidity's mean within-date contribution is {imp.loc["amihud", "centered"]:.2%}, larger than any one centered probability contribution.

{mk(by)}

The first triplet is monthly rank correlation grouped by signal state. SR uses daily returns by the previous session's state. These subsets answer different questions. In particular, contemporaneous low-trend losses need not imply negative next-session returns. The middle state has only {int(read("ic_state").query("model=='soft' and state==1").n.iloc[0])} evaluable monthly signals.

\\newpage

# 10. Stability and local explanations

{figure("drift", "First annual M2 top pick and the largest predictor distribution shifts. Bar colors denote signed contribution. The drift scale is unitless.")}

We select the first monthly M2 leader of each year before considering its outcome. For {local.ticker} on {local.date}, contributions move the baseline of {local.base:.2%} to {local.score:.2%}. These values explain a forecast. They cannot identify the effect of an intervention.

The M2 importance rank correlation between the first and last years is {drift.loc[2021, "2024"]:.3f}. Distribution checks compare each training sample with that year's monthly observations using training-decile bins, a half-count correction for PSI and the two-sample KS distance. The different sampling frequencies and repeated stock observations also affect drift. We do not use IID significance tests.

Amihud's feature Rank IC moves from {feat.loc[0, "ic"]:+.3f} in the low-trend state to {feat.loc[2, "ic"]:+.3f} in the high-trend state. Its importance remains appreciable in both. A change in the sign of association need not change an absolute attribution. The evidence for changing relationships is descriptive. A new sample would be required to validate an adaptive factor rule.

\\newpage

# 11. Portfolio construction and performance

At month end the strategy ranks the historical eligible universe and allocates equal capital to the first five names. It trades at the following close and holds until the next execution. This calendar period can differ from the label horizon. Valuation uses adjusted price relatives, with raw closes recorded for execution. Untradable positions retain their last available mark. Missed new orders remain in cash until the next rebalance. Costs apply to total absolute buys plus sells against drifted holdings. A fixed point allocates post-cost wealth. No borrowing or terminal liquidation is assumed.

{mk(perf)}

{figure("nav", "Wealth and drawdown from 1 February 2021 to 31 December 2024. Portfolios pay 20 bp per unit traded.")}

Returns, volatility and drawdowns are fractions. Annual turnover is traded notional divided by pre-trade NAV, annualized using 252 sessions. Risk-free and cash rates are zero. Sharpe uses daily sample standard deviation. Price indices pay no implementation costs and lack equivalent dividend treatment. The eligible-universe portfolio is a closer investable control.

\\newpage

# 12. Momentum and costs

{figure("cost", "Annual compounded returns and annualized growth by trading cost. The first calendar year begins in February.")}

{mk(cs)}

The table gives annualized Sharpe by cost in basis points. The M2 minus M0 Sharpe contrast at 20 bp is {srdiff}. Adding probabilities to M1 changes Sharpe by {ci("raw_soft", "raw", "sharpe")}. Momentum minus M2 is {ci("momentum", "soft", "sharpe")}. These contrasts leave substantial uncertainty.

Momentum and M2 have close average ranking correlations, yet top-five precision is {B.precision5:.1%} versus {M.precision5:.1%}. Mean top-five 20-session outcomes are {sel.loc["momentum", "mean_target"]:.2%} versus {sel.loc["soft", "mean_target"]:.2%}. Momentum also trades less, {B.annual_turnover:.1f} versus {M.annual_turnover:.1f} times NAV annually. The zero-cost Sharpe gap of {gross.loc["momentum", "sharpe"] - gross.loc["soft", "sharpe"]:.3f} shows that fees explain only part of the difference. Momentum captured more of the 2023 and 2024 gains but lost more in 2022. These are retrospective diagnostics of realized selections.

An exploratory stress test rejects orders on single-price bars or missing ranges. It blocks a ROS purchase on 1 February 2021. Momentum Sharpe becomes {stress.loc["momentum", "sharpe"]:.3f}. Neither M0 nor M2 changes. This cannot establish actual order-book availability.

\\newpage

# 13. Ablations and robustness

{figure("robustness", "Each row changes one design choice. The right panel uses the same test years. All variants are exploratory.")}

The top-ten comparison changes the M2 minus M0 Sharpe difference to {net.loc["soft_10", "sharpe"] - net.loc["global_10", "sharpe"]:+.3f}. Five-day targets change it to {net.loc["soft_h5", "sharpe"] - net.loc["global_h5", "sharpe"]:+.3f}. The two-year rolling comparison yields {net.loc["soft_rolling", "sharpe"] - net.loc["global_rolling", "sharpe"]:+.3f}. Weekly rebalancing reduces M2 Sharpe to {net.loc["soft_weekly", "sharpe"]:.3f}. The original positive result therefore depends on the design.

Inverse volatility uses 20 complete observations. Minimum variance uses up to 60 past observations, diagonal shrinkage, a ridge term and a 40% cap, with equal weighting on solver failure. Timing variants use 40%, 70% and 100% equity in increasing trend order for both prediction systems. M2 with this rule earned a Sharpe of {net.loc["soft_exposure", "sharpe"]:.3f}. Comparing the same timing rule prevents attributing cash exposure to stock selection.

Secondary learners also temper the case for complexity. Mean Rank IC is {other.loc["ols", "ic"]:.3f} for OLS, {other.loc["forest", "ic"]:.3f} for the random forest and {other.loc["lightgbm", "ic"]:.3f} for LightGBM. Logistic regression achieves ROC AUC {other.loc["logit", "roc_auc"]:.3f} and average precision {other.loc["logit", "pr_auc"]:.3f}. Its recall at a fixed 0.5 threshold is just {other.loc["logit", "recall"]:.2%}. The separate-state regression yields IC {other.loc["separate", "ic"]:.3f}.

The foreign-flow experiment uses only lagged observed market aggregates. Extended macro features rely on assumed availability and remain exploratory. The file set contains neither verified statement publication vintages nor a market-wide security history. No fundamental, valuation or broad-universe trial can establish a result here.

\\newpage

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

\\newpage

# Appendix A. Trading diagnostics

{figure("turnover", "Rolling annualized Sharpe and monthly sums of daily traded fractions. Each line follows its own drifted holdings.")}

{figure("exposure", "Left, fee sensitivity of wealth. Right, descriptive sector weights based on a static mapping.")}

\\newpage

# Appendix B. Reproduction and references

Use the locked Python environment and authorized inputs described in README.md. The experiment manifest links the SHA-256 digest of qc/DATA_v1.0.json. Run the full configuration with a fresh output directory, then verify results and regenerate the report. The tables directory includes the complete comparison, date-level IC, uncertainty, omitted-year results, diagnostic tests and feature attributions. The design, fitted models and ledgers remain local.

The separate computational audit reconstructed {vr["paths"]} paths from {vr["trade_rows"]:,} trade ledger lines, including zero order changes. It verified target indexing, paired rank correlations, costs, turnover, returns, cash, wealth and aggregate metrics. The maximum absolute discrepancy for NAV was {vr["max_absolute_error"]["nav"]:.2e}. This checks arithmetic conditional on the recorded inputs. It cannot verify vendor truth or market feasibility.

## References

[1] Ang, A. and G. Bekaert (2003). [How Do Regimes Affect Asset Allocation?](https://www.nber.org/papers/w10080) NBER Working Paper 10080.

[2] Jegadeesh, N. and S. Titman (1993). [Returns to Buying Winners and Selling Losers](https://doi.org/10.1111/j.1540-6261.1993.tb04702.x). Journal of Finance 48, 65–91.

[3] Chen, T. and C. Guestrin (2016). [XGBoost, a scalable tree boosting system](https://arxiv.org/abs/1603.02754).

[4] Lundberg, S. and S. Lee (2017). [A Unified Approach to Interpreting Model Predictions](https://arxiv.org/abs/1705.07874).

[5] Lundberg, S., G. Erion and S. Lee (2018). [Consistent Individualized Feature Attribution for Tree Ensembles](https://arxiv.org/abs/1802.03888).

## Data sources

The local Alpha export supplies the session calendar and supporting series. The historical CafeF pages supply primary stock observations and index repairs. Dated exchange notices and contemporaneous reports are linked per interval in config/membership.csv. See docs/DATA_LINEAGE.md for the MWG event and index repair references. Redistribution rights are outside the scope of this study.
"""
    (folder / "report.md").write_text(text)
    slides = Path("slides/full")
    slides.mkdir(parents=True, exist_ok=True)
    pages = [
        (
            "The question",
            "Can market-state probabilities improve historical VN30 stock selection?",
            None,
        ),
        (
            "Data and timing",
            f"{q['members']} historical names, {q['dates']:,} sessions and {q['missing_member_quotes']} missing member quotes. End-of-day signals trade at the next close.",
            "coverage",
        ),
        (
            "Fit the market state before each test year",
            "Annual cross-fitting starts in 2019. States are ordered by training trend. HMM inference uses forward filtering.",
            "states",
        ),
        (
            "Separate information from representation",
            "M0 uses stocks. M1 adds raw market inputs. M2 adds probabilities to M0. M3 combines both.",
            "ranking",
        ),
        (
            "Ranking evidence is inconclusive",
            f"Paired 95% intervals. M2 minus M0 mean IC {icdiff}. M3 minus M1 {ctrl}.",
            "ic",
        ),
        (
            "A shared forecast shift need not change ranks",
            "Within-date centering makes Amihud illiquidity more prominent than any individual state probability.",
            "shap",
        ),
        (
            "Explanations vary over time",
            f"The first M2 pick is {local.ticker}. The first-to-last annual importance rank correlation is {drift.loc[2021, '2024']:.2f}.",
            "drift",
        ),
        (
            "Five stocks, equal weights, monthly trades",
            f"Net Sharpe is {G.sharpe:.3f} for M0 and {M.sharpe:.3f} for M2 at 20 bp. Paired difference {srdiff}.",
            "nav",
        ),
        (
            "Momentum leads the sample",
            f"Net Sharpe {B.sharpe:.3f}. Top-five precision {B.precision5:.1%} versus {M.precision5:.1%} for M2. Turnover is lower.",
            "cost",
        ),
        (
            "The comparison depends on the sample",
            f"Omitting 2022 changes the M2 minus M0 Sharpe gap to {influence.loc[2022, 'delta_sharpe']:+.3f}.",
            "robustness",
        ),
        (
            "What the evidence supports",
            "The sample shows a modest ranking gain over stock-only XGBoost. The added value beyond raw market information remains uncertain.",
            None,
        ),
    ]
    md = '---\ntitle: "Market regimes and stock selection in Vietnam"\nsubtitle: "Historical VN30 constituents · 2018–2024"\nheader-includes: |\n  \\definecolor{ink}{HTML}{203C56}\n  \\definecolor{teal}{HTML}{007D77}\n  \\setbeamercolor{structure}{fg=teal}\n  \\setbeamercolor{frametitle}{fg=white,bg=ink}\n  \\setbeamercolor{normal text}{fg=ink}\n  \\setbeamertemplate{footline}{}\n---\n'
    for title, summary, chart in pages:
        md += "\n## " + title + "\n\n" + summary + "\n\n"
        if chart:
            md += "\n\\centering\n\n![](../../reports/full/figures/" + chart + ".pdf){height=62%}\n"
        elif title == "The question":
            md += "- Same stocks, targets, learning budget and execution rules\n- Four annual walk-forward tests with purged labels\n- Fixed XGBoost, 20-session outcomes, 60-session momentum control\n- Primary metrics are Rank IC, net Sharpe and drawdown\n"
        else:
            md += f"- Only {dates:.0f} labeled month ends and four test years\n- Corporate-action proxies and uncertain fills\n- No reliable accounting vintages or broad-universe validation\n- Historical evidence only. No claim of persistent outperformance.\n"
    (slides / "presentation.md").write_text(md)
