# KẾ HOẠCH CHUẨN BỊ DỮ LIỆU & PHÂN CÔNG NHÓM 4 NGƯỜI

## Project
**Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market**

## Leader
**Khoa — Team Leader / Alpha Platform Access Owner / Market Data Acquisition Lead**

---

# 1. MỤC TIÊU GIAI ĐOẠN CHUẨN BỊ DỮ LIỆU

Mục tiêu là xây dựng một bộ dữ liệu:

```text
Correct
+
Point-in-Time
+
Traceable
+
Reproducible
+
Research-Ready
```

đủ để phục vụ:

- Data Cleaning
- Feature Engineering
- Market Regime Detection
- Global ML
- Regime-Aware ML
- SHAP Explainability
- Portfolio Construction
- Walk-Forward Backtesting
- Transaction Cost Analysis
- Robustness Tests
- Viết Report

Nguyên tắc:

> **Không bắt đầu thực nghiệm chính thức trước khi bộ Core Data được freeze và vượt qua QC.**

---

# 2. GIỚI HẠN THỰC TẾ CỦA ALPHA PLATFORM

Khoa là thành viên duy nhất có quyền truy cập Alpha Platform.

## Alpha hiện cung cấp được

### Inventory hiện có

```text
2018-01-01 → 2024-12-31
```

bao gồm:

- 49 mã cổ phiếu VN30 / historical VN30-related universe
- Daily OHLCV
- Trading Value
- VNINDEX
- VN30
- VN30F1M
- Global indices
- Gold
- USD/VND
- Overnight interest rate
- Historical VN30 weights / membership
- Sector mapping
- Derived breadth / cross-sectional data
- Empirical stock-price adjustment logs

### Khả năng mở rộng

Alpha có thể crawl khoảng:

```text
1.921 mã cổ phiếu Việt Nam
```

nhưng phần mở rộng này:

> **chỉ có OHLCV / market-price data**

Không giả định Alpha cung cấp:

- Corporate Actions
- Financial Statements
- Announcement Date
- Shares Outstanding
- Market Cap
- Valuation
- Foreign Flow
- Proprietary Flow
- Bid-Ask / Order Book

Các nhóm dữ liệu trên phải được tìm từ nguồn khác nếu muốn bổ sung.

---

# 3. INVENTORY HIỆN CÓ

```text
quant_research_data/
├── 01_stock_vn30/
├── 01_stock_vn30_orig_unadjusted/
├── 02_index_vn/
├── 03_index_global/
├── 04_commodity/
├── 05_macro/
├── 06_universe/
├── _MANIFEST.json
├── _QC_REPORT.json
├── _transition_fixes.csv
├── _transition_events.parquet
└── _README.md
```

## Stock Core

- 49 mã
- Daily OHLCV
- Adjusted bằng empirical transition-fix
- 103 transition events detected
- 102 adjustment fixes
- 29/49 mã có transition event

## Index / Market

- VNINDEX
- VN30
- VN30F1M
- Global indices
- DXY
- VXX
- Gold
- USD/VND
- Overnight interest rate

## Universe

- Historical VN30 weights
- 49 ticker mapping
- Sector mapping

## Derived

- Market Breadth
- Cross-Sectional Statistics
- Average Pairwise Correlation

---

# 4. CÁC VẤN ĐỀ PHẢI XỬ LÝ

Trước modeling cần reconcile:

1. Master universe ghi 49 stocks.
2. FRT và APH xuất hiện trong coverage nhưng không nằm trong master 49.
3. HDB xuất hiện ở nhiều classification khác nhau.
4. Số file trong mô tả một số folder chưa thống nhất.
5. 103 transition events nhưng chỉ 102 fixes.
6. Market Breadth được tính trước khi swap bản stock fixed.
7. Cross-Sectional data được tính trước khi swap bản stock fixed.
8. QC report hiện tại chạy trên bản chưa fixed.
9. Không có corporate actions chính thức để verify adjustment.
10. Universe hiện tại chỉ 49 mã, còn hẹp cho robustness.

---

# 5. NGUYÊN TẮC PHÂN CÔNG MỚI

4 thành viên được chia thành 4 workstream tương đối độc lập.

