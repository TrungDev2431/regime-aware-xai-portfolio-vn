# Manuscript verification · DATA v1.2

The [current audit](../../FINAL_SCIENTIFIC_AUDIT.md) and [regional verification](../../scripts/hien_results.py) extend the frozen study. The report adds a coverage table in Section 2, the pipeline in Section 3 and regional results in Section 5.11. The presentation uses 14 main slides and eight backups.

The [research design](../../regime_aware_quant_research_full_report.md) defines the questions and hypotheses. The [data plan](../../KE_HOACH_CHUAN_BI_DU_LIEU_PHAN_CONG_NHOM_KHOA.md) defines roles and availability. [Contributor evidence](BRANCH_INTEGRATION_VERIFICATION.md) supports the source attributions. Author order, names, student identifiers and affiliation await confirmation.

|Question|Article sections|Evidence and interpretation|
|---|---|---|
|RQ1, H1. Distinct states|3.2, 5.2|Figure 5, regime_diagnostics.csv and transitions.csv. The fitted partition changes between years.|
|RQ2, H1. Market characteristics|2.4, 5.2|Figure 1 and Table 3. Return and risk measures also enter clustering.|
|RQ3, H2. Signal dependence|5.3, 5.5|Feature IC varies by state. Six middle-state months limit inference.|
|RQ4, H3. Ranking|4, 5.3, 5.6, 5.8, 5.11|Tables 4–6 and Figures 8, 10 and 11. The primary interval spans zero. The regional extension reduces mean rank IC.|
|RQ5, H4. Attribution|3.3, 5.5, 5.11|Figure 7 and [held-out contributions](../../results/v12/attribution.csv). A common score shift cancels after centering.|
|RQ6, H5. Portfolio risk|3.4, 5.4, 5.6, A|Figure 6 and Table 4. Drawdown improves against M0. Momentum leads on Sharpe.|
|RQ7, H6. Turnover and costs|5.4, 5.7, B|Figure 9 and Table 9. Costs reduce historical returns.|
|RQ8. Stability|5.2–5.6, B|rank_stability.csv and Table 10. Omitting 2022 reverses the Sharpe advantage.|
|Synthesis|6–7|Table 7 distinguishes descriptive and inferential evidence.|

## Verification paths

* [Coverage](../../results/data_comparison/data_comparison.md) supplies Table 1 and Figure 4. The [data script](../../scripts/hien_data.py) checks file identity, native lags, availability and unchanged dated rows. The [pipeline diagram](../../report/figures/pipeline.pdf) summarizes the signal and execution sequence.
* [Publication checks](../../scripts/check_publication.py) reconstruct original scores, 25 primary paired comparisons, annual coverage, feature correlations and 11 information-set contrasts. [Extended checks](../../scripts/check_extended.py) verify 23 comparisons. [Independent checks](../../scripts/independent_audit.py) cover the historical matrices, ledgers and controls.
* [Regional and control checks](../../scripts/hien_results.py) use held-out predictions, daily portfolios and annual estimators. [Aggregate replay](../../scripts/hien_exhibits.py) checks the public paths and regenerates Table 6 and Figure 11. Table 11 in Appendix C gives the financial controls.
* [Publication hashes](../../report/publication.json) and [execution evidence](../../results/v12/execution.log) tie both rendered PDFs to the public exhibits.
