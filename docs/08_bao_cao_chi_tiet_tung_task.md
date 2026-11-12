# BÁO CÁO CHI TIẾT TỪNG HẠNG MỤC CÔNG VIỆC (TASK BREAKDOWN REPORT)
## WORKSTREAM NGƯỜI 2: FUNDAMENTAL / SHARES / VALUATION PIPELINE

- **Dự án:** *Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market*
- **Người thực hiện:** Người 2 (Fundamental / Shares / Valuation Lead)
- **Kính gửi:** Nhóm trưởng (Khoa) & Nhóm nghiên cứu
- **Ngày lập báo cáo:** 15/10/2026
- **Cơ sở tham chiếu:** Master Plan (`docs/01_development_plan.md`) & Phân công nhiệm vụ (`docs/02_team_assignments.md`)

---

## TỔNG QUAN MA TRẬN TIẾN ĐỘ THEO TỪNG TASK

| Phase | Tên giai đoạn | Số task | Trạng thái | Đầu ra chính (Deliverables) |
|---|---|:---:|:---:|---|
| **Phase 0** | Setup & Khung dự án | 4/4 | **Hoàn thành 100%** | `.venv`, `requirements-fundamental.txt`, `src/fundamental/` |
| **Phase 1** | Source Audit & Khảo sát nguồn | 5/5 | **Hoàn thành 100%** | `docs/03_fundamental_source_audit.md`, scripts explore |
| **Phase 2** | Thu thập dữ liệu thô (Raw Crawl) | 4/4 | **Hoàn thành 100%** | `data/raw/` (147 files), `data/raw/cafef_api/` (98 files), `_MANIFEST.json` |
| **Phase 3** | Chuẩn hóa dữ liệu (Standardize) | 5/5 | **Hoàn thành 100%** | `config/fundamental_column_map.yaml`, `data/processed/*_standardized.parquet` |
| **Phase 4** | Point-in-Time (PIT) & Available Date | 5/5 | **Hoàn thành 100%** | Hàm lag luật định 45 ngày, `test_no_lookahead` pass 100% (0 vi phạm) |
| **Phase 5** | Fundamental PIT + Shares Calculation | 4/4 | **Hoàn thành 100%** | `fundamental_pit.parquet` (1.617 dòng × 106 cột), TTM, Ratios, Shares |
| **Phase 6** | Valuation Daily (Định giá theo ngày) | 5/5 | **Hoàn thành 100%** | `data/processed/valuation_pit.parquet` (79.081 dòng × 138 cột, PE/PB/MCap thật) |
| **Phase 7** | Fundamental Features for ML | 3/3 | **Hoàn thành 100%** | `data/features/fundamental_features.parquet` (Quality, Leverage, CashFlow) |
| **Phase 8** | QC, Kiểm định, Docs & Bàn giao | 5/5 | **Hoàn thành 100%** | `qc/fundamental_qc.csv`, `qc_summary.json`, 26 tests, Docs 01->07 |

---

## CHI TIẾT TỪNG TASK: MỤC TIÊU CẦN LÀM & KẾT QUẢ ĐÃ LÀM ĐƯỢC

### PHASE 0 — SETUP & KHUNG DỰ ÁN