| Thành viên | Vai trò |
|---|---|
| **Khoa** | Leader + Alpha Market Data |
| **Người 2** | Fundamental + Shares + Valuation |
| **Người 3** | Macro + Flow + External Data |
| **Người 4** | Data QC + Corporate Actions Research + Universe + Integration |

Mục tiêu:

> Khoảng 80–90% công việc có thể chạy song song.

Chỉ dependency ở giai đoạn cuối:

```text
Khoa Market Data
        │
        ▼
Người 4 Integration
        ▲
        │
 ┌──────┴──────┐
 │             │
Người 2      Người 3
Fundamental  Macro / Flow
```

---

# 6. WORKSTREAM 1 — KHOA

# TEAM LEADER / ALPHA MARKET DATA LEAD

## 6.1. Vai trò

Khoa chịu trách nhiệm cho những dữ liệu chỉ Khoa truy cập được:

- Alpha Platform
- Inventory hiện tại
- 1.921-stock OHLCV expansion
- Raw market-data snapshot
- Market-data manifest
- Coverage inventory
- Re-query Alpha khi phát hiện lỗi crawl

Khoa **không chịu trách nhiệm chính** cho:

- Fundamental
- Valuation
- Foreign Flow
- Macro collection
- Corporate Actions sourcing
- Final data integration
- Feature Engineering
- ML

---

# 7. NHIỆM VỤ CỦA KHOA

## 7.1. Freeze inventory hiện tại

Giữ nguyên bản hiện tại:

```text
quant_research_data_v0/
```

Không overwrite.

Tạo:

```text
snapshot_date
dataset_version
manifest
```

Nếu được:

```text
file_hash
```

---

## 7.2. Crawl inventory 1.921 stocks

Trước khi quyết định modeling universe, cần crawl / inventory toàn bộ ticker có thể truy cập.

Tạo:

```text
stock_master_alpha.parquet
```

Schema tối thiểu:

```text
ticker
available_start
available_end
rows
```

Nếu platform có thêm:

```text
exchange
company_name
```

thì lưu.

Không giả định metadata nào Alpha không thực sự cung cấp.

---

## 7.3. Crawl OHLCV toàn bộ universe khả dụng

Raw folder:

```text
data/raw_alpha/stock_daily/
```

Schema:

```text
datetime
open
high
low
close
volume
value
```

Nếu một số ticker không có `value`, ghi rõ trong manifest.

Raw Alpha:

- không sửa
- không drop row
- không adjust
- không manual clean

---

## 7.4. Tạo Market Inventory

Mỗi ticker phải có:

```text
ticker
rows
start_date
end_date

missing_days
missing_pct

zero_volume_count
zero_value_count

min_price
max_price
```

Có thể thêm:

```text
extreme_return_count
```

nhưng đây chỉ là inventory flag, chưa phải final QC.

### Deliverable

```text
qc/alpha_market_inventory.csv
```

---

## 7.5. Đánh dấu trạng thái price

Phải phân biệt:

### 49 Core Stocks

```text
price_status = empirical_adjusted
```

### 1.921 Expanded Stocks

```text
price_status = raw_unadjusted
```

Không trộn hai loại price series mà không có metadata.

---

## 7.6. Tạo Alpha Manifest

Mỗi ticker/file:

```text
dataset
ticker

requested_start
requested_end

actual_start
actual_end

rows
columns

crawl_timestamp
elapsed_sec

status
error_message
```

Nên thêm:

```text
dataset_version
schema_version
raw_hash
```

### Deliverable

```text
data/raw_alpha/_MANIFEST.json
```

---

## 7.7. Hỗ trợ QC bằng re-query

Nếu Người 4 phát hiện:

```text
ticker ABC
abnormal return
missing block
strange price
duplicate date
```

Khoa chịu trách nhiệm kiểm tra lại Alpha source.

Flow:

```text
Người 4 QC
    ↓
Issue List
    ↓
Khoa re-query Alpha
    ↓
Raw confirmation
    ↓
Người 4 xử lý
```

---

# 8. DELIVERABLE CỦA KHOA

```text
data/raw_alpha/
├── stock_daily/
├── stock_master_alpha.parquet
└── _MANIFEST.json

qc/
└── alpha_market_inventory.csv

docs/
└── ALPHA_DATA_NOTES.md
```

