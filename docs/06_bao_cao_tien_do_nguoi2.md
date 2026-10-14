# BÁO CÁO TIẾN ĐỘ — NGƯỜI 2 (Fundamental / Shares / Valuation Lead)

- **Dự án:** Regime-Aware Explainable ML for Stock Selection & Portfolio Construction — Vietnamese Stock Market
- **Người báo cáo:** Người 2
- **Gửi:** Nhóm trưởng
- **Ngày báo cáo:** 14/10/2026
- **Kế hoạch tham chiếu:** [01_development_plan.md](01_development_plan.md), [02_team_assignments.md](02_team_assignments.md)

> Mọi con số trong báo cáo được lấy từ lần chạy kiểm tra trực tiếp trên dữ liệu và code hiện có trong repo ngày 14/10/2026, không ước lượng.

---

## 1. TÓM TẮT NHANH

| Hạng mục | Trạng thái |
|---|---|
| Tiến độ tổng (theo 9 phase của kế hoạch) | **~55%** — xong Phase 0, 1, 2, 3, 5; Phase 4 xong một phần; Phase 6, 7, 8 chưa xong |
| Raw BCTC đã thu thập | **145/147 file** (49 mã × 3 bảng), tỷ lệ thành công **98,6%** |
| Dữ liệu đã chuẩn hóa | 3 bảng quý, 2016Q4 → 2024Q4, **48 mã** |
| Bảng fundamental + feature | `data/features/fundamental_features.parquet` — **1.584 dòng × 86 cột** |
| Kiểm tra Point-in-Time | **0 vi phạm** (`available_date > period_end` cho 100% dòng) |
| Kiểm tra cân đối kế toán | **99,03%** dòng đạt (sai lệch < 1%) — chỉ tính được trên 1.028 dòng khối doanh nghiệp |
| Unit test | 3/3 pass (mới phủ `io_utils`) |
| Bị chặn bởi | Universe + sector mapping thật, giá **chưa điều chỉnh**, lịch giao dịch VNINDEX từ **Khoa** |

---

## 2. CHI TIẾT CÔNG VIỆC ĐÃ HOÀN THÀNH

### Phase 0 — Setup & khung dự án ✅
- Tạo môi trường `.venv`, file dependency [requirements-fundamental.txt](../requirements-fundamental.txt).
- Tạo module `src/fundamental/` gồm:
  - [config.py](../src/fundamental/config.py) — load [fundamental.yaml](../config/fundamental.yaml) (đường dẫn, lag rules).
  - [io_utils.py](../src/fundamental/io_utils.py) — đọc/ghi parquet, tính SHA256, ghi manifest, `safe_write_raw` (chặn ghi đè raw).
- Test [test_io_utils.py](../tests/fundamental/test_io_utils.py): **3 passed**.

### Phase 1 — Đánh giá & chọn nguồn dữ liệu ✅
Đã thử nghiệm thực tế 5 nguồn (các script `scripts/explore_*.py`):

| Nguồn | Kết quả | Lý do |
|---|---|---|
| `vnstock` (VCI/TCBS/SSI) | ❌ Loại | API bị Cloudflare chặn (403/401); `vnstock3` lỗi cài đặt do thiếu gói `vnai` |
| Simplize / Fireant | ❌ Loại | Cần Bearer token (401) hoặc endpoint đã đổi (404) |
| **CafeF (Playwright)** | ✅ **Chốt làm nguồn chính** | Lịch sử sâu (từ ~2006), đủ 3 bảng, truy cập công khai |

- Tài liệu: [03_fundamental_source_audit.md](03_fundamental_source_audit.md).
- Kết luận về ngày công bố: CafeF **không cung cấp ngày công bố thực tế** → dùng **regulatory lag** (quý +45 ngày, năm +90 ngày) — phương án bảo thủ, đảm bảo không look-ahead.

### Phase 2 — Thu thập dữ liệu thô ✅
- [crawler.py](../src/fundamental/crawler.py) — class `CafeFCrawler` (Playwright + BeautifulSoup): tự click "Xem dữ liệu trước" để lùi lịch sử, chờ AJAX, loại cột trùng do phân trang.
- [s01_crawl_raw.py](../scripts/s01_crawl_raw.py) — chạy 49 mã, **idempotent** (bỏ qua file đã có), ghi `data/raw/_MANIFEST.json` (ticker, statement, status, row_count, source, downloaded_at, sha256).
- **Kết quả thực tế (đọc từ manifest):**

| Trạng thái | Số file |
|---|---|
| success | **145** |
| empty | 1 — BVH / CashFlow (CafeF không có dữ liệu) |
| error | 1 — KDH / CashFlow (Timeout 30s khi click) |

  - BalanceSheet: 49/49 · IncomeStatement: 49/49 · CashFlow: 47/49.

