# BÁO CÁO QC SƠ BỘ DỮ LIỆU THỊ TRƯỜNG

**Project:** Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market  
**Phiên bản:** Preliminary QC Report 1  
**Thời điểm sinh báo cáo:** 2026-10-15 22:16:28  
**Phạm vi:** 49 mã cổ phiếu core, dữ liệu daily trong khoảng 2018-01-01 đến 2024-12-31

---

## 1. Mục tiêu và phạm vi

Báo cáo này tổng hợp kết quả chạy hiện tại của QC pipeline sau khi pipeline được cấu hình lại để:

- đọc raw data từ `data/raw/`;
- ghi dữ liệu processed vào `data/processed/`;
- ghi các báo cáo QC vào `src/qc/`.

Pipeline kiểm tra coverage, missing dates theo trading calendar, giá trị âm, tính nhất quán OHLC, extreme returns và zero-volume. Pipeline cũng đối chiếu transition events với empirical fixes và rebuild các derived datasets.

Đây là **preliminary QC**, chưa phải chứng nhận dữ liệu đã sẵn sàng cho modeling hoặc official backtest.

---

## 2. Nguồn dữ liệu và artifacts

### Raw inputs

- `data/raw/01_stock_vn30/` — 49 file stock daily adjusted.
- `data/raw/01_stock_vn30_orig_unadjusted/` — 49 file unadjusted để audit.
- `data/raw/02_index_vn/vnindex.parquet` — trading calendar tham chiếu.
- `data/raw/06_universe/weight_vn30.parquet` — nguồn universe được pipeline chọn hiện tại.
- `data/raw/_transition_events.parquet` — 103 transition events.
- `data/raw/_transition_fixes.csv` — 102 empirical fixes.
- `data/raw/_MANIFEST.json` và `data/raw/_README.md` — metadata và giới hạn của data package.

### QC outputs

- `src/qc/final_market_qc.json`
- `src/qc/data_issue_log.csv`
- `src/qc/transition_reconciliation.csv`

### Processed outputs

- `data/processed/stock_daily_core_clean.parquet`
- `data/processed/market_breadth.parquet`
- `data/processed/cross_sectional.parquet`
- `data/processed/ticker_master.parquet`
- `data/processed/universe_vn30_daily.parquet`

---

## 3. Tóm tắt kết quả

| Hạng mục | Kết quả hiện tại | Đánh giá |
|---|---:|---|
| Số mã được audit | 49/49 | Đạt coverage |
| Khoảng ngày của dữ liệu stock | 2018-01-01 đến 2024-12-31 | Phù hợp scope MVP |
| Transition events | 103 | Có trong raw event file |
| Empirical fixes | 102 | Chưa khớp hoàn toàn với events |
| Ticker có missing dates | 29/49 | Cần phân loại nguyên nhân |
| Missing dates được QC ghi nhận | 102 | Có thể bao gồm transition bars |
| Giá trị âm | 0 | Không phát hiện |
| Vi phạm OHLC | 0 | Không phát hiện |
| Extreme returns `abs(return) > 15%` | 0 | Không phát hiện trong series được QC |
| Ticker có zero-volume flag | 49/49 | Cần điều tra |
| Tổng zero-volume rows | 6.008 | Có thể ảnh hưởng feature thanh khoản |

**Kết luận nhanh:** pipeline chạy thành công và các kiểm tra numeric/OHLC cơ bản đều đạt. Tuy nhiên, dữ liệu **chưa được freeze cho official modeling/backtest** vì còn một transition event chưa reconcile, missing dates chưa được phân loại đầy đủ, zero-volume flags xuất hiện trên toàn bộ 49 mã, và historical membership cần được xác minh.

---

## 4. Kết quả QC chi tiết

### 4.1. Coverage và schema

Pipeline audit đủ 49 ticker trong `CORE_49_TICKERS`. Các file stock hiện có schema OHLCV chính:

```text
datetime
open
high
low
close
volume
value
```

Pipeline chuẩn hóa alias cột, ngày và ticker; sắp xếp theo datetime; sau đó loại duplicate theo `datetime` trước khi tạo clean panel. QC report hiện tại **không ghi số duplicate trước khi loại**, vì vậy chưa thể dùng report này để kết luận raw files ban đầu không có duplicate.

### 4.2. Missing dates

`final_market_qc.json` ghi nhận:

- 102 missing dates;
- trên 29 ticker;
- theo trading calendar lấy từ `data/raw/02_index_vn/vnindex.parquet`;
- sau khi áp dụng `OFFICIAL_LISTING_DATES` cho các mã được cấu hình.

Các ticker có số missing dates cao nhất:

| Ticker | Missing dates |
|---|---:|
| BCM | 24 |
| SHB | 16 |
| GVR | 15 |
| ACB | 8 |
| VIB | 6 |
| TCH | 3 |
| BVH, DHG, EIB, POW, PVD, SAB, VHM | 2 mỗi mã |

`data_issue_log.csv` ghi các trường hợp này với issue:

```text
DROPPED_TRANSITION_BARS
```

Đây là nhãn hiện tại của pipeline, không phải bằng chứng rằng mọi missing date đều đã được xác minh là transition bar. Cần phân loại riêng:

```text
pre_listing
post_delisting
transition_bar
non_trading_or_suspended
unresolved
```

Các missing dates có thể ảnh hưởng đến return, rolling features, breadth và cross-sectional features.

### 4.3. Transition reconciliation

`transition_reconciliation.csv` có 103 rows:

| Status | Count |
|---|---:|
| `empirical_applied` | 102 |
| `missing_fix_in_csv` | 1 |
| `extra_fix_not_in_events` | 0 |

Event chưa có fix:

```text
ticker: GVR
datetime: 2018-03-21
status: missing_fix_in_csv
```

Transition reconciliation vì vậy chưa hoàn tất. Event này cần được:

1. xác minh lại từ raw và unadjusted series;
2. đối chiếu với corporate-action source nếu có;
3. bổ sung factor phù hợp; hoặc
4. ghi nhận rõ là unresolved và loại khỏi phạm vi Core Research.

README của data package cũng ghi rõ các factor hiện là empirical, với sai số ước tính khoảng 2-5% mỗi event. Chưa nên gọi adjusted series là corporate-action-corrected theo nghĩa chính thức.

### 4.4. Giá trị âm và OHLC consistency

QC không phát hiện:

- giá trị âm trong `open`, `high`, `low`, `close`, `volume`;
- `high < low`;
- `high` thấp hơn `open` hoặc `close`;
- `low` cao hơn `open` hoặc `close`.

Đây là kết quả tốt ở mức cấu trúc cơ bản. Tuy nhiên, report hiện tại chưa thay thế cho:

- kiểm tra null/inf độc lập;
- kiểm tra đơn vị và scale của `value`;
- kiểm tra duplicate trước deduplication;
- kiểm tra continuity sau adjustment;
- kiểm tra tính hợp lý kinh tế của volume.

### 4.5. Extreme returns

QC không ghi nhận extreme return với ngưỡng:

```text
abs(close.pct_change()) > 0.15
```

Kết quả này chỉ áp dụng cho series sau các bước chuẩn hóa và các dòng transition đã không còn trong input adjusted series. Không nên diễn giải thành “raw data không có price discontinuity”. Transition reconciliation vẫn cần được xử lý riêng.

### 4.6. Zero-volume

QC gắn cờ zero volume cho:

- 49/49 ticker;
- tổng cộng 6.008 rows.

Một số ticker có 193 zero-volume rows, trong khi các ticker khác có số lượng thấp hơn. Nguyên nhân có thể là:

- ngày trước listing;
- ngày suspended hoặc không giao dịch;
- cách source biểu diễn volume;
- source artifact;
- valid zero-volume observation.

Không nên tự động drop toàn bộ các dòng này. Zero volume có thể làm sai các feature liquidity, turnover, Amihud illiquidity và các bộ lọc universe. Cần tạo bảng phân loại trước khi dùng volume-sensitive features.

### 4.7. Derived datasets

Pipeline đã rebuild các output sau từ clean core data:

- `market_breadth.parquet`;
- `cross_sectional.parquet`;
- `ticker_master.parquet`;
- `universe_vn30_daily.parquet`.

Market breadth dùng các rolling windows 20, 50 và 200 ngày. Cross-sectional features dùng return theo ticker và average pairwise correlation trong cửa sổ 20 ngày. Cần kiểm tra downstream impact của missing dates và số lượng ticker hợp lệ theo từng ngày trước khi modeling.

---

## 5. Các giới hạn còn tồn tại

### 5.1. Historical VN30 universe chưa được xác nhận đầy đủ

`build_historical_vn30_universe()` lấy file đầu tiên trong `data/raw/06_universe/`. Với input hiện tại, đó là `weight_vn30.parquet`. Hàm sau đó gán:

```text
is_vn30_member = True
```

cho toàn bộ rows được đọc. Vì vậy, output hiện tại chưa đủ để khẳng định membership point-in-time chính xác cho historical backtest.

Đây là rủi ro survivorship bias cần xử lý trước khi dùng universe cho nghiên cứu chính thức.

### 5.2. Sector mapping là metadata hardcoded

`build_canonical_ticker_master()` dùng sector mapping hardcoded cho core tickers và thêm một số Tier 2 tickers. Mapping chưa có effective dates hoặc nguồn lịch sử, nên chỉ phù hợp cho MVP metadata hiện tại.

### 5.3. Phân biệt raw report và generated report

Các số liệu trong báo cáo này chỉ lấy từ run ngày 2026-10-15 của:

```text
src/qc/final_market_qc.json
src/qc/data_issue_log.csv
src/qc/transition_reconciliation.csv
```

Không cộng gộp với các QC artifacts cũ ở vị trí khác hoặc với report trước khi đổi input/output path.

---

## 6. Đánh giá trạng thái

### Đã đạt ở mức sơ bộ

- Đủ 49 mã core để audit.
- Có adjusted và unadjusted series để truy vết.
- Pipeline chạy thành công từ đúng `data/raw/`.
- Processed outputs được ghi vào đúng `data/processed/`.
- QC outputs được ghi vào đúng `src/qc/`.
- Không phát hiện giá trị âm.
- Không phát hiện OHLC violations.
- Không phát hiện extreme returns theo ngưỡng hiện tại.
- Đã tạo transition reconciliation artifact.

### Chưa đạt để freeze Core Data

- Event `GVR 2018-03-21` chưa có empirical fix.
- 102 missing dates chưa được phân loại nguyên nhân đầy đủ.
- 6.008 zero-volume rows chưa được phân loại.
- Duplicate dates trước deduplication chưa được log.
- Historical VN30 membership chưa được xác minh theo effective dates.
- Empirical adjustment factors chưa được xác nhận bằng nguồn corporate-action chính thức.
- Chưa có kiểm tra downstream đầy đủ cho rolling features và liquidity features.

**Trạng thái đề xuất:**

```text
PRELIMINARY_QC_PASS_WITH_BLOCKERS
```

---

## 7. Việc cần làm tiếp theo

### Priority 1 — Đóng blocker dữ liệu core

- [ ] Reconcile event `GVR 2018-03-21`.
- [ ] Phân loại 102 missing dates.
- [ ] Phân loại 6.008 zero-volume rows.
- [ ] Log duplicate dates trước khi deduplicate.
- [ ] Bổ sung null/inf và schema checks vào QC report.

### Priority 2 — Xác nhận historical universe

- [ ] Kiểm tra schema và coverage của historical VN30 source.
- [ ] Không gán `is_vn30_member=True` cho toàn bộ rows nếu source không phải membership table.
- [ ] Xây daily eligibility theo effective dates.
- [ ] Kiểm tra listing start/end cho từng ticker.

### Priority 3 — Kiểm tra derived data

- [ ] Kiểm tra số lượng ticker hợp lệ trong breadth denominator.
- [ ] Kiểm tra rolling nulls ở MA20/MA50/MA200 và correlation 20 ngày.
- [ ] Kiểm tra feature stability quanh các missing transition dates.
- [ ] Đánh giá tác động của zero volume lên liquidity features.

### Priority 4 — Chuẩn bị modeling

Chỉ sau khi các blocker được xử lý mới thực hiện:

- feature engineering;
- target construction;
- train-only scaling và regime fit;
- walk-forward baseline;
- transaction-cost backtest.

---

## 8. Kết luận

Dữ liệu hiện tại **đủ tốt cho tiếp tục data engineering và exploratory analysis**, nhưng chưa đủ để gọi là research-ready hoặc freeze cho official experiments.

Kết quả tích cực là 49 ticker đã được audit và không phát hiện lỗi âm, lỗi OHLC hoặc extreme returns theo các rule hiện tại. Các rủi ro chính vẫn là:

- một transition event chưa được reconcile;
- 102 missing dates chưa được phân loại đầy đủ;
- 6.008 zero-volume rows trên toàn bộ 49 ticker;
- historical universe chưa được xác minh point-in-time;
- adjustment factors vẫn là empirical.

```text
Core data available for further QC,
but not yet frozen for official experiments.
```