## Definition of Done — Khoa

- [ ] Freeze current inventory
- [ ] Crawl/inventory 1.921 tickers
- [ ] Full OHLCV raw snapshot
- [ ] Coverage statistics
- [ ] Manifest đầy đủ
- [ ] Failed crawl được log
- [ ] Raw không bị sửa
- [ ] Price status phân biệt adjusted/raw
- [ ] Re-query các issue Người 4 phát hiện

---

# 9. WORKSTREAM 2 — NGƯỜI 2

# FUNDAMENTAL / SHARES / VALUATION LEAD

Người 2 **không phụ thuộc Alpha**.

Nhiệm vụ chính:

> Tìm và xây dựng các dữ liệu fundamental / valuation từ nguồn khác.

---

# 10. NHIỆM VỤ NGƯỜI 2

## 10.1. Source Discovery

Tìm nguồn có thể cung cấp:

```text
Financial Statements
Announcement Date
Shares Outstanding
Market Cap
PE
PB
PS
EV/EBITDA
Dividend Yield
```

Đánh giá từng nguồn theo:

```text
coverage
history
reliability
announcement timestamp
downloadability
licensing/access
```

### Deliverable đầu tiên

```text
docs/fundamental_source_audit.md
```

---

## 10.2. Financial Statements

Ưu tiên xây:

```text
income_statement.parquet
balance_sheet.parquet
cashflow.parquet
```

### Income

```text
ticker
fiscal_period
announcement_date
revenue
gross_profit
operating_profit
EBIT
EBITDA
interest_expense
pretax_income
net_income
EPS
```

### Balance Sheet

```text
ticker
fiscal_period
announcement_date
cash
current_assets
inventory
total_assets
short_term_debt
long_term_debt
total_debt
total_liabilities
equity
book_value
```

### Cash Flow

```text
ticker
fiscal_period
announcement_date
operating_cash_flow
investing_cash_flow
financing_cash_flow
capex
```

---

## 10.3. Announcement Date / PIT

Đây là field quan trọng nhất.

Nếu:

```text
fiscal_period = 2023Q4
announcement_date = 2024-03-28
```

thì data chỉ được sử dụng từ:

```text
2024-03-28
```

trở đi.

Không merge fundamental bằng fiscal period đơn thuần.

---

## 10.4. Shares / Market Cap

Xây:

```text
ticker
date
shares_outstanding
free_float_shares
free_float_ratio
```

Nếu có:

```text
market_cap
free_float_market_cap
```

---

## 10.5. Valuation

Xây:

```text
date
ticker
PE
PB
PS
EV_EBITDA
market_cap
enterprise_value
dividend_yield
```

---

## 10.6. Fundamental Features

### Quality

```text
ROE
ROA
gross_margin
operating_margin
net_margin
```

### Growth

```text
revenue_growth_yoy
eps_growth_yoy
net_income_growth
asset_growth
```

### Leverage

```text
debt_to_equity
debt_to_assets
interest_coverage
```

### Cash Flow

```text
OCF_to_assets
free_cash_flow
FCF_margin
```

### Value

```text
earnings_yield
book_to_market
sales_to_price
FCF_yield
```

### Size

```text
market_cap
log_market_cap
```

---

# 11. FALLBACK CHO NGƯỜI 2

Nếu không tìm được:

```text
announcement_date
```

đủ tin cậy:

> Không ép fundamental vào Core Model.

Khi đó Fundamental trở thành:

```text
Optional Extension
```

thay vì làm hỏng Point-in-Time consistency.

---

# 12. DELIVERABLE NGƯỜI 2

```text
data/raw_external/fundamentals/

data/processed/
├── fundamental_pit.parquet
├── fundamental_features.parquet
└── valuation_pit.parquet

qc/
└── fundamental_qc.csv

docs/
├── fundamental_source_audit.md
└── fundamental_data_dictionary.md
```

## Definition of Done — Người 2

- [ ] Source audit
- [ ] Financial statements standardized
- [ ] Announcement-date logic
- [ ] PIT dataset
- [ ] Shares data nếu có
- [ ] Market cap nếu có
- [ ] Valuation nếu có
- [ ] Fundamental QC
- [ ] Limitations documented