### Phase 3 — Chuẩn hóa ✅
- [fundamental_column_map.yaml](../config/fundamental_column_map.yaml) — map chỉ tiêu tiếng Việt CafeF → tên chuẩn tiếng Anh (bản nháp đầy đủ: `fundamental_column_map_draft.yaml`).
- [processing.py](../src/fundamental/processing.py):
  - `parse_period_end()` — "Quý 1- 2024" → `2024-03-31`; "Năm 2023" → `2023-12-31`.
  - `clean_numeric_value()` — chuyển định dạng số CafeF (`14.093.297.397.476`) → float VND.
  - `standardize_dataframe()` — lọc/đổi tên chỉ tiêu, xoay bảng, gắn `available_date`.
- [s02_standardize.py](../scripts/s02_standardize.py) → 3 file trong `data/processed/`:

| File | Số dòng | Số mã | Số chỉ tiêu | Trùng khóa |
|---|---|---|---|---|
| `IncomeStatement_standardized.parquet` | 1.526 | 48 | 22 | 0 |
| `BalanceSheet_standardized.parquet` | 1.501 | 48 | 30 | 0 |
| `CashFlow_standardized.parquet` | 1.510 | 47 | 7 | 0 |

- Khoảng thời gian: **2016Q4 → 2024Q4** (lấy dư 2016Q4 để tính lag/YoY cho 2017).

### Phase 4 — Point-in-Time (một phần) 🟡
- ✅ 4.1 Quy tắc `available_date = period_end + lag` (lag đọc từ config, không hard-code).
- ✅ Kiểm tra: **0 dòng** vi phạm `available_date <= period_end`; 1.526/1.584 dòng có lag đúng 45 ngày.
- ⬜ 4.3 Chưa dời sang **ngày giao dịch kế tiếp** (cần lịch VNINDEX của Khoa).
- ⬜ 4.5 Chưa có test tự động `test_no_lookahead`.

### Phase 5 — Fundamental PIT + Shares ✅
- [features.py](../src/fundamental/features.py):
  - `calculate_ttm()` — tổng 4 quý cho 17 chỉ tiêu flow (revenue, net_income, CFO…), **chỉ tính khi đủ 4 quý liên tiếp** (kiểm tra khoảng cách 265–285 ngày), thiếu → NaN.
  - `calculate_ratios()` — ROE/ROA (TTM, mẫu số là bình quân kỳ hiện tại & 4 quý trước), gross margin, D/E, current ratio.
- [s03_calculate_features.py](../scripts/s03_calculate_features.py) — gộp 3 bảng, tính TTM, `shares_outstanding = share_capital / 10.000`.
- **Kết quả:** `data/features/fundamental_features.parquet` — **1.584 dòng × 86 cột, 48 mã, 0 trùng khóa, 0 giá trị inf.**

| Chỉ số | Số dòng có giá trị | Trung vị | Ghi chú |
|---|---|---|---|
| ROE_ttm | 822 | 11,0% | Trung bình 12,4% — hợp lý với VN30 |
| ROA_ttm | 823 | 5,9% | |
| shares_outstanding | 1.428 | ~1,01 tỷ CP | Min 77 triệu – Max 7,93 tỷ |

**Spot-check nhanh quý 4/2024 (đơn vị: tỷ VND):**

| Mã | Doanh thu thuần | LNST | Tổng tài sản | Nhận xét |
|---|---|---|---|---|
| FPT | 17.607,8 | 2.493,5 | 72.013,2 | Khớp quy mô công bố |
| HPG | 34.491,0 | 2.809,6 | 224.426,1 | Khớp quy mô công bố |
| VCB | 1.834,0 (sai) | NaN | NaN | ❌ Ngân hàng chưa map đúng (xem mục 3) |

> Mới so khớp quy mô; chưa đối chiếu chính thức với PDF BCTC gốc (≥ 10 cặp — Phase 8.2).

### Phase 8 — QC & Docs (đã có bản đầu) 🟡
- [s04_qc_fundamental.py](../scripts/s04_qc_fundamental.py) → [fundamental_qc.csv](../qc/fundamental_qc.csv): số kỳ, kỳ đầu/cuối, % missing của từng mã.
- [04_fundamental_data_dictionary.md](04_fundamental_data_dictionary.md) — từ điển cột + công thức + limitations.
- Đã sắp xếp lại thư mục `docs/` theo thứ tự đánh số 01→06.

---

## 3. VẤN ĐỀ PHÁT HIỆN KHI TỰ KIỂM TRA (cần xử lý)

