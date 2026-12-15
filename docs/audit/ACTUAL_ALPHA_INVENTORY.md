# What the local Alpha export contains

**Finding — Core historical VN30 package.** The available historical VN30-roster-union experiment uses the complete set of locally identified Alpha equities. No separate A–V export was identified. The owner’s alphabetical acquisition history may describe another source collection. Its size, completeness and any upstream filtering remain unknown. There is no numerical target for acceptance.

|Project path|Files|Symbols|Rows|Observed span|
|---|---:|---:|---:|---|
|quant_research_data/01_stock_vn30_orig_unadjusted/|49|49|88,211|2018-01-01 to 2024-12-31|
|quant_research_data/01_stock_vn30/|29|29|51,698|2018-01-01 to 2024-12-31|
|data/snapshots/Trung/data/quant_research_data/ under those same two paths|78|49|139,909|Same as above|
|data/snapshots/Trung/data/raw/market/stock_daily.parquet|1|49|84,373|2018-01-02 to 2024-12-31|
|data/snapshots/Trung/data/raw/cafef_prices/|53|53|87,704|2018-01-02 to 2024-12-31|
|data/snapshots/Trung/data/external_inputs/prices_unadjusted.parquet|1|53|87,698|2018-01-02 to 2024-12-31|

Each Alpha equity file has exactly one byte-identical mirror. The compiled table has the same 49 identifiers. The contributor’s quant_research_data/_README.md describes 49 VN30 names and _MANIFEST.json records them in sections.01_stock_vn30.details. The adjusted folder alone omits 20 names. Reading the originals recovers all 49. ROS is absent from Alpha. The independent CafeF set includes ROS and three non-roster names (FLC, HAG and HNG). Adding those names would change both source and selection rule.

## Search boundary

The [file ledger](../../qc/actual_alpha_inventory.csv) records paths, SHA-256, dates and identifiers. [Per-file bar diagnostics](../../qc/alpha_inventory.csv) retain invalid marks and session gaps. The [discovery log](evidence/actual-inventory.log) covers ignored and untracked files, Parquet magic and schemas, price-like CSV headers, archive signatures and Git object names. It scanned 857 Parquet files at discovery, including nested directories and derived products. Later runs can include additional generated files. The virtual environment, caches and unrelated workspaces are outside the inventory.

After fetch, Trung contained 441 Parquet paths including 78 stock-series paths. Main, hien and qc contained none. No local archive or LFS payload surfaced. The LFS history match was a reference in project code. No acquisition script or manifest identified an additional exchange-wide stock export. An upstream subset or missing external transfer remains possible. Resolving this requires a custodian export manifest with ticker, file path and hash, or the original archive.

## Selection risk

The daily screen in scripts/available.py uses observed history, the 252-session activity and shock checks, 60 consecutive traded sessions and trailing liquidity. The two pre-existing screens use VND 5 and 20 billion. The cross-section is dynamic given a fixed, retrospectively selected list. At the lower floor, 3,918 eligible stock-days preceded first observed membership. Of 2,077 monthly scores, 691 (33.3%) were outside dated membership and 84 (4.0%) preceded first entry. First entry is left-censored in 2018. See [ticker diagnostics](../../qc/selection_bias.csv).

Future inclusion can favor eventual entrants. Never-members and failed or delisted companies may be missing. Retaining former members mitigates one source of attrition but cannot eliminate this conditioning. Dated Core remains primary. Momentum led both liquidity screens. With the [corrected return comparison](MANUSCRIPT_REVISION.md), the mixture minus global Sharpe difference was −0.240 with a paired interval of [−0.682, 0.257] at the lower floor and −0.158 [−0.469, 0.154] at the higher floor. This comparison cannot answer the broader-market question.