---

# 13. WORKSTREAM 3 — NGƯỜI 3

# MACRO / FOREIGN FLOW / EXTERNAL DATA LEAD

Người 3 cũng **không phụ thuộc Alpha**.

Nhiệm vụ:

> Xây dataset mô tả market state và external environment.

---

# 14. NHIỆM VỤ NGƯỜI 3

## 14.1. Audit data hiện có

Đã có:

```text
USD/VND
Overnight Rate
S&P500
NASDAQ
DJI
DXY
KOSPI
Nikkei
HSI
VXX
IF1
OXY
Gold
```

Kiểm tra:

```text
coverage
missing dates
calendar mismatch
schema
extreme values
```

---

## 14.2. Foreign Flow

Tìm nguồn ngoài Alpha cho:

```text
date
ticker

foreign_buy_volume
foreign_sell_volume

foreign_buy_value
foreign_sell_value

foreign_ownership
foreign_room
```

Tạo:

```text
foreign_net_value
foreign_net_volume
foreign_flow_ratio
foreign_flow_zscore
```

Trong đó:

```text
foreign_flow_ratio
=
(foreign_buy_value - foreign_sell_value)
/
trading_value
```

Nếu không tìm được stock-level:

có thể tìm market-level flow và ghi rõ limitation.

---

## 14.3. Rates

Hiện có:

```text
Overnight Rate
```

Tìm thêm nếu khả thi:

```text
1M
3M
6M
12M

Gov Bond 1Y
Gov Bond 5Y
Gov Bond 10Y
```

Feature:

```text
rate_change
rate_volatility
yield_curve_10y_1y
yield_curve_5y_1y
```

---

## 14.4. Macro

Ưu tiên:

### High

```text
CPI
PMI
Credit Growth
```

### Medium

```text
M2 Growth
Industrial Production
GDP
```

### Optional

```text
Retail Sales
Core CPI
```

Bắt buộc lưu:

```text
period
release_date
value
```

Không forward-fill trước `release_date`.

---

## 14.5. FX

Giữ:

```text
USDVND
DXY
```

Optional:

```text
CNYVND
```

Feature:

```text
fx_return
fx_momentum
fx_volatility
```

---

## 14.6. Commodities

Hiện có:

```text
Gold
```

Có thể thêm:

```text
Brent
WTI
Copper
Coal
```

Không bắt buộc nếu deadline ngắn.

---

# 15. DELIVERABLE NGƯỜI 3

```text
data/raw_external/
├── foreign_flow/
├── macro/
├── rates/
├── fx/
├── commodity/
└── global_index/

data/processed/
├── foreign_flow.parquet
├── macro_pit.parquet
├── rates.parquet
└── external_market_features.parquet

qc/
└── macro_external_qc.csv

docs/
└── macro_external_data_dictionary.md
```

## Definition of Done — Người 3

- [ ] Existing external data audit
- [ ] Foreign flow source search
- [ ] Rates extension
- [ ] CPI / PMI / Credit Growth
- [ ] FX alignment
- [ ] External indices QC
- [ ] Commodity data nếu khả thi
- [ ] Release-date alignment
- [ ] Limitations documented

---

# 16. WORKSTREAM 4 — NGƯỜI 4

# DATA ENGINEERING / QC / CORPORATE ACTIONS / UNIVERSE / INTEGRATION

Người 4 chịu trách nhiệm biến các data stream thành:

> **Research-Ready Dataset**

---

# 17. NHIỆM VỤ NGƯỜI 4

## 17.1. Canonical Ticker Master

Reconcile:

```text
49 stocks
FRT
APH
HDB
```

Tạo:

```text
ticker
available_start
available_end
price_status
source
```

Nếu có metadata ngoài:

```text
exchange
listing_date
delisting_date
```

thì bổ sung.

---

## 17.2. Corporate Actions Research

Do Alpha không có corporate actions, Người 4 chịu trách nhiệm tìm external sources cho:

```text
cash dividend
stock dividend
bonus share
rights issue
split
reverse split
ex-date
```

### Scope ưu tiên

