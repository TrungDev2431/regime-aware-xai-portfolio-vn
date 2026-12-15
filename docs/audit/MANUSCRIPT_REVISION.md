# Targeted manuscript revision · 15 December 2026

The requested baseline was bebaf5f. Work continued from its audited successor 71aace3, retaining the additional checks and references. The historical freeze, original experiments and recovery tag research-pre-cleanup-101cba6 remain intact. No deferred inputs were acquired. The [verification map](MANUSCRIPT_VERIFICATION.md) links the results to the two specifications.

## Scientific changes

* Figures 1–2 place annual coverage, daily eligibility, returns, risk, feature correlations and missing balances before model evaluation. Table 4 and Figure 8 restore the exploratory DATA v1.1 comparisons with matched block intervals. Table 5 summarizes H1–H6. The article and slides use the same figures.
* The all-input results below were independently recomputed from 47 monthly ICs and 978 portfolio sessions at 20 bp per side. The primary M2 minus M0 mean IC gain of 0.0341 falls to 0.0022 conditional on domestic indicators. All three probability variants reduce IC on the fullest baseline. The HMM Sharpe difference of 0.046 has a nominal 95% interval of [−0.367, 0.476]. The expanded HMM also has a 2023 likelihood warning. Repeated comparisons prevent a firm ordering.

|All usable inputs|Mean rank IC|Net Sharpe|
|---|---:|---:|
|Global|0.0743|0.471|
|Original GMM|0.0445|0.355|
|Expanded GMM|0.0279|0.101|
|Expanded HMM|0.0612|0.516|

* Sections 4–5 and Appendix A define the training cutoff, regression and tree objectives, filtered HMM recursion, mean rank IC, weights, minimum variance, exposure and paired estimators. Centered SHAP measures within-date variation in contributions. It cannot identify causation or directly measure a rank change.
* Raw prices supply trading evidence and the basis for adjustment. The adjusted series, including the MWG correction, supplies features, targets, execution and marks. The ledger stores values equivalent to fractional adjusted units. Positive marks revalue holdings even without trade permission. Missing marks carry the previous value and block trading. Cash pays signed order values and fees. Independent reconstruction verified the cash and wealth paths and 37,521 primary-run order rows. No ledger change was required.
* The 426 distinct documents yield 86 usable issuer-quarters for five issuers. KDC's three quarters overlap 23 training rows and zero test rows. The fixed four-issuer comparison has 112 observed pairs in 1,431 monthly scores, 54 M2 splits and 44 changed selections against missingness alone. The net Sharpe difference of 0.00215 [−0.23952, 0.20508] leaves incremental value uncertain. Four FPT valuation dates support no daily strategy.
* The [bibliography](../../report/references.bib) retains all 14 prior entries, including the [Politis and Romano report](https://purl.stanford.edu/xh812zd4638). The six additions cover [regime switching](https://doi.org/10.2307/1912559), [random forests](https://doi.org/10.1023/A:1010933404324), [LightGBM](https://proceedings.neurips.cc/paper_files/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html), [illiquidity](https://doi.org/10.1016/S1386-4181(01)00024-6), [portfolio selection](https://doi.org/10.1111/j.1540-6261.1952.tb01525.x) and [Vietnamese momentum](https://doi.org/10.1016/j.jbef.2017.12.002). Publication records, proceedings and institutional copies supply the metadata.

## Return screen and affected runs

The design asks for extreme-move checks. The protocol at 5501dda does not choose 10%. The first numerical rule located is the DATA v1.0 freeze at 33eac64 on 14 December 2026 at 21:45 Singapore time, before the recorded implementation at 398839e. The record establishes neither the date results were first seen nor a scientific derivation for this cutoff. The defensible purpose is conservative quarantine of possible unresolved adjustment breaks.

The frozen panel tests absolute adjusted returns strictly above 0.10, then takes a rolling maximum over the current and previous 251 sessions, including partial and pre-entry history. All models within a sample share eligibility. In 87,400 dated-grid rows, floating-point arithmetic flags 35 changes across six names and covers 3,130 distinct stock-days. SHB on 29 May 2018 rose from 2,200 to 2,420. The computed return of 0.10000000000000009 crosses the threshold spuriously. Comparing decimal price changes directly leaves 34 flags and 2,878 stock-days. Neither set intersects dated membership. Omitting the rule entirely preserves all 50,076 eligible Core keys, including the inputs to the dated extensions. The frozen panel is unchanged.

Flags cannot establish price error. TPB on 7 December 2018 coincides with a [dividend event](https://static2.vietstock.vn/vietstock/2018/12/5/20181205_TPB%20181205%20The%20record%20date%20for%20the%20dividend%20payment%20-%20QN.pdf). SHB on 4 February 2020 precedes the [5 February record date](https://www.shb.com.vn/wp-content/uploads/2020/01/Thong-bao-chot-danh-sach-co-dong.pdf). Both have adjustment-factor changes. These notices do not establish the correct adjusted return or resolve every event. No threshold search was performed.

Only the two retrospective roster fits used the corrected comparison. Rebuilding their predefined specifications restored 96 and 66 SHB rows in 2019. Test eligibility did not change. The altered training sample changed fitted predictions and reversed the higher-floor Sharpe ordering.

|Liquidity floor|No return screen|Original → corrected eligible rows|M0 Sharpe before → after|M2 Sharpe before → after|Corrected M2 minus M0, 95% interval|
|---|---:|---:|---:|---:|---:|
|VND 5 billion|63,371|62,280 → 62,376|0.678 → 0.776|0.257 → 0.536|−0.240 [−0.682, 0.257]|
|VND 20 billion|55,945|55,242 → 55,308|0.486 → 0.548|0.521 → 0.390|−0.158 [−0.469, 0.154]|

## Preservation and residual limits

The original outputs/available remains under the historical manifest. The [supplement](REVISION_ARTIFACT_MANIFEST.csv) covers outputs/available-v2. The fit requires a new directory. Of 61 and 53 generated paths, the registered comparisons exclude two common index paths at each floor. The 14 roster scores and 110 registered scenarios replace their earlier versions in the active totals of 91 and 274. The historical public matrices remain available at 71aace3.

All 225 former hard-link pairs match their historical digests with no shared output inodes. The CLI protects archived destinations, verification disables persistence and full report refresh now directs fill-stress writes to temporary copies. See the [checks](evidence/manuscript-revision.log) and [reproduction instructions](../REPRODUCIBILITY.md).

The 49-name sample is retrospective. Vendor adjustment history, actual fills, original release timing and persistent out-of-sample advantage remain unresolved. Sixteen contributor products remain deferred. Formal submission still requires author metadata.