| # | Vấn đề | Mức độ | Bằng chứng | Hướng xử lý |
|---|---|---|---|---|
| 1 | **Khối Ngân hàng / Bảo hiểm / Chứng khoán chưa được map đúng** (mẫu BCTC riêng) | 🔴 Cao | VCB Q4/2024: doanh thu 1.834 tỷ (sai), `total_equity` = 1.886.441 tỷ (thực chất là tổng nguồn vốn), `total_assets` NaN. `net_income` thiếu 34,9%, `total_assets` thiếu 35% | Bổ sung map riêng `statement_type = bank / securities / insurance` |
| 2 | `debt_to_equity` có outlier cực lớn (max ≈ 1,06e9) | 🔴 Cao | Hệ quả của lỗi #1 | Tự hết khi sửa #1; thêm `safe_div` (mẫu ≤ 0 → NaN) |
| 3 | **58 dòng có `available_date` sai** (lag 135 → 2.692 ngày thay vì 45) | 🟠 Trung bình | Mã BCM (29), BID (10), TPB (9), MBB (5), VPB (5). Nguyên nhân: sau khi outer-merge, `bfill().ffill()` lấy ngày của kỳ khác | Tính lại `available_date` trực tiếp từ `period_end` sau khi merge. Không gây look-ahead (ngày bị trễ hơn) nhưng làm sai dữ liệu |
| 4 | BVH bị loại khỏi bảng feature (thiếu CashFlow) | 🟠 Trung bình | 49 mã raw → 48 mã trong feature | Sửa logic merge để giữ mã thiếu 1 bảng (cột CF = NaN) |
| 5 | KDH / CashFlow lỗi timeout | 🟢 Thấp | Manifest `status=error` | Crawl lại riêng KDH |
| 6 | `fiscal_period` chưa đúng chuẩn `YYYYQn` | 🟢 Thấp | Đang lưu "Quý 4- 2016" | Chuyển đổi trong s02 |
| 7 | Chưa gán `statement_type` | 🟠 Trung bình | Không có cột trong output | Cần sector mapping thật từ Khoa |
| 8 | Test coverage thấp | 🟠 Trung bình | Chỉ 3 test cho `io_utils` | Viết test cho TTM, parse kỳ, PIT, cân đối kế toán |
| 9 | Code chưa được commit | 🟠 Trung bình | `git log` chỉ có 2 commit khởi tạo | Commit + push sau khi sửa #1–#4 |

---

## 4. PHỤ THUỘC — ĐANG CHỜ TỪ THÀNH VIÊN KHÁC

| Từ | Dữ liệu cần | Hiện trạng | Ảnh hưởng tới |
|---|---|---|---|
| **Khoa** | Danh sách 49 mã + sector mapping thật | `data/raw/universe/sector_mapping.parquet` đang là **placeholder** (`TICKER_1`, `TICKER_2`… — 30 dòng) | Gán `statement_type` (vấn đề #1, #7) |
| **Khoa** | Giá **chưa điều chỉnh** (unadjusted) 49 mã | Chưa có | **Toàn bộ Phase 6** (market cap, PE, PB, EV/EBITDA…) |
| **Khoa** | VNINDEX daily (lịch giao dịch) | Chưa xác nhận đúng file | Phase 4.3 (`next_trading_day`) |
| Người 4 | Corporate actions (nếu có) | Chưa có | Độ chính xác `shares_outstanding` |

> ⚠️ Theo nguyên tắc dự án, tôi **không tự tạo hay dùng dữ liệu giá/universe tạm** để chạy Phase 6. Cần nhóm trưởng nhắc Khoa hoặc xác nhận cho phép dùng file `data/raw/market/stock_daily.parquet` hiện có (cần kiểm tra file này là giá điều chỉnh hay chưa điều chỉnh).

---

## 5. KẾ HOẠCH TIẾP THEO

**Việc tự làm được ngay (không phụ thuộc ai):**
1. Sửa lỗi `available_date` (#3) và logic merge giữ BVH (#4).
2. Crawl lại KDH CashFlow (#5); chuẩn hóa `fiscal_period` → `YYYYQn` (#6).
3. Viết column map cho ngân hàng / chứng khoán / bảo hiểm (#1) — dựa trên tên chỉ tiêu thật trong raw CafeF.
4. Viết test: `calculate_ttm`, `parse_period_end`, `test_no_lookahead`, cân đối kế toán.
5. Spot-check ≥ 10 cặp (mã, quý) với BCTC gốc; ghi vào data dictionary.
6. Commit code lên git.

**Việc cần input của Khoa:**
7. Gán `statement_type` theo sector mapping thật.
8. Phase 4.3: dời `available_date` sang ngày giao dịch kế tiếp.
9. Phase 6: `valuation_pit.parquet` (as-of join theo `available_date` × giá unadjusted).
10. Phase 7–8: feature Growth/Value/Size, `run_all.py`, QC summary, bàn giao Người 4.

---

## 6. ĐỀ NGHỊ NHÓM TRƯỞNG HỖ TRỢ / QUYẾT ĐỊNH

1. **Nhắc Khoa** gửi universe + sector mapping thật, giá unadjusted và VNINDEX — đây là điểm nghẽn chính của Phase 6.
2. **Chốt phương án `available_date`:** đồng ý dùng regulatory lag (45/90 ngày) vì không có nguồn ngày công bố thực tế?
3. **Chốt BVH:** chấp nhận thiếu CashFlow (các chỉ số dòng tiền = NaN) hay tìm nguồn bổ sung?
4. **Chốt Core hay Optional:** đưa Fundamental vào core model sau khi sửa xong khối ngân hàng, hay để làm Optional Extension?
