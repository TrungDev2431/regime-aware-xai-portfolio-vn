# Manuscript verification

The [design](../../regime_aware_quant_research_full_report.md) supplies the research questions and hypotheses. The [data plan](../../KE_HOACH_CHUAN_BI_DU_LIEU_PHAN_CONG_NHOM_KHOA.md) supplies roles and availability requirements. [Contributor evidence](BRANCH_INTEGRATION_VERIFICATION.md) limits attribution to verified work. Names, student identifiers, order and affiliation remain editable pending confirmation.

|Question and hypothesis|Article section|Evidence and assessment|
|---|---|---|
|RQ1, H1. Distinct states|4.2, 6.1|Figure 1, regime_diagnostics.csv, transitions.csv. Partition is descriptive and changes over time.|
|RQ2, H1. Market characteristics|3, 6.1|Table 2. Low-trend volatility and correlation are higher. The clustering uses these variables.|
|RQ3, H2. Signal dependence|6.2, 6.4|importance_state.csv, ic_state.csv. Conditional feature correlations vary. Six middle-state months limit inference.|
|RQ4, H3. Ranking|5, 6.2, 6.5|Table 3, Figure 4. Low-state gain, aggregate paired interval includes zero.|
|RQ5, H4. Attribution|4.3, 6.4|Figure 3, attribution_state.csv. Differences persist after centering. Causality remains unidentified.|
|RQ6, H5. Portfolio risk|4.4, 6.3, 6.5|Figure 2, Table 3. Smaller drawdown versus M0, lower Sharpe than momentum.|
|RQ7, H6. Turnover and costs|6.3, 7.1, B|Figure 5, Table 5. Fee drag is visible. No factor-adjusted alpha claim.|
|RQ8. Stability|6.1, 6.4, 6.5, B|rank_stability.csv, Table 6. Omitting 2022 reverses the Sharpe gain.|
|Data preparation and availability|3, 4, A, C|Coverage, QC, market_summary and features tables. Dated roster, correction, missingness and purge conventions documented.|
|Robustness and figures|7, B, C|Tables 4–7 and Figures 1–5 consolidate the proposed plots. Coverage, exposure, transition and drift details remain in numerical evidence. Additional EDA can be generated with the run-eda stage.|
|Scope and negative controls|7.2–7.3, 8–9, C|[Roster](ACTUAL_ALPHA_INVENTORY.md), [coverage](FUNDAMENTAL_RECOVERY_COVERAGE.md) and [controls](FUNDAMENTAL_NEGATIVE_CONTROLS.md). Four indicative valuations, no daily series.|

Tables refer to [the published CSVs](../../report/tables). [The independent check](../../scripts/check_publication.py) derives five monthly IC paths from ranks, net returns from wealth, CAGR, drawdown, Sharpe and all 25 paired differences with their 50 interval endpoints. Figure sources are regimes, portfolio_returns, paired, attribution_state and performance. The article and slides share the five charts and score table. Six numerical tables are typeset from results. Table 1 records protocol choices.

The [bibliography](../../report/references.bib) has 14 cited works. Metadata were checked against publication and bibliographic records, using DOI identifiers and the NeurIPS proceedings. The article uses author-year citations. The 14-page A4 article has the conclusion and Appendix A on page 11, Appendices B and C on pages 12 and 13, and references on page 14. The 11-frame presentation uses the same notation. Both were rendered and inspected page by page. The build rejects unresolved references and overfull boxes.