Không cần làm ngay cả 1.921 stocks.

Ưu tiên:

```text
49 core stocks
```

đặc biệt:

```text
103 detected transition events
```

Flow:

```text
transition event
      ↓
external corporate-action search
      ↓
official event found?
   /             \
 yes              no
 ↓                 ↓
verify factor    empirical fallback
 ↓                 ↓
final adjustment record
```

---

## 17.3. Adjustment Reconciliation

Mỗi transition event:

```text
ticker
date

event_type
official_factor
empirical_factor

final_factor

status
source
```

Status:

```text
verified_official
empirical_fallback
unresolved
```

---

## 17.4. QC 49 Core Stocks

Check:

```text
duplicate date
negative price
negative volume
zero volume
zero value

OHLC violation

extreme returns
price discontinuity

missing trading dates
invalid adjustment
```

---

## 17.5. QC 1.921 Raw Stocks

Không cần immediately adjust toàn bộ.

Tạo flags:

```text
sufficient_history
sufficient_liquidity
missingness_ok
extreme_return_flag
transition_flag
```

Mục tiêu:

> xác định các stocks đủ sạch để dùng cho broader-universe robustness.

---

## 17.6. Historical VN30 Universe

Giữ:

```text
date
ticker
eligible
index_member
weight
```

Không sử dụng current VN30 list để backtest ngược lịch sử.

---

## 17.7. Broader Dynamic Universe

Từ 1.921 raw stocks:

```text
1,921
   ↓
coverage filter
   ↓
liquidity filter
   ↓
history filter
   ↓
data-quality filter
   ↓
point-in-time eligibility
   ↓
broader research universe
```

Candidate rules:

```text
minimum 252 trading days
minimum rolling liquidity
minimum coverage
active trading
```

Threshold cụ thể sẽ được quyết định ở experiment design.

Không dùng future information.

---

## 17.8. Rebuild Market Breadth

Sau khi Core price data freeze:

```text
advance_decline_ratio
pct_positive
pct_above_ma20
pct_above_ma50
pct_above_ma200
```

Tính trên:

```text
eligible universe at date t
```

---

## 17.9. Rebuild Cross-Sectional Features

```text
mean_stock_return
median_stock_return
cross_sectional_std
cross_sectional_skew
avg_pairwise_corr_20d
```

Không dùng file derived cũ sau khi price fixed thay đổi.

---

## 17.10. Integration

Người 4 là owner duy nhất của final merged research datasets.

Không để mỗi người tự merge một bản riêng.

---

# 18. DELIVERABLE NGƯỜI 4

```text
data/processed/
├── stock_daily_core_clean.parquet
├── stock_daily_expanded_qc.parquet
├── universe_vn30_daily.parquet
├── universe_dynamic_daily.parquet
├── market_breadth.parquet
└── cross_sectional.parquet

data/research/
├── research_panel_core.parquet
└── research_panel_expanded.parquet

qc/
├── final_market_qc.json
├── transition_reconciliation.csv
└── data_issue_log.csv

docs/
├── DATA_DICTIONARY.md
└── DATA_LINEAGE.md
```

## Definition of Done — Người 4

- [ ] Canonical ticker master
- [ ] 103 transition events reviewed
- [ ] Official CA search cho Core stocks
- [ ] Core adjustment reconciliation
- [ ] Core stock QC
- [ ] 1.921-stock quality flags
- [ ] Historical VN30 universe
- [ ] Dynamic-universe construction
- [ ] Breadth rebuilt
- [ ] Cross-sectional rebuilt
- [ ] Final data integration
- [ ] Data dictionary
- [ ] Data lineage
- [ ] DATA v1.0 freeze

---

# 19. MỨC ĐỘ ĐỘC LẬP

## Khoa

Làm độc lập:

```text
Alpha OHLCV acquisition
inventory
manifest
raw snapshot
```

## Người 2

Làm độc lập:

```text
fundamental source discovery
financial statements
valuation
PIT
```

## Người 3

Làm độc lập:

```text
macro
foreign flow
rates
FX
external market
```

## Người 4

Bắt đầu độc lập bằng:

```text
current inventory QC
103 transition-event review
corporate-action search
universe logic
QC framework
```

