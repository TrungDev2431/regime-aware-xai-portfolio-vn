> **Historical checkpoint.** The [current recovery audit](FUNDAMENTAL_RECOVERY_REPORT.md) supersedes prior archive requests. The actual 49-name A–V inventory has been tested and partial issuer vintages recovered.

# Unused and restricted inputs

The [per-file matrix](DATASET_UTILIZATION_MATRIX.csv) is the disposition register. The treatments below explain the scientific scope. Exclusions remain in the archive.

## Workstream 1 · Alpha

The 49 original stock files and 29 adjusted files entered QA. The originally adjusted subset alone is incomplete. A second vendor-adjusted history covers the roster union including ROS. Using it consistently avoids stacking factors, splitting the basis across vendors or inferring a complete action register. Trading value comes from the matched CafeF field scaled to VND. Static classifications support descriptive sector variables and exposure only. The weight sample checks one security per session. Neither field selects the constituents. The 15 effective roster intervals in config/membership.csv determine membership.

The VN30 calendar and ten fallback index marks are retained. Stale Alpha VNINDEX observations were rejected. Its May 2024 volume fallback enters market features after the last training cutoff. Legacy 1,827-row breadth and dispersion were recalculated over 1,748 exchange sessions. VN30F1M adjusted and raw volumes differ. Version 1.1 uses prior raw volume standardized over 20 observations. Unknown contract rolls prevent interpreting continuous price returns or basis.

No 1,921-name raw archive, adequate listing and exit history or broader action history was found. A filter function alone cannot validate broader coverage. Using every observed name would preselect historical VN30 members. **Broader-universe tests remain blocked.**

## Workstream 2 · Financials, shares and value

The source chain is Trung/data/raw/{ticker}_*Quarterly*.parquet and raw/cafef_api summaries, then data/processed/*_standardized.parquet, fundamental_pit, fundamental_features_quarterly, daily fundamental_features and valuation_pit. The separate features export and stock_features were also inspected. Counts of standardized rows are 1,691 income statements, 1,748 balance sheets and 1,708 cash flows. Every one of the 1,781 consolidated fiscal records and 87,698 daily valuation rows uses regulatory_lag. A download time is evidence of retrieval only.

|Available field in valuation_pit|Non-null rows|Decision|
|---|---:|---|
|ROE_ttm|80,875|Quality blocked|
|revenue_growth_yoy|82,098|Growth blocked|
|debt_to_assets|86,306|Leverage blocked|
|cfo_ttm|49,241|Cash flow blocked|
|shares_outstanding, market_cap, log_market_cap|86,188 each|Effective shares and size blocked|
|PE and PB|79,947 and 85,037|Contemporaneous valuation blocked|

No dependable free-float history was found. Fiscal restatements could retrospectively change features even with a longer mechanical delay. Require original filings, dissemination timestamps, revision identifiers and effective share records. The valuation file's 53 names and the 54-name crawl list cannot substitute for dated membership. The contributor raw/universe/historical_membership file uses TICKER_* placeholders. The [financial checks](../../qc/fundamental_qc.csv) support internal consistency only. No trained configuration includes these fields.

## Workstream 3 · External inputs

* The hien QC summary lists 16 products, with none of their underlying Parquet files in that branch. The PMI, CPI, GDP and credit series in build_macro_pit.py are embedded observations with manually assigned or assumed release dates. As-released histories were unavailable. The rate builder estimates longer maturities and a 10-year government yield with generated noise. The foreign trading generator uses seeded random values. Those products and the resulting aggregate feature file are excluded.
* CafeF VNINDEX market records independently support buy and sell value and volume. Both net identities were checked. There are 1,181 observed sessions. The reported ownership field is zero throughout observed market records. A short MWG probe cannot supply comparable security-level history. Value imbalance and its rolling standardization enter original flow models. Version 1.1 adds net volume divided by total buy and sell volume. After lagging, 1,174 volume ratios and 1,019 standardized value ratios remain. Only one standardized value observation is present in 2020. Training-median imputation may encode missingness or period effects. No ownership or proprietary-flow inference is warranted.
* S&P 500, DXY, DJI and VXX show full same-date matches in hien's comparison file. VXX is used only as a return proxy in v1.1. This revises the earlier blanket exclusion in the v1.0 limitations. No futures replication or return-product equivalence is assumed. Nasdaq and OXY have poor symbol agreement. HSI has 1,397 flat changes. KOSPI and Nikkei exhibit inconsistent weekday offsets from March 2024. IF1 has unresolved roll and calendar issues. XAUUSD contributes lagged weekday changes. The overlapping XAUUSDT calendar is padded and omitted.
* For signals at 17:00 Vietnam time, same-date US observations are unavailable. The model uses strictly earlier dated observations, including FX, overnight rates, flow and futures volume. Gold has an extra day of separation. The as-of tolerance is seven calendar days for external joins and five for flow. These are availability proxies. Date records do not prove actual dissemination, US daylight-saving timestamps or original vintages. The additions are exploratory.

## Workstream 4 · QC

The Alpha master covers 49 identifiers. The independently reconstructed 50-name grid, effective rosters and eligibility flags supersede it. The qc branch supplied diagnostic evidence. Its 102 matching factors were never applied a second time. GVR and BCM first observations lack a previous vendor price. MWG has a documented forward adjustment. The production source remains a price proxy. A complete action tape and point-in-time weight archive would be needed for official total-return or index reconstruction.

The newer v1.1 panel adds market controls only. It leaves all 87,400 existing grid rows and original columns unchanged. There is no expansion of the investable universe.
