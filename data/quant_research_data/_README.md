# Quant Research Data Package

## Nội dung
- `01_stock_vn30/` — 49 mã VN30 daily OHLCV (adjusted)
- `02_index_vn/` — VNINDEX, VN30, futures + **market_breadth, cross_sectional** (derived)
- `03_index_global/` — 10 global indices
- `04_commodity/` — gold
- `05_macro/` — rate + FX
- `06_universe/` — weight_vn30 + **sector_mapping** (hardcoded ICB)
- `_MANIFEST.json` — metadata crawl
- `_QC_REPORT.json` — data quality checks

## Scope
**MVP Technical + Regime** — không bao gồm fundamental (không có nguồn).

## Missing (chấp nhận)
- Corporate actions (dùng adjusted close từ platform)
- Financial statements / Valuation (không có vendor)
- Foreign flow (không có nguồn)


## Adjustment note

Price series in `01_stock_vn30/` has been adjusted for 102 transition events
across 29/49 VN30 constituents. Adjustment factors are documented in
`_transition_fixes.csv`.

Raw original series kept in `01_stock_vn30_orig_unadjusted/` for audit.

Estimated error: ±2-5% per event (empirical factor), cumulative < 5% over
the full 2018-2024 period for most tickers. Apply winsorization at feature
engineering stage for additional robustness.

Method: for each transition day t with |empirical_factor - 1| > 3%, all
pre-t rows are multiplied by the factor (adjusted-to-today convention).
Transition bars are dropped due to mixed-reference OHLC.