Sau đó mới nhận data mới từ Khoa / Người 2 / Người 3 để integration.

---

# 20. CORE VS EXTENSION

Không để project phụ thuộc vào việc mọi extension đều thành công.

# Core Research

Bắt buộc hoàn thiện:

```text
49 Core Stocks
+
Adjusted OHLCV
+
Historical VN30 Universe
+
VNINDEX / VN30
+
Breadth
+
Dispersion
+
Average Correlation
+
Overnight Rate
+
USD/VND
+
Global Market Features
```

Core này đủ để chạy:

```text
Technical Features
Liquidity Features
Risk Features
GMM
Global ML
Regime-Aware ML
SHAP
Top-K Portfolio
Walk-Forward Backtest
Transaction Cost
```

---

# 21. EXTENSION 1 — BROADER UNIVERSE

Nguồn:

```text
1.921 stock OHLCV
```

Mục tiêu:

```text
Dynamic Liquid Vietnam Universe
```

Dùng để test:

> Model có generalize ngoài VN30 hay không?

Không nhất thiết dùng toàn bộ 1.921 mã.

---

# 22. EXTENSION 2 — FUNDAMENTAL

Chỉ đưa vào nếu:

```text
announcement_date
```

hoặc availability timestamp đủ tin cậy.

Nếu không:

```text
Fundamental = Reported Limitation / Optional Analysis
```

---

# 23. EXTENSION 3 — FOREIGN FLOW / MACRO

Nếu thu được:

```text
Foreign Flow
Yield Curve
CPI
PMI
Credit Growth
```

thì thêm vào robustness / advanced regime.

Nếu không:

Core Research vẫn phải chạy được.

---

# 24. KHÔNG MODEL MÁY MÓC CẢ 1.921 STOCKS

1.921 stocks là:

```text
Raw Data Lake
```

không phải:

```text
Final Modeling Universe
```

Flow:

```text
1,921 raw stocks
        ↓
coverage
        ↓
history
        ↓
liquidity
        ↓
data quality
        ↓
point-in-time eligibility
        ↓
research universe
```

---

# 25. CẢNH BÁO VỚI 1.921 STOCKS

Do không có corporate actions chính thức:

Raw series có thể chứa fake return do:

```text
stock dividend
rights issue
split
bonus shares
```

Vì vậy:

## Tier 1

```text
49 Core Stocks
```

- adjustment tốt hơn
- main experiment

## Tier 2

```text
Broader Raw Universe
```

- robustness extension
- chỉ sử dụng sau quality / transition filtering

---

# 26. FOLDER ARCHITECTURE

```text
project/
│
├── data/
│   │
│   ├── raw_alpha/
│   │   ├── stock_daily/
│   │   ├── stock_master_alpha.parquet
│   │   └── _MANIFEST.json
│   │
│   ├── raw_external/
│   │   ├── fundamentals/
│   │   ├── foreign_flow/
│   │   ├── macro/
│   │   ├── rates/
│   │   ├── fx/
│   │   ├── commodity/
│   │   └── corporate_actions/
│   │
│   ├── cleaned/
│   │
│   ├── processed/
│   │
│   ├── research/
│   │
│   └── snapshots/
│
├── qc/
├── docs/
├── notebooks/
├── src/
└── outputs/
```

---

# 27. DATA CONTRACT

## Date

```text
YYYY-MM-DD
```

## Ticker

```text
UPPERCASE
canonical ticker
no trailing spaces
```

## Missing

```text
NaN = missing
0 != missing
```

## Price Status

```text
raw_unadjusted
empirical_adjusted
official_adjusted
```

## Source

Mỗi dataset phải lưu:

```text
source
downloaded_at
dataset_version
schema_version
```

---

# 28. RAW DATA RULES

Raw:

- immutable
- không overwrite
- không manual correction
- không drop bar
- không empirical-adjust trực tiếp
- lưu source
- lưu timestamp
- lưu manifest

Mọi correction nằm ở:

```text
cleaned/
processed/
```

---

# 29. DATA LINEAGE

Phải truy được:

```text
raw
↓
cleaned
↓
processed
↓
features
↓
model
↓
prediction
↓
portfolio
↓
metric
```

---

# 30. CROSS-REVIEW

