# Final data completion and submission decision

**Ready for academic submission with explicit scope limits.** The paper supports a historical, exploratory evaluation of VN30 stock rankings. Evidence remains insufficient for claims of market-wide generalization, daily point-in-time valuation, causal accounting effects or dependable net outperformance.

[Paper](../../reports/final/report.pdf) · [Slides](../../slides/final/presentation.pdf) · [Scientific validity](SCIENTIFIC_VALIDITY_REPORT.md) · [Replay instructions](REPRODUCIBILITY_REPORT.md) · [Matrices and controls](final/)

## Findings

1. **Inventory.** The [raw inventory audit](ACTUAL_ALPHA_INVENTORY.md) identifies a VN30 package with 49 original names and an adjusted subset. No broader local Alpha export surfaced. The historical VN30-roster-union sensitivity relaxes dated membership. Its retrospectively selected population prevents broader inference. Momentum led both liquidity screens.
2. **Accounting.** The [fiscal search](FUNDAMENTAL_RECOVERY_COVERAGE.md) covers 1,650 keys and 50 historical members. A combined 426 PDFs yield 86 accepted balance keys in 106 versions for five issuers, with mixed date evidence. The four-issuer model uses 83 keys. The KDC series overlaps only training. Just 112 of 1,431 monthly scores have observed balances.
3. **Attribution.** The [input and tree audit](FUNDAMENTAL_FEATURE_UTILIZATION.md) finds zero financial splits in the original regime model. It reproduces every score under three same-width controls. The pooled model uses the values but Sharpe rises only 0.0022 over missingness flags. The [matched tests](FUNDAMENTAL_NEGATIVE_CONTROLS.md) do not establish an incremental portfolio benefit.
4. **Regimes.** Pooled regime versus Global Rank IC changes by +0.0421 with a nominal positive interval. Net Sharpe changes by +0.0709 [−0.2065, 0.3410]. The primary Core result and its uncertainty are unchanged. Neither stage supplies a new holdout.

## Component valuation

[Four FPT notices](../../qc/valuation_points.csv) provide point observations of voting shares with zero treasury shares. Page 2 of the 22 June 2022 announcement confirms that 914,195,914 plus 182,830,658 gives 1,097,026,572. The earlier reconciliation covers July 2023 and June and October 2024. These are outstanding counts, distinct from EPS weighted averages and registered share capital. The [disclosure evidence](../../qc/publication_date_evidence.csv) maps each hash to its source.

The local reconstruction in scripts/remaining_inputs.py does not read the 87,698-row valuation table. It compares the next session's raw FPT close with the frozen Core mark, then multiplies by the announced count. Indications assume no intervening share change and use the observation session's close only after that close. They cannot be traded at that price with advance knowledge. The four dates are 23 June 2022, 13 July 2023, 19 June 2024 and 14 October 2024.

Trailing net revenue and parent earnings use the prior audited year plus current year-to-date less the comparative period in the same interim report. The comparative enters only at that interim date. The annual statement is on PDF page 13, codes 10 and 61. The first three interim statements are on page 8. October uses the August-reviewed first half on page 13, avoiding stale quarterly earnings. Parent book value uses equity less non-controlling interests on page 7, codes 400 and 429. We retain three book-to-market observations because the fourth fails the daily balance gate. The resulting four capitalization, earnings yield and sales-to-price calculations and three book-to-market calculations are local diagnostics. Cash-flow ratios lack a comparable verified sequence. No certified effective intervals bridge issuances, transfers, ex-dates or treasury events. With only one issuer and four observations, a matched cross-sectional valuation test is infeasible.

## Macro and foreign trading

The [reconstruction map](../../qc/macro_recovery.csv) and [independent replay](evidence/remaining.log) cover all nine cleaned series and three partial products. Each rerun matches the archived reconstruction exactly. This verifies transformations only. It cannot recover the missing contributor binaries or establish archived release vintages. Equity and futures proxies remain exploratory with delayed availability. Existing market flow, rates and external features retain their recorded lags. The generated macro series remains excluded. HSI, KOSPI and Nikkei replacements remain unresolved after HTTP 429 and mismatching local proxies. Revised releases were not backdated.

The [new December 2024 stock-level sample](../../qc/stock_flows.csv) returned 850 rows for 50 symbols. Of these, 833 have a tradable Core observation and reconcile buy minus sell for volume and value. ROS contributed 17 unusable rows. December 6, 11, 12, 13 and 23 are absent. No interpolation, backfill or assumption of contemporaneous publication enters training. Additional use requires complete sessions with historical release and revision evidence.

## Delivery and open items

The [model](final/MODEL_FEATURE_USAGE_MATRIX.csv) and [portfolio](final/PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv) matrices add ten distinct exploratory fits and ten 20 bp scenarios to the accepted 81 and 264. F1 replay, original baselines, constants and F5 are reused. See [data utilization](final/DATASET_UTILIZATION_MATRIX.csv) and [requirements](final/REQUIREMENTS_TRACEABILITY.csv). Earlier publications are retained as historical checkpoints. The final dashboard page reads aggregate audits.

Core and the representative pooled extension replayed exactly under the single-thread policy. All 112 tests passed. The remaining external dependencies are an independently inventoried broader export, issuer or exchange version histories for the [unresolved periods](../../qc/final_period_status.csv), effective capital intervals and archived macro and flow releases. These block stronger claims. They do not invalidate the narrower historical comparison.
