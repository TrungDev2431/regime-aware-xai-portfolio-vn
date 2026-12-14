# Contributor integration verification · 15 December 2026

This record describes the earlier verification stage. See [final coverage](FUNDAMENTAL_RECOVERY_COVERAGE.md) and [feature use](FUNDAMENTAL_FEATURE_UTILIZATION.md) for the subsequent experiments.

**Finding.** The integration branch uses selected inputs from pinned snapshots. None of the three contributor heads is an ancestor of the integration branch. The supplier of many Alpha series is the local workspace. Trung carries a duplicate of most of that export. Crediting both copies as independent sources would overstate coverage.

## Git evidence

The second fetch with tags left all four remote heads unchanged. Local branches were main and integration/full-research-pipeline. The remote HEAD alias points to origin/main. At audit start the integration tip was c50d9d1398b1999d84f55af6f20334baac195c9b. The extension run records this base plus hashes of the working source files. [Ancestry and patch checks](evidence/usage-check.log) compare every pinned path and SHA-256, test merge ancestry and run git cherry. No contributor commit had an equivalent patch on the integration branch. This does not exclude selective reuse.

|Branch|Pinned SHA|Files|Imported data or evidence|Merged|
|---|---|---:|---|---|
|main and origin/main|549322023a3f9d3ef3bada0bf2807c22c2994f84|8|Design and initial demo, no production observations|Base ancestor|
|origin/Trung|1f430d1a72f0ac1e26b3bc6bcf1260ce39a895c5|508|449 CSV, JSON or Parquet files|No|
|origin/hien|63315c7ba66b90032ef26162a19b3fddf1ac1860|28|Four QC files, no processed Parquet|No|
|origin/qc|374b590c2d4e29d2730cff2964623f9eaf6b0fe3|23|Twelve evidence files, no processed Parquet|No|

The [file inventory](../../qc/branch_file_inventory.csv) enumerates all 567 paths, including original code, tests, documentation, change status and blob IDs. [Code review](../../qc/code_review.csv) indexes functions. scripts/snapshot.py materializes identical files locally under data/snapshots/{branch}. Those ignored copies are absent from the tracked integration tree. Original scripts remain inspectable. Production code under src/vnresearch implements independent transformations.

## What moved through each stage

|Contribution|Imported and checked|Standardized and joined|Features, fitting and test use|
|---|---|---|---|
|Khoa workspace|104 frozen Alpha files, including local transition fixes. 103 exact duplicates on Trung.|Calendar, index repairs, static metadata and selected external series. Stock adjustments retained for checking.|Calendar across all models. External returns and volume in selected comparisons. No direct Alpha security bars in the production stock return series.|
|Trung prices|53 usable source files plus a crawl manifest reporting 54 attempted names. ITA absent. FLC, HAG and HNG outside the historical roster.|50 price files mapped to the calendar. 85,430 source rows plus 131 additional CafeF rows. The union has 87,400 keys, including absent quotes.|48 names contribute eligible history. KBC and PVD never qualify. NT2 contributes 2018 aggregate history only. 47 names contribute supervised train-window observations. 38 receive test scores.|
|Trung accounting|Raw, summary, standardized, PIT and valuation artifacts inspected. Date and accounting checks repeated.|Contributor standardization retained for audit. No validated release-time join.|No financial columns in either supervised panel, no state inputs and no fundamental, valuation or size experiment.|
|hien|Read external audits and timestamp comparisons. Observed four QC artifacts. The 16 listed products are missing at the fetched head.|Selected underlying series independently aligned from Alpha plus observed CafeF foreign trading.|No direct predictor from a hien data file. The expanded experiment uses lagged reconstructed market controls.|
|qc|Read issue tables, transition reconciliation, checks and documentation. 102 factors matched the workspace fixes by date and ticker across 103 flags.|Reconstructed calendar, rosters, factors, breadth, dispersion and pair correlations. The contributor transition file is a cross-check.|No imported qc price corrections or qc panel in training. Rebuilt eligibility and state variables drive the models.|

## Original code, tests and documentation

* **Trung.** scripts/s01_crawl_raw.py, s01c_prepare_price_inputs.py, s02_standardize.py, s03_calculate_features.py, s04_qc_fundamental.py and s05_valuation_daily.py use src/fundamental modules for crawling, PIT logic and valuation. See config/fundamental*.yaml, docs/01 through docs/12, the spot-check notebook and qc/fundamental* under that snapshot. The three tests/fundamental modules and tests/conftest.py were executed with the project suite. Forty-two inherited checks validate contributor behavior. None demonstrates a valid filing vintage.
* **hien.** src/audit_external.py, check_global_index.py, compare_kospi_nikkei.py, fetch scripts, clean_external_data.py, build_macro_pit.py, build_foreign_flow_rates.py, build_external_features.py and QC scripts accompany docs/BAO_CAO_NGUOI3_TIEN_DO.md and macro_external_data_dictionary.md. No test suite was present. The branch has comparisons to external indices and a summary of products. Generated time series are absent. Reusing the supplied generator would introduce fabricated flow and rate observations.
* **qc.** src/qc/qc_pipeline.py, reports/report_1.md, reports/report_2.md and twelve diagnostic files cover issues, reconciliation, membership and gate checks. No dedicated test suite was present. The upstream QC process writes into source folders. The current freeze independently checks unchanged inputs.
* **main.** README, design, roadmap, YAML and starter loader/features. Mock symbols and undelayed labels stay outside the study. No separate Khoa remote branch or expanded inventory was found.

## Reading the utilization matrix

[Dataset matrix](DATASET_UTILIZATION_MATRIX.csv) contains 936 physical input records, 24 missing products or capability gaps, and 12 derived or configured records. Missing rows have no observed sample size. Metadata counts refer to records, financial quarters to fiscal coverage, and date ranges to each file before joins. Workstream identifies the function of the input. Branch identifies its origin. The imported field means a file was locally available and hashed. A panel flag indicates that at least one selected field or transformed observation reached a panel. Global and regime flags include upstream inputs through labels, calendar and aggregates. Static sector descriptors and sparse weights have distinct diagnostic uses. VN30 price benchmarks do not enter model columns.

The stock file flags describe potential data dependencies, not the marginal impact of each individual quote. Coverage combines observed grid keys with eligible training or decision dates in the relevant history and label windows. The window screen allows 252 sessions forward from an input and 21 sessions backward for target endpoints. It is conservative for shorter horizons. Exact fitted features, dates and models are in [model usage](MODEL_FEATURE_USAGE_MATRIX.csv). Test use includes market-state dependencies. The 38-name count comes directly from prediction keys. [Portfolio usage](PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv) links each unique strategy and cost to its score or benchmark. Contributor duplicates are marked separately from their active canonical copies. The raw QC column preserves the original inventory verdict, while utilization describes downstream treatment.