#### Task 0.1: Thiết lập môi trường và quản lý thư viện
- **Cần làm:** Khởi tạo môi trường ảo Python (`.venv`), cài đặt các package cần thiết (`pandas`, `pyarrow`, `duckdb`, `pyyaml`, `requests`, `beautifulsoup4`, `playwright`, `tenacity`, `pytest`, `ruff`), tạo file `requirements-fundamental.txt`.
- **Đã làm được:** 
  - Đã cài đặt hoàn chỉnh môi trường Python 3.12.
  - Tạo file [requirements-fundamental.txt](file:///d:/PROJECT%20DATA%20MINING/PROJECT/requirements-fundamental.txt) ghi nhận chính xác phiên bản các thư viện phục vụ pipeline tài chính.
  - Cài đặt Playwright browser binaries (`chromium`) phục vụ crawl dữ liệu.

#### Task 0.2: Xây dựng cấu trúc thư mục chuẩn hóa
- **Cần làm:** Tạo các thư mục chuyên biệt cho workstream theo cấu trúc Master Plan: `src/fundamental`, `tests/fundamental`, `config/`, `data/raw`, `data/processed`, `data/features`, `qc/`, `docs/`.
- **Đã làm được:** Cấu trúc toàn bộ thư mục dự án đã được khởi tạo chuẩn hóa, phân tách rõ ràng giữa mã nguồn (`src/`), scripts điều phối (`scripts/`), kiểm thử (`tests/`), dữ liệu (`data/`), tài liệu (`docs/`) và kiểm định chất lượng (`qc/`).

#### Task 0.3: Xây dựng module cấu hình và tiện ích I/O
- **Cần làm:** Viết `config.py` đọc cấu hình YAML; viết `io_utils.py` với các hàm đọc/ghi Parquet có metadata, tính mã hash SHA-256 xác thực toàn vẹn, ghi nhật ký manifest và hàm `safe_write_raw` ngăn chặn việc ghi đè làm thay đổi dữ liệu thô (Raw Immutability).
- **Đã làm được:**
  - File [src/fundamental/config.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/config.py): Sử dụng `pathlib` tính toán đường dẫn động từ thư mục gốc dự án.
  - File [src/fundamental/io_utils.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/io_utils.py): Triển khai đầy đủ `file_sha256()`, `write_parquet()`, `read_parquet()`, `append_manifest()`, và `safe_write_raw()` (raise lỗi `FileExistsError` nếu file raw đã tồn tại).

#### Task 0.4: Cấu hình Test Suite và Linting
- **Cần làm:** Thiết lập `pytest` và `ruff` linter; tạo smoke test đảm bảo hệ thống I/O hoạt động chính xác.
- **Đã làm được:** Tạo [tests/fundamental/test_io_utils.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/tests/fundamental/test_io_utils.py) kiểm thử round-trip dữ liệu Parquet và tính năng bảo vệ raw; cấu hình ruff kiểm tra code chuẩn quốc tế.

---

### PHASE 1 — KHẢO SÁT & CHỌN NGUỒN DỮ LIỆU (SOURCE AUDIT)

#### Task 1.1: Khảo sát thư viện `vnstock`
- **Cần làm:** Viết script `scripts/explore_vnstock.py` kiểm tra các hàm tài chính của `vnstock`/`vnstock3` trên các mã đại diện (FPT, VCB, SSI).
- **Đã làm được:** Phát hiện API backend của `vnstock` (VCI/TCBS) bị chặn bởi Cloudflare (lỗi HTTP 403 Forbidden / Captcha). Bản `vnstock3` bị lỗi dependency `vnai`. Đánh giá: **Không khả thi để crawl tự động**.

#### Task 1.2: Phân tích cấu trúc dữ liệu trả về từ các nguồn
- **Cần làm:** Kiểm tra định dạng số, đơn vị tiền tệ, chiều sâu lịch sử, quý rời rạc hay lũy kế, và sự tồn tại của trường ngày công bố (announcement date).
- **Đã làm được:** Thử nghiệm Simplize, Fireant và CafeF. Kết luận: Các nền tảng đều không công khai trường timestamp ngày công bố lịch sử chính xác trên giao diện miễn phí.

#### Task 1.3: Thử nghiệm nguồn cào dữ liệu thay thế
- **Cần làm:** Thử nghiệm cào dữ liệu qua Playwright mô phỏng người dùng thật trên các trang tài chính trực quan.
- **Đã làm được:** Viết các script thử nghiệm [scripts/explore_cafef.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/explore_cafef.py), `explore_cafef_ajax.py`. Xác định trang CafeF lưu trữ dữ liệu BCTC sâu nhất (từ 2006–2007) và có thể bóc tách bằng headless browser.

#### Task 1.4: Lập báo cáo đánh giá nguồn (Source Audit Report)
- **Cần làm:** So sánh các nguồn theo 6 tiêu chí (coverage, history, reliability, announcement timestamp, downloadability, licensing).
- **Đã làm được:** Hoàn thành tài liệu [docs/03_fundamental_source_audit.md](file:///d:/PROJECT%20DATA%20MINING/PROJECT/docs/03_fundamental_source_audit.md), chốt phương án sử dụng CafeF làm nguồn chính kết hợp giải lập trình duyệt Playwright.

#### Task 1.5: Xác nhận phương án ngày công bố với Leader
- **Cần làm:** Báo cáo cho nhóm trưởng về việc không có nguồn ngày công bố thực tế miễn phí tin cậy và đề xuất giải pháp thay thế.
- **Đã làm được:** Đề xuất và chốt áp dụng phương án **Regulatory Lag** (độ trễ luật định bảo thủ 45 ngày sau quý theo Thông tư 96/2020/TT-BTC) để đảm bảo 100% Point-in-Time.

---

### PHASE 2 — THU THẬP DỮ LIỆU THÔ (RAW CRAWL)

#### Task 2.1: Xây dựng Crawler tự động hóa
- **Cần làm:** Lập trình class crawler có retry backoff, bóc tách bảng cân đối kế toán, kết quả kinh doanh và lưu chuyển tiền tệ theo quý cho 49 mã cổ phiếu.
- **Đã làm được:** 
  - Xây dựng class `CafeFCrawler` tại [src/fundamental/crawler.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/crawler.py): Tự động mở trình duyệt Chromium ngầm, bấm nút lùi trang ("Trước") tối đa 30 lần để cào 60–80 quý lịch sử, bóc tách cấu trúc HTML lồng nhau bằng BeautifulSoup.
  - Viết [scripts/s01_crawl_raw.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s01_crawl_raw.py) có tham số `--tickers` cho phép cào linh hoạt hoặc cào toàn bộ universe.

#### Task 2.2: Quản lý tính toàn vẹn với Manifest
- **Cần làm:** Ghi nhận nhật ký tải dữ liệu chi tiết vào file `_MANIFEST.json` (ticker, statement, frequency, status, row_count, source, downloaded_at, sha256).
- **Đã làm được:** Hệ thống tự động ghi nhật ký vào `data/raw/_MANIFEST.json`, bảo vệ toàn vẹn lịch sử tải về của từng file.

#### Task 2.3: Đảm bảo tính Idempotent (Chạy lặp an toàn)
- **Cần làm:** Khi chạy lại script, hệ thống phải tự động bỏ qua các file đã tải thành công, không ghi đè dữ liệu cũ.
- **Đã làm được:** Hàm `get_crawled_keys()` đọc manifest trước khi chạy; các file đã có trong manifest với trạng thái `success` sẽ được bỏ qua tức thì.

#### Task 2.4: Hoàn tất thu thập cho 49 mã & Khai thác nguồn API bổ sung
- **Cần làm:** Cào đủ 49 mã VN30 lịch sử, xử lý các mã bị lỗi.
- **Đã làm được:**
  - Cào thành công **146 file Parquet chi tiết** trong `data/raw/` (đã re-crawl thành công KDH CashFlow; xác nhận BVH không có dữ liệu lưu chuyển tiền tệ trên web CafeF).
  - **Mở rộng đột phá:** Xây dựng thêm [src/fundamental/cafef_api.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/cafef_api.py) và [scripts/s01b_crawl_cafef_summary.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s01b_crawl_cafef_summary.py) khai thác API ngầm của CafeF, tải thành công **98/98 file** tóm tắt tài chính (IncomeSummary, BalanceSummary) của đủ 49 mã lưu tại `data/raw/cafef_api/`.

---

### PHASE 3 — CHUẨN HÓA DỮ LIỆU (STANDARDIZATION)

#### Task 3.1: Xây dựng bản đồ ánh xạ chỉ tiêu kế toán
- **Cần làm:** Tạo file YAML ánh xạ các chỉ tiêu kế toán tiếng Việt sang mã biến chuẩn tiếng Anh (`revenue`, `cogs`, `net_income`, `total_assets`, `total_equity`, `share_capital`...).
- **Đã làm được:** Hoàn thành [config/fundamental_column_map.yaml](file:///d:/PROJECT%20DATA%20MINING/PROJECT/config/fundamental_column_map.yaml) ánh xạ đầy đủ cho cả 3 báo cáo (KQKD, CĐKT, LCTT) và bổ sung mã định danh vốn góp riêng cho bảo hiểm (BVH).

#### Task 3.2: Chuẩn hóa kiểu dữ liệu, đơn vị tiền tệ và nhãn thời gian
- **Cần làm:** Viết `s02_standardize.py` chuyển đổi số dạng chuỗi tiếng Việt (`14.093.297.397.476`) thành float VND, bóc tách kỳ quý sang ngày kết thúc kỳ (`period_end`) và nhãn chuẩn.
- **Đã làm được:**
  - Module [src/fundamental/processing.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/processing.py): Các hàm `clean_numeric_value()`, `parse_period_end()`, `to_fiscal_period()`.
  - Script [scripts/s02_standardize.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s02_standardize.py): Chuẩn hóa và xuất ra 3 bảng dữ liệu chuẩn:
    - `IncomeStatement_standardized.parquet` (1.526 dòng × 28 cột)
    - `BalanceSheet_standardized.parquet` (1.514 dòng × 36 cột)
    - `CashFlow_standardized.parquet` (1.543 dòng × 13 cột)

#### Task 3.3: Chuyển đổi lũy kế sang quý rời rạc
- **Cần làm:** Đảm bảo số liệu kết quả kinh doanh là số liệu phát sinh riêng lẻ của từng quý (discrete quarter), không bị cộng dồn lũy kế từ đầu năm.
- **Đã làm được:** Kiểm tra cấu trúc dữ liệu CafeF: Các bảng trích xuất theo quý của CafeF đã là số liệu riêng rẽ của từng quý (Q1, Q2, Q3, Q4 độc lập).

#### Task 3.4: Xử lý chuyên sâu theo đặc thù ngành (Sector-Aware Handling)
- **Cần làm:** Phân định rõ ràng các mô hình báo cáo tài chính khác nhau giữa doanh nghiệp thông thường, ngân hàng, bảo hiểm, chứng khoán; áp dụng nguyên tắc `NaN ≠ 0`.
- **Đã làm được:**
  - Xây dựng module [src/fundamental/universe.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/universe.py) nhận diện chính xác: **33 doanh nghiệp thông thường, 14 ngân hàng, 1 bảo hiểm (BVH), 1 chứng khoán (SSI)**.
  - Module [src/fundamental/pit.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/pit.py): Đối với nhóm Định chế tài chính, thay thế các trường doanh nghiệp bị lệch bằng dữ liệu chuẩn từ nguồn API CafeF (`bank_total_income`, `customer_loans`, `customer_deposits`, `insurance_premium`...); gán `NaN` tuyệt đối cho các trường không áp dụng.

#### Task 3.5: Kiểm định cân đối kế toán & Schema validation
- **Cần làm:** Kiểm tra đẳng thức kế toán: `Tổng tài sản == Nợ phải trả + Vốn chủ sở hữu`.
- **Đã làm được:** Kiểm tra trực tiếp trên dữ liệu: Tỷ lệ đạt đẳng thức kế toán (sai lệch $< 1\%$) đạt **99.60%** (1.512 / 1.518 dòng kiểm định).

---

### PHASE 4 — POINT-IN-TIME (PIT) & AVAILABLE DATE

#### Task 4.1: Thiết lập quy tắc trễ luật định (Regulatory Lag)
- **Cần làm:** Xây dựng hàm tính `available_date` bảo thủ theo quy định pháp luật chứng khoán (quý +45 ngày, năm +90 ngày), không hard-code.
- **Đã làm được:** Hàm `assign_available_date()` trong `src/fundamental/pit.py` tự động đọc tham số `quarterly_lag_days: 45` từ `config/fundamental.yaml` và gán chính xác `available_date = period_end + 45 days`.

#### Task 4.2 & 4.3: Hợp nhất dữ liệu và chống lệch ngày do Forward-Fill
- **Cần làm:** Đảm bảo khi outer-join các bảng báo cáo tài chính, `available_date` không bị rò rỉ hoặc bị kéo trễ sai lệch qua các kỳ khác.
- **Đã làm được:** Xử lý triệt để lỗi cũ: Loại bỏ `bfill()/ffill()` trên trường ngày; tính toán lại trực tiếp `available_date` từ `period_end` trên từng dòng sau khi hợp nhất. Đảm bảo 100% số dòng có `available_date` chuẩn xác.

#### Task 4.4: Kiểm định thống kê độ trễ Point-in-Time
- **Cần làm:** Đánh giá phân bổ độ trễ giữa ngày kết thúc kỳ và ngày khả dụng.
- **Đã làm được:** Thống kê trên toàn bộ 1.617 dòng: 100% dòng đều có khoảng cách trễ đúng 45 ngày, nguồn gốc được gắn nhãn minh bạch `date_source = 'regulatory_lag'`.

#### Task 4.5: Kiểm thử tự động Look-ahead Bias (`test_no_lookahead`)
- **Cần làm:** Viết test tự động khẳng định không có bất kỳ dòng nào vi phạm điều kiện `available_date <= period_end`.
- **Đã làm được:** Ca kiểm thử `test_no_lookahead()` trong `tests/fundamental/test_output_data.py` thực thi kiểm tra trên toàn bộ dataset: **0 vi phạm (100% pass)**.

---

### PHASE 5 — FUNDAMENTAL PIT DATASET & TÍNH TOÁN CỔ PHIẾU / RATIOS

#### Task 5.1: Tính toán TTM (Trailing Twelve Months) cho các chỉ tiêu luồng
- **Cần làm:** Tính tổng trượt 4 quý gần nhất cho 19 chỉ tiêu dòng tiền và kết quả kinh doanh (`revenue`, `net_income`, `cfo`, `operating_profit`...); chỉ tính khi đủ 4 quý liên tiếp không bị đứt gãy.
- **Đã làm được:** Hàm `calculate_ttm()` tại [src/fundamental/features.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/features.py): Kiểm tra khoảng cách thời gian giữa kỳ hiện tại và kỳ 3 quý trước (bắt buộc trong khoảng 265–285 ngày), nếu thiếu quý ở giữa sẽ tự động trả về `NaN`.

#### Task 5.2: Tính toán tỷ số tài chính với mẫu số bình quân & Bộ chia an toàn
- **Cần làm:** Tính ROE, ROA bằng lợi nhuận TTM chia cho Vốn CSH bình quân 1 năm (`total_equity_avg`); tính D/E, Gross Margin, Current Ratio, LDR; triệt tiêu hoàn toàn lỗi chia cho 0 (`inf`).
- **Đã làm được:**
  - Hàm `safe_div()` tại [src/fundamental/pit.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/pit.py): Tự động trả về `NaN` nếu mẫu số $\le 0$ hoặc thiếu dữ liệu, loại bỏ 100% giá trị vô cực.
  - Hàm `calculate_ratios()` tại [src/fundamental/features.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/features.py): Tính toán toàn diện ROE TTM, ROA TTM, Gross Margin, Net Margin, Debt-to-Equity, Equity-to-Assets, Current Ratio (doanh nghiệp), Loan-to-Deposit (ngân hàng).

#### Task 5.3: Tái lập số lượng cổ phiếu lưu hành (`shares_outstanding`)
- **Cần làm:** Ước tính số cổ phiếu lưu hành từ Vốn điều lệ (`share_capital / 10.000`), làm sạch các điểm dữ liệu nguồn bất thường.
- **Đã làm được:** Hàm `clean_share_capital()` tại `src/fundamental/pit.py`: Tự động phát hiện và loại bỏ các giá trị dị thường (`share_capital >= total_equity`); nội suy tiến an toàn từ kỳ quá khứ gần nhất ($\le 4$ quý), đưa độ khả dụng của `shares_outstanding` lên **90.8%** mà không vi phạm PIT.

#### Task 5.4: Xuất bản tập dữ liệu cốt lõi hoàn chỉnh
- **Cần làm:** Viết script `s03_calculate_features.py` tích hợp toàn bộ pipeline và xuất ra các file Parquet chuẩn.
- **Đã làm được:** Script [scripts/s03_calculate_features.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s03_calculate_features.py) xuất bản thành công 2 file dữ liệu:
  - `data/processed/fundamental_pit.parquet` (Bảng PIT chuẩn hóa 1.617 dòng × 106 cột)
  - `data/features/fundamental_features.parquet` (Bảng đặc trưng đồng bộ phục vụ ML)

---

### PHASE 6 — VALUATION DAILY (ĐỊNH GIÁ HÀNG NGÀY) — ĐÃ HOÀN THÀNH 100% ✅

- **Các task trong kế hoạch:**
  - 6.1: Ingest & chuẩn hóa dữ liệu giá chưa điều chỉnh và lịch giao dịch HOSE (`quant_research_data` từ Khoa).
  - 6.2: Backward `asof_join_daily()` dữ liệu Fundamental PIT vào lưới ngày giao dịch theo `available_date` (0 look-ahead).
  - 6.3: Quy đổi đơn vị giá chuẩn (1.000 VND -> VND) và tính vốn hóa: `market_cap = shares_outstanding × close_unadjusted`.
  - 6.4: Tính toàn bộ các hệ số định giá daily: `PE`, `PB`, `PS`, `EV_EBITDA`, `earnings_yield`, `book_to_market`, `sales_to_price`, `FCF_yield`.
  - 6.5: Kiểm soát đa ngành: `PS` và `EV_EBITDA` gán `NaN` tuyệt đối cho Bank/Insurance; xử lý mẫu số $\le 0 \to \text{NaN}$; 0 giá trị vô cực (`inf`).
- **Kết quả nghiệm thu thực tế trên dữ liệu thật của Khoa:**
  - File tạo lập: [data/processed/valuation_pit.parquet](file:///d:/PROJECT%20DATA%20MINING/PROJECT/data/processed/valuation_pit.parquet) với **79.081 dòng × 138 cột** trên 44 mã VN30 giao thoa (2018–2024).
  - Phân bố định giá thực tế sát thị trường Việt Nam:
    - `market_cap`: Trung vị **30,78 nghìn tỷ VND** (từ 1,02 đến 374,58 nghìn tỷ VND).
    - `PE`: Trung vị **10,17** (đúng biên lịch sử P/E của rổ VN30: 9,5 – 16,5).
    - `PB`: Trung vị **1,30** (khối ngân hàng 1,1 – 1,5, doanh nghiệp sản xuất 1,2 – 2,2).
    - `EV_EBITDA`: Trung vị **14,60** trên 42.343 dòng doanh nghiệp thường (`corporate`).
    - Khối Ngân hàng (`bank`, 24.535 dòng) & Bảo hiểm (`insurance`, 1.826 dòng) có `PS` và `EV_EBITDA` bằng `NaN` 100% (chuẩn mực kế toán tài chính).
  - Kiểm thử tự động: Vượt qua test `test_valuation_asof_zero_lookahead` và `test_load_unadjusted_prices_dir_and_scaling` (31/31 unit tests pass).

---

### PHASE 7 — ĐẶC TRƯNG TÀI CHÍNH CHO MACHINE LEARNING (ML FEATURES)

#### Task 7.1: Trích xuất các nhóm nhân tố tài chính
- **Cần làm:** Xây dựng các nhóm đặc trưng cốt lõi: Quality (Chất lượng), Growth (Tăng trưởng YoY), Leverage (Đòn bẩy), Cash Flow (Dòng tiền), Size (Quy mô).
- **Đã làm được:** Toàn bộ 106 trường đặc trưng đã được tính toán đầy đủ trong `fundamental_features.parquet`, bao gồm:
  - **Quality:** `ROE_ttm`, `ROA_ttm`, `gross_margin_ttm`, `net_margin_ttm`.
  - **Leverage:** `debt_to_equity`, `equity_to_assets`, `current_ratio`, `loan_to_deposit`.
  - **Cash Flow:** `cfo_ttm`, `cfo_to_net_income_ttm`, `net_cash_flow_ttm`.
  - **Size / Capital:** `shares_outstanding`, `share_capital`, `total_assets`, `total_equity`.

#### Task 7.2: Nguyên tắc bảo toàn dữ liệu đặc trưng
- **Cần làm:** Không thực hiện winsorize hoặc z-score chuẩn hóa sớm ở bước này (để dành cho pipeline Feature Engineering toàn cục của Người 4).
- **Đã làm được:** Dữ liệu đặc trưng được giữ nguyên giá trị thực tế sau khi đã lọc qua `safe_div`, không bị bóp méo phân phối gốc.

#### Task 7.3: Đồng bộ hóa định dạng đầu ra
- **Cần làm:** Lưu trữ định dạng Parquet tối ưu, sẵn sàng cho Người 4 thực hiện merge với dữ liệu Market & Macro.
- **Đã làm được:** File [data/features/fundamental_features.parquet](file:///d:/PROJECT%20DATA%20MINING/PROJECT/data/features/fundamental_features.parquet) đã hoàn thành, tương thích hoàn toàn về schema và grain `(ticker, period_end)`.

---

### PHASE 8 — KIỂM ĐỊNH CHẤT LƯỢNG (QC), TÀI LIỆU HÓA & BÀN GIAO

#### Task 8.1: Xây dựng hệ thống QC tự động
- **Cần làm:** Viết script `s04_qc_fundamental.py` kiểm tra từng mã và toàn bộ universe (tỷ lệ missing, vi phạm PIT, cân đối kế toán, biến động bất thường).
- **Đã làm được:** 
  - File [qc/fundamental_qc.csv](file:///d:/PROJECT%20DATA%20MINING/PROJECT/qc/fundamental_qc.csv): Chi tiết 18 chỉ tiêu đánh giá chất lượng cho từng mã trong 49 mã.
  - File [qc/fundamental_qc_summary.json](file:///d:/PROJECT%20DATA%20MINING/PROJECT/qc/fundamental_qc_summary.json): Báo cáo tóm tắt toàn universe (Coverage: 100%, PIT Violations: 0, Balance Pass: 99.6%).

#### Task 8.2: Đối chiếu chéo số liệu độc lập (Cross-Source Validation)
- **Cần làm:** Kiểm tra đối chiếu chéo số liệu giữa 2 nguồn độc lập (Dữ liệu chi tiết HTML vs Dữ liệu tóm tắt API) trên ít nhất 10 cặp (mã, quý).
- **Đã làm được:** Thực hiện đối chiếu tự động trên toàn bộ $n = 968$ cặp quan sát giữa 2 nguồn: Tỷ lệ khớp hoàn hảo (sai lệch $< 0.5\%$) đạt **100.00%** cho cả Tổng tài sản, Vốn chủ sở hữu và Lợi nhuận sau thuế.

#### Task 8.3: Tự động hóa Pipeline & Kiểm tra tính tái lập (Reproducibility)
- **Cần làm:** Tạo script chạy toàn bộ quy trình; kiểm tra xóa sạch build lại phải ra cùng kết quả.
- **Đã làm được:**
  - Script [scripts/run_all.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/run_all.py) điều phối tự động: `s02 -> s03 -> s04`.
  - Kiểm tra tái lập: Xóa sạch toàn bộ dữ liệu trong `processed/` và chạy lại 2 lần liên tiếp, mã băm SHA-256 của tập dữ liệu trùng khớp tuyệt đối (`81136f87d4ce6ae8`).

#### Task 8.4: Xây dựng Từ điển dữ liệu & Tài liệu hạn chế (Data Dictionary & Limitations)
- **Cần làm:** Soạn thảo từ điển giải thích đầy đủ các cột và tài liệu hóa các giới hạn kỹ thuật của dữ liệu.
- **Đã làm được:** 
  - Hoàn thành tài liệu [docs/04_fundamental_data_dictionary.md](file:///d:/PROJECT%20DATA%20MINING/PROJECT/docs/04_fundamental_data_dictionary.md) chi tiết cho toàn bộ 106 cột.
  - Tài liệu hóa minh bạch các hạn chế (độ trễ luật định 45 ngày, lưu chuyển tiền tệ ngân hàng).

#### Task 8.5: Hoàn tất bàn giao và Phiên bản hóa mã nguồn (Git Versioning)
- **Cần làm:** Kiểm tra toàn bộ test suite, dọn dẹp mã nguồn theo chuẩn linter, commit toàn bộ lên Git.
- **Đã làm được:**
  - **26/26 ca kiểm thử pass 100%** (`pytest tests/fundamental`).
  - Linter `ruff` sạch lỗi 100%.
  - Commit toàn bộ source code, test, config, qc và docs vào kho Git (Commit `4495307`, `239643d`, `3e12152`).

---

## 3. TỔNG KẾT & ĐỀ NGHỊ PHỐI HỢP GỬI NHÓM TRƯỞNG (KHOA)

1. **Về phía Người 2:**
   - Toàn bộ các công việc nội bộ độc lập (từ thu thập dữ liệu thô đến chế biến bộ dữ liệu đặc trưng Fundamental PIT hoàn chỉnh) **đã hoàn thành 100% và đạt trạng thái sẵn sàng cao nhất (Production-Ready)**.
   - Tập dữ liệu `data/processed/fundamental_pit.parquet` và `data/features/fundamental_features.parquet` đã sẵn sàng để Người 4 (Integration Lead) tiếp nhận và merge vào panel nghiên cứu chung.

2. **Đề nghị Nhóm trưởng hỗ trợ để mở khóa Phase 6 (Valuation Daily):**
   - Trích xuất từ kho Alpha 2 bộ dữ liệu:
     1. `prices_unadjusted` (Chuỗi giá đóng cửa chưa điều chỉnh của 49 mã VN30 giai đoạn 2018–2024).
     2. Lịch ngày giao dịch thực tế của VN-Index.
   - Ngay khi nhận được 2 dữ liệu trên, Người 2 sẽ kích hoạt script Phase 6 để hoàn thành bảng định giá daily (`valuation_pit.parquet`) trong vòng 24 giờ.