| Owner | Reviewer |
|---|---|
| Khoa — Alpha Market Data | Người 4 |
| Người 2 — Fundamental | Người 4 |
| Người 3 — Macro / Flow | Khoa |
| Người 4 — QC / Integration | Khoa |

---

# 31. GATE PROCESS

# GATE 0 — Freeze Existing Data

```text
quant_research_data_v0
```

Tasks:

- freeze
- manifest
- metadata reconciliation

---

# GATE 1 — Parallel Work

## Khoa

```text
1.921 stock inventory
OHLCV crawl
manifest
```

## Người 2

```text
fundamental source audit
schema
PIT design
```

## Người 3

```text
macro audit
foreign-flow source search
rates / FX / external
```

## Người 4

```text
core QC
transition-event review
corporate-action search
universe framework
```

---

# GATE 2 — Processing

## Khoa

```text
finish Alpha snapshot
resolve failed queries
```

## Người 2

```text
fundamental PIT
valuation
```

## Người 3

```text
macro PIT
foreign flow
external features
```

## Người 4

```text
adjustment reconciliation
dynamic universe
breadth
cross-sectional
```

---

# GATE 3 — Final Integration

Người 4:

```text
Market
+
Universe
+
Fundamental if valid
+
Macro
+
Flow if available
=
Research Dataset
```

Full-team QC.

Nếu pass:

```text
DATA v1.0
```

---

# GATE 4 — EXPERIMENT READY

Sau DATA v1.0 mới bắt đầu:

```text
Feature Engineering
Targets
GMM
HMM extension
Global ML
Regime-Aware ML
SHAP
Portfolio
Walk-Forward
Robustness
```

---

# 32. FINAL DELIVERABLES

## Core

```text
stock_daily_core_clean.parquet
universe_vn30_daily.parquet
market_breadth.parquet
cross_sectional.parquet
market_features.parquet
research_panel_core.parquet
```

## Expanded

```text
stock_daily_expanded_qc.parquet
universe_dynamic_daily.parquet
research_panel_expanded.parquet
```

## Optional

```text
fundamental_pit.parquet
valuation_pit.parquet
foreign_flow.parquet
macro_pit.parquet
```

## Documentation

```text
DATA_DICTIONARY.md
DATA_LINEAGE.md
FINAL_QC_REPORT.json
DATA_ISSUES.csv
```

---

# 33. ƯU TIÊN THEO THỜI GIAN

## Priority 1

```text
49 Core Stock Correctness
Historical Universe
Breadth Rebuild
Cross-Sectional Rebuild
Final QC
```

## Priority 2

```text
1.921 OHLCV Expansion
Dynamic Universe
```

## Priority 3

```text
Fundamental
Foreign Flow
Richer Macro
```

## Priority 4

```text
Order Book
Bid-Ask
Proprietary Flow
```

Priority 4 không bắt buộc cho project hiện tại.

---

# 34. TÓM TẮT PHÂN CÔNG CUỐI

| Thành viên | Vai trò | Output chính |
|---|---|---|
| **Khoa — Leader** | Alpha Market Data | 1.921-stock OHLCV + inventory + manifest |
| **Người 2** | Fundamental / Valuation | fundamental PIT + shares + valuation nếu tìm được |
| **Người 3** | Macro / Flow / External | macro PIT + foreign flow + market-state data |
| **Người 4** | QC / Corporate Actions / Universe / Integration | clean prices + universe + breadth + final research panel |

---

# 35. NGUYÊN TẮC CUỐI

## Khoa

> Sở hữu **Alpha raw market data**.

## Người 2

> Sở hữu **fundamental / valuation pipeline**.

## Người 3

> Sở hữu **macro / flow / external-market pipeline**.

## Người 4

> Sở hữu **data quality, historical universe và final integration**.

Cả bốn workstream chạy song song tối đa.

Project không được phụ thuộc vào việc Fundamental hoặc Foreign Flow bắt buộc phải thu thập thành công.

Core phải tự đứng vững với:

```text
Market Data
+
Universe
+
Breadth
+
Cross-Sectional State
+
Rates
+
FX
```

sau đó mới thêm các extension nếu dữ liệu cho phép.
