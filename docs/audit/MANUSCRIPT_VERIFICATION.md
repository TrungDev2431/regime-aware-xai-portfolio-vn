# Manuscript verification

The [research design](../../regime_aware_quant_research_full_report.md) defines the questions and hypotheses. The [data plan](../../KE_HOACH_CHUAN_BI_DU_LIEU_PHAN_CONG_NHOM_KHOA.md) defines roles and availability. [Contributor evidence](BRANCH_INTEGRATION_VERIFICATION.md) supports the source attributions. Author order, names, student identifiers and affiliation await confirmation.

|Question|Article sections|Evidence and interpretation|
|---|---|---|
|RQ1, H1. Distinct states|4.2, 6.1|Figure 3, regime_diagnostics.csv and transitions.csv. The descriptive partition changes across annual fits.|
|RQ2, H1. Market characteristics|3.3, 6.1|Figure 1 and Table 2. Low-trend volatility and correlation are higher. Both enter clustering.|
|RQ3, H2. Signal dependence|6.2, 6.4|Feature IC for 60-session returns varies across states. Six middle-state months limit inference. See the replay's feature_ic.csv and the published ic_state.csv.|
|RQ4, H3. Ranking|5, 6.2, 6.5, 7.2|Tables 3–4 and Figures 6 and 8. The low-state gain is descriptive. The primary pooled interval spans zero and the estimate depends on the baseline.|
|RQ5, H4. Attribution|4.3, 6.4|Figure 5 and attribution_state.csv. Centered contributions vary across stocks. They do not identify causal effects.|
|RQ6, H5. Portfolio risk|4.4, 6.3, 6.5, A|Figure 4 and Table 3. Smaller drawdown versus M0, lower Sharpe than momentum.|
|RQ7, H6. Turnover and costs|6.3, 7.1, B|Figure 7 and Table 7. Costs reduce simulated returns. There is no factor-adjusted alpha estimate.|
|RQ8. Stability|6.1, 6.4, 6.5, B|rank_stability.csv and Table 8. Omitting 2022 reverses the Sharpe gain.|
|Synthesis|8–9|Table 5 distinguishes descriptive findings, uncertainty and the limits of inference for H1–H6.|

## Trace from evidence to exhibits

* Sections 3–4 and Appendix A use the [frozen gate](../../qc/DATA_v1.0.json), membership calendar and [data lineage](../DATA_LINEAGE.md). Table 1 summarizes the primary protocol. Figures 1–2 use daily eligibility, market returns, standardized features and [financial coverage](final/coverage.csv). The [screen check](../../tests/test_recovery.py) removes only the return exclusion from each eligibility rule.
* [Publication checks](../../scripts/check_publication.py) reproduce the five main paths, 25 paired comparisons, market summaries, annual counts, correlations and all 11 rows of [Table 4 and Figure 8](../../report/tables/feature_sets.csv). [Extension checks](../../scripts/check_extended.py) verify dated controls, probabilities and 23 paired comparisons. Section 7.1 and Tables 6–8 cover alternative models, trading rules and year sensitivity.
* Section 7.3 uses the [retrospective sample](ACTUAL_ALPHA_INVENTORY.md) and [paired results](recovered/paired.csv). Section 7.4 and Appendix C distinguish [document recovery](FUNDAMENTAL_RECOVERY_COVERAGE.md), observed inputs, [split counts](final/expanded_usage.csv), [Table 9 controls](final/expanded_controls.csv) and [valuation dates](../../qc/valuation_points.csv).
* [Independent recalculation](../../scripts/independent_audit.py) verifies labels, state filters, ranks, NAV, synthetic units, cash, fees, post-cost orders, financial splits and the missingness contrast. See the [revision record](MANUSCRIPT_REVISION.md) and [verification output](evidence/manuscript-revision.log).

The [article](../../report/report.pdf) has 18 A4 pages. Table 4 and Figure 8 share page 12. The synthesis is on page 14, the appendices span pages 14–17 and the 20 cited works appear on page 18. The [14 slides](../../slides/presentation.pdf) share eight figures and the main score table with the article. The [publication manifest](../../report/publication.json) binds the PDFs, sources and public exhibits. Both PDFs were rendered and inspected page by page.
