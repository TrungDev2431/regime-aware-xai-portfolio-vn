# MASTER PLAN HOÀN CHỈNH — WORKSTREAM NGƯỜI 2: FUNDAMENTAL / SHARES / VALUATION PIT PIPELINE

> **Tài liệu Quy trình & Kế hoạch Thực thi Chuẩn hóa (Standard Operating Procedure & Detailed Execution Plan)**
> - **Dự án:** *Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market*
> - **Phụ trách Workstream:** **Người 2 — Fundamental / Shares / Valuation Lead**
> - **Người phối hợp:** **Khoa** (Team Leader / Alpha Market Data Lead) & **Người 4** (Data QC / Universe / Integration Lead)
> - **Tài liệu tham chiếu gốc:** `docs/01_development_plan.md` & `docs/02_team_assignments.md` (Mục 9–12, 20, 22, 26–35)
> - **Môi trường chuẩn:** Windows + PowerShell, Python 3.10+ (`.venv`), Parquet (`pyarrow`), `pytest`, `ruff`

---

## 0. RÀ SOÁT, ĐÁNH GIÁ & HIỆU CHỈNH KẾ HOẠCH (`01_development_plan.md` vs `02_team_assignments.md` vs Thực tế)

Qua rà soát toàn bộ tài liệu trong `docs/` (`01` đến `08`) và đối chiếu trực tiếp với mã nguồn thực tế trong `src/fundamental/` và `scripts/`, dưới đây là đánh giá tổng thể và các điểm đã được **chuẩn hóa lại** trong bản kế hoạch hoàn chỉnh này:

### 0.1. Những điểm đã làm tốt trong quy trình hiện tại
1. **Giải quyết thành công rủi ro nguồn dữ liệu (Phase 1–2):** Khi `vnstock` / Simplize / Fireant bị chặn bởi Cloudflare/Auth, hệ thống đã chuyển hướng đúng đắn sang **Kiến trúc Thu thập Kép (Hybrid Dual-Source CafeF)** gồm:
   - **Nguồn 1 — CafeF Web HTML (`s01_crawl_raw.py` via Playwright):** Lấy BCTC chi tiết (CĐKT, KQKD, LCTT) cho nhóm doanh nghiệp phi tài chính (`corporate`, `securities`).
   - **Nguồn 2 — CafeF Summary JSON API (`s01b_crawl_cafef_summary.py`):** Lấy dữ liệu chuẩn theo mẫu đặc thù cho **14 Ngân hàng (`bank`)** và **1 Bảo hiểm (`insurance` - BVH)**, đồng thời dùng để đối chiếu chéo (Cross-source check đạt 100% khớp trên ~968 cặp) và bù khuyết dữ liệu.
2. **Đảm bảo tính toàn vẹn & tái lập (Phase 0, 3, 4, 5, 8):** Có `_MANIFEST.json` kèm SHA-256, `safe_write_raw`, xử lý đặc thù ngành (`NaN ≠ 0`), bộ chia an toàn `safe_div`, làm sạch vốn điều lệ (`clean_share_capital`), khử nhiễu nguồn (`mask_source_spikes`), và kiểm thử tự động (`26/26 tests pass`).

### 0.2. Các điểm lệch & thiếu sót trong `01_development_plan.md` cần chỉnh sửa để khớp 100% với `02_team_assignments.md`

| STT | Hạng mục | Điểm chưa ổn giữa Plan cũ (`01`) và Thực tế | Phương án chuẩn hóa trong Plan mới này |
|---|---|---|---|
| **1** | **Cấu trúc code & tên script** | Plan `01` đặt script `s01..s07` trong `src/fundamental/`; thực tế code chia thành thư viện `src/fundamental/` và scripts thực thi tại `scripts/s01..s04`. | Chuẩn hóa kiến trúc 2 tầng: **`src/fundamental/` (Core Library純 hàm)** + **`scripts/` (CLI Orchestration `s01` $\to$ `s06`)**, giữ tính module hóa cao và dễ test. |
| **2** | **Thiếu nhóm biến Growth YoY & một số biến Mục 10.6** | `02_team_assignments.md` (Mục 10.6) yêu cầu đủ 6 nhóm: Quality, **Growth YoY**, Leverage, Cash Flow, Value, Size. Thực tế `src/fundamental/features.py` mới tính 9 tỷ số cơ bản, **chưa tính nhóm Growth YoY** (`revenue_growth_yoy`, `net_income_growth_yoy`, `eps_growth_yoy`, `asset_growth_yoy`) và một số biến (`operating_margin_ttm`, `debt_to_assets`, `interest_coverage`, `OCF_to_assets`, `free_cash_flow`, `FCF_margin`). | Bổ sung **Phase 5B / Phase 7** để tính đầy đủ 100% danh mục biến yêu cầu tại Mục 10.2 & 10.6 của `02_team_assignments.md`. |
| **3** | **Quy tắc `available_date` rơi vào ngày nghỉ** | Plan `01` yêu cầu `available_date = next_trading_day(...)`, nhưng `pit.py` hiện tại chỉ cộng cứng `period_end + 45 days` (có thể rơi vào Thứ Bảy, Chủ Nhật hoặc ngày lễ). Ngoài ra cần phân biệt lag Quý (45 ngày) và lag Q4/Kiểm toán nếu cần. | Chuẩn hóa hàm `assign_available_date`: cộng `lag_days` sau đó đẩy sang **ngày giao dịch kế tiếp (`next_trading_day`)** theo lịch `VNINDEX` (hoặc ngày làm việc Thứ Hai–Thứ Sáu khi chưa có lịch lễ). |
| **4** | **Tách biệt độ mịn dữ liệu (Grain Quý vs Grain Ngày)** | `s03_calculate_features.py` hiện đang xuất cùng 1 bảng cấp Quý `(ticker, period_end)` ra cả `fundamental_pit.parquet` và `fundamental_features.parquet`. Trong khi Người 4 cần bảng cấp Ngày `(date, ticker)` cho `valuation_pit.parquet` và `fundamental_features.parquet` để merge vào `research_panel_core.parquet`. | Tách rõ 3 sản phẩm đầu ra:<br>1. `fundamental_pit.parquet` — Grain `(ticker, fiscal_period)`<br>2. `valuation_pit.parquet` — Grain `(date, ticker)`<br>3. `fundamental_features.parquet` — Hỗ trợ cả bản Quý và bản Daily `(date, ticker)` qua `merge_asof`. |
| **5** | **Đường dẫn & Metadata theo Data Contract (Mục 26–27)** | Code đang lưu raw ở `data/raw/` và cấu hình `config/fundamental.yaml` vẫn ghi `source: "vnstock"`. Mục 12 & 26 của `02_team_assignments.md` quy định `data/raw_external/fundamentals/` và `data/processed/`. | Cập nhật `config/fundamental.yaml` đúng thực tế (`source: "cafef_hybrid"`) và hỗ trợ đồng bộ/export chuẩn sang đúng đường dẫn bàn giao cho Người 4 kèm metadata (`source`, `downloaded_at`, `dataset_version`, `schema_version`). |

---

## 1. QUY TẮC VÀNG & QUY TRÌNH LÀM VIỆC CHUẨN (GOLDEN RULES & SOP)

Mọi thao tác phát triển, chỉnh sửa hoặc mở rộng trong Workstream Người 2 **bắt buộc** tuân thủ 10 nguyên tắc sau:

1. **Point-in-Time (PIT) là bất khả xâm phạm:**
   - Tuyệt đối **không** join dữ liệu BCTC vào chuỗi giá theo `fiscal_period` hoặc `period_end`.
   - Mọi bản ghi BCTC chỉ được phép xuất hiện trong tập thông tin của mô hình kể từ `available_date` (`available_date > period_end`).
   - Khi nối vào chuỗi ngày giao dịch (daily grid), bắt buộc dùng `pd.merge_asof(..., left_on="date", right_on="available_date", by="ticker", direction="backward")`.
2. **Dữ liệu thô (Raw Data) là bất biến (Immutable):**
   - Không bao giờ sửa tay, xóa dòng, hoặc ghi đè các file trong `data/raw/` (`data/raw_external/fundamentals/`).
   - Mọi file raw tải về phải qua `safe_write_raw()` và được ghi nhận mã băm `sha256`, `downloaded_at`, `source`, `row_count` vào `_MANIFEST.json`.
3. **Nguyên tắc `NaN ≠ 0` và Nhận diện đặc thù ngành (`statement_type`):**
   - Thiếu dữ liệu $\to$ `NaN`. Chỉ tiêu không áp dụng cho ngành (VD: `gross_profit`, `cogs`, `current_ratio`, `EV_EBITDA` của Ngân hàng `bank`) $\to$ `NaN`.
   - Tuyệt đối không dùng `.fillna(0)` cho các biến tài chính. Số `0` chỉ xuất hiện khi giá trị kinh tế thực sự bằng 0.
4. **Phòng vệ toán học với `safe_div`:**
   - Mọi phép chia tính tỷ số tài chính hoặc định giá (ROE, ROA, P/E, P/B, D/E...) phải đi qua hàm `safe_div(num, den)`: nếu mẫu số $\le 0$ hoặc `NaN` $\to$ trả về `NaN`. Đầu ra không được chứa bất kỳ giá trị `inf` hoặc `-inf` nào.
5. **Quy tắc tính TTM và Trung bình kỳ (Rolling & Lag Safety):**
   - Các biến luồng (Flow items: Doanh thu, Lợi nhuận, Dòng tiền) khi tính TTM (`_ttm`) phải là tổng của **đúng 4 quý liên tiếp** (kiểm tra `265 <= (period_end - period_end.shift(3)).days <= 285`). Nếu khuyết 1 quý ở giữa $\to$ `NaN`.
   - Các biến trạng thái (Stock items: Tổng tài sản, Vốn CSH) khi làm mẫu số cho ROE/ROA dùng trung bình giữa kỳ hiện tại $t$ và kỳ $t-4$ (`360 <= (period_end - period_end.shift(4)).days <= 370`).
   - Tăng trưởng YoY (`_growth_yoy`) phải so sánh quý $t$ với cùng quý năm trước $t-4$ (kiểm tra khoảng cách 360–370 ngày và mẫu số kỳ $t-4 > 0$).
6. **Sử dụng Giá chưa điều chỉnh (`close_unadjusted`) cho Vốn hóa & Định giá:**
   - `shares_outstanding` được tái tạo theo lịch sử từng quý (`share_capital / 10_000`), do đó khi tính `market_cap = shares_outstanding * close` bắt buộc phải dùng **giá đóng cửa thực tế chưa điều chỉnh (unadjusted close)** tại ngày $t$. Dùng giá đã điều chỉnh (adjusted price) sẽ gây lỗi nhân đôi hiệu ứng pha loãng làm vốn hóa quá khứ bị bóp nhỏ bất thường.
7. **Không chuẩn hóa phân phối sớm (No Premature Scaling):**
   - Không thực hiện Winsorization hay Cross-sectional Z-score trong pipeline của Người 2 (tránh rò rỉ thông tin toàn mẫu và trùng lặp với bước Feature Engineering toàn cục của Người 4).
8. **Kiến trúc Module hóa & Tái lập 100% (Reproducibility):**
   - Logic tính toán đặt trong các hàm thuần túy (pure functions) tại `src/fundamental/`, có thể kiểm thử độc lập bằng fixture nhỏ.
   - Scripts thực thi tại `scripts/` chỉ làm nhiệm vụ đọc/ghi và điều phối. Chạy `python scripts/run_all.py` sau khi xóa `data/processed/` phải cho ra file có mã băm SHA-256 giống hệt nhau.
9. **Test-First & Gate Verification:**
   - Không chuyển sang bước tiếp theo nếu bước hiện tại chưa pass 100% `pytest` và `ruff check`, hoặc chưa xuất kết quả kiểm chứng thực tế.
10. **Mẫu báo cáo chuẩn sau mỗi Gate nghiệm thu:**
    ```text
    ### ✅/❌ Báo cáo Nghiệm thu [Phase X / Bước X.Y] — <Tên hạng mục>
    - Lệnh thực thi: `...`
    - Kết quả chạy thực tế: <Số dòng, số cột, số mã, thời gian chạy, SHA-256>
    - Kết quả Test & Lint: <X/X tests passed, ruff 0 errors>
    - Checklist Gate: [x] PIT=0 vi phạm | [x] inf=0 | [x] Duplicate=0 | [x] Coverage=...
    - Giới hạn / Vấn đề tồn đọng: ...
    - Hành động tiếp theo: ...
    ```

---

## 2. KIẾN TRÚC HỆ THỐNG, CẤU TRÚC THƯ MỤC & DATA CONTRACT

### 2.1. Sơ đồ Luồng Dữ liệu Tổng thể (End-to-End Pipeline Flow)

```mermaid
flowchart TD
    subgraph S1["TẦNG 1: THU THẬP DỮ LIỆU THÔ (RAW ACQUISITION - IMMUTABLE)"]
        A1["CafeF Web BCTC Chi tiết<br/>(Playwright Headless)"] -->|scripts/s01_crawl_raw.py| R1["data/raw/*.parquet<br/>(146 files + _MANIFEST.json)"]
        A2["CafeF FinanceReport JSON API<br/>(HTTP Client + Retry)"] -->|scripts/s01b_crawl_cafef_summary.py| R2["data/raw/cafef_api/*_Summary.parquet<br/>(98 files + _MANIFEST.json)"]
        A3["Khoa - Alpha Market Data<br/>(01_stock_vn30_orig_unadjusted & 02_index_vn)"] --> R3["data/external_inputs/<br/>prices_unadjusted & vnindex_calendar"]
    end

    subgraph S2["TẦNG 2: CHUẨN HÓA & ĐỒNG BỘ ĐA NGÀNH (STANDARDIZATION & SECTOR ALIGNMENT)"]
        R1 -->|scripts/s02_standardize.py| P1["data/processed/*_standardized.parquet<br/>(IncomeStatement, BalanceSheet, CashFlow)"]
        P1 & R2 -->|src/fundamental/pit.py<br/>merge_statements + apply_statement_type| P2["Bảng Gộp Đa Ngành<br/>(33 Corporate, 14 Bank, 1 Insurance, 1 Securities)"]
    end

    subgraph S3["TẦNG 3: XÂY DỰNG BẢNG QUÝ PIT & FEATURES (QUARTERLY PIT & RATIOS)"]
        P2 -->|clean_share_capital + mask_source_spikes<br/>+ assign_available_date| P3["data/processed/fundamental_pit.parquet<br/>Grain: (ticker, fiscal_period)<br/>1.617 dòng (2016Q4-2024Q4)"]
        P3 -->|calculate_ttm + calculate_ratios<br/>+ calculate_growth_yoy| P4["data/processed/fundamental_features_quarterly.parquet"]
    end

    subgraph S4["TẦNG 4: ĐỊNH GIÁ & FEATURES HÀNG NGÀY (DAILY VALUATION & AS-OF JOIN)"]
        P3 & R3 -->|scripts/s05_valuation_daily.py<br/>merge_asof backward on available_date| V1["data/processed/valuation_pit.parquet<br/>Grain: (date, ticker)"]
        P4 & V1 -->|scripts/s06_daily_features.py<br/>Hợp nhất 6 nhóm nhân tố| F1["data/processed/fundamental_features.parquet<br/>Grain: (date, ticker)"]
    end

    subgraph S5["TẦNG 5: KIỂM ĐỊNH CHẤT LƯỢNG & BÀN GIAO (QC & HANDOVER NGƯỜI 4)"]
        P3 & V1 & F1 -->|scripts/s04_qc_fundamental.py| Q1["qc/fundamental_qc.csv<br/>qc/fundamental_qc_summary.json"]
        Q1 --> H1["Bàn giao Người 4 tích hợp vào<br/>data/research/research_panel_core.parquet"]
    end
```

### 2.2. Cấu trúc Thư mục Chuẩn hóa (Project Layout của Người 2)

```text
PROJECT/
├── config/
│   ├── config.yaml                          # Cấu hình chung của cả nhóm (không tự ý sửa phần người khác)
│   ├── fundamental.yaml                     # Cấu hình riêng của Người 2 (universe, date_range, lag_rules, paths)
│   └── fundamental_column_map.yaml          # Từ điển ánh xạ chỉ tiêu tiếng Việt CafeF -> tên biến chuẩn tiếng Anh
│
├── src/
│   └── fundamental/                         # CORE LIBRARY (Pure functions, có unit tests)
│       ├── __init__.py
│       ├── config.py                        # Load YAML, định nghĩa đường dẫn chuẩn
│       ├── io_utils.py                      # Đọc/ghi Parquet kèm metadata, SHA-256, safe_write_raw, manifest
│       ├── universe.py                      # Danh sách 49 mã VN30 lịch sử & nhận diện statement_type
│       ├── crawler.py                       # Playwright scraper cho bảng BCTC chi tiết CafeF
│       ├── cafef_api.py                     # HTTP JSON client cho API tóm tắt CafeF (Ngân hàng/Bảo hiểm/Cross-check)
│       ├── processing.py                    # Làm sạch số, đổi đơn vị VND, parse fiscal_period & period_end
│       ├── pit.py                           # Merge 3 bảng, xử lý đa ngành, clean_share_capital, mask_spikes, PIT date, safe_div
│       ├── features.py                      # Tính TTM, 6 nhóm nhân tố (Quality, Growth YoY, Leverage, CashFlow, Size)
│       └── valuation.py                     # [Cần hoàn thiện] As-of join daily, tính Market Cap, EV, P/E, P/B, P/S, EV/EBITDA, Yields
│
├── scripts/                                 # CLI EXECUTABLES (Chạy từng bước hoặc chạy toàn bộ)
│   ├── s01_crawl_raw.py                     # Bước 1A: Crawl BCTC chi tiết HTML (Playwright)
│   ├── s01b_crawl_cafef_summary.py          # Bước 1B: Crawl BCTC tóm tắt JSON API
│   ├── s02_standardize.py                   # Bước 2: Chuẩn hóa 3 bảng BCTC về VND & schema chuẩn
│   ├── s03_calculate_features.py            # Bước 3: Tạo bảng Quý PIT (fundamental_pit.parquet) & Features cấp Quý
│   ├── s04_qc_fundamental.py                # Bước 4: Chạy toàn bộ kiểm định QC, xuất CSV & JSON
│   ├── s05_valuation_daily.py               # [Cần viết thêm] Bước 5: Nối giá unadjusted daily -> valuation_pit.parquet
│   └── run_all.py                           # Điều phối chạy tự động toàn bộ pipeline offline (s02 -> s03 -> s05 -> s04)
│
├── tests/
│   └── fundamental/                         # BỘ KIỂM THỬ TỰ ĐỘNG (Pytest)
│       ├── conftest.py
│       ├── test_io_utils.py                 # Test I/O, SHA-256, raw immutability
│       ├── test_pipeline_units.py           # Unit test: TTM, PIT lag, safe_div, clean_share_capital, spikes, growth YoY, asof_join
│       └── test_output_data.py              # Data validation test trên file Parquet đầu ra thực tế
│
├── data/                                    # LƯU TRỮ DỮ LIỆU (Git-ignored)
│   ├── external_inputs/                     # Dữ liệu nhận từ Khoa (prices_unadjusted, vnindex_calendar, universe)
│   ├── raw/                                 # Dữ liệu thô HTML CafeF (146 files + _MANIFEST.json)
│   │   └── cafef_api/                       # Dữ liệu thô API CafeF (98 files + _MANIFEST.json)
│   ├── raw_external/fundamentals/           # Bản đồng bộ theo đúng cấu trúc Mục 26 của 02_team_assignments.md
│   ├── processed/
│   │   ├── IncomeStatement_standardized.parquet
│   │   ├── BalanceSheet_standardized.parquet
│   │   ├── CashFlow_standardized.parquet
│   │   ├── fundamental_pit.parquet          # DELIVERABLE 1: Bảng PIT cấp Quý (ticker, fiscal_period)
│   │   ├── valuation_pit.parquet            # DELIVERABLE 2: Bảng Định giá cấp Ngày (date, ticker)
│   │   └── fundamental_features.parquet     # DELIVERABLE 3: Bảng Đặc trưng ML (hỗ trợ cả Quý & Ngày)
│   └── features/
│       └── fundamental_features.parquet     # Bản sao tương thích ngược
│
├── qc/
│   ├── fundamental_qc.csv                   # DELIVERABLE 4: Báo cáo QC cấp từng mã cổ phiếu (49 mã)
│   └── fundamental_qc_summary.json          # Báo cáo tổng hợp toàn Universe & Cross-source validation
│
└── docs/
    ├── 01_development_plan.md               # Bản kế hoạch ban đầu
    ├── 02_team_assignments.md               # Kế hoạch phân công nhóm 4 người của Leader Khoa
    ├── 03_fundamental_source_audit.md       # DELIVERABLE 5: Báo cáo khảo sát & lựa chọn nguồn dữ liệu
    ├── 04_fundamental_data_dictionary.md    # DELIVERABLE 6: Từ điển dữ liệu & Giới hạn kỹ thuật (Limitations)
    ├── 05_progress_report.md                # Báo cáo tiến độ giai đoạn Crawl
    ├── 06_bao_cao_tien_do_nguoi2.md         # Báo cáo nghiệm thu gửi Nhóm trưởng
    ├── 07_tong_quan_he_thong_va_danh_gia.md # Báo cáo kiến trúc tổng quan
    ├── 08_bao_cao_chi_tiet_tung_task.md     # Báo cáo rà soát từng task
    └── 09_master_plan_nguoi2_hoan_chinh.md  # [FILE NÀY] Master Plan & Quy trình chuẩn hóa toàn diện
```

### 2.3. Data Contract & Danh mục Đầy đủ Các Biến Đầu ra (Khớp 100% Mục 10 & 27 của `02_team_assignments.md`)

#### A. Quy ước Định dạng & Metadata Chuẩn (Data Contract)
| Trường / Thuộc tính | Quy định bắt buộc |
|---|---|
| `ticker` | `str`, viết hoa (`UPPERCASE`), không khoảng trắng thừa, thuộc 49 mã VN30 lịch sử. |
| `fiscal_period` | `str`, định dạng `YYYYQn` (VD: `2017Q1` .. `2024Q4`). Có bao gồm `2016Q4` làm quý đệm tính lag/YoY. |
| `period_end`, `available_date`, `date` | `datetime64[ns]`, không timezone, định dạng chuẩn `YYYY-MM-DD`. |
| `statement_type` | `corporate` (33 mã) \| `bank` (14 mã) \| `securities` (1 mã: SSI) \| `insurance` (1 mã: BVH). |
| `date_source` | `actual` (nếu có ngày công bố thực) \| `regulatory_lag` (mặc định: `next_trading_day(period_end + 45 days)`). |
| Đơn vị tiền tệ | **VND** (đồng Việt Nam nguyên bản, kiểu `float64`). |
| Giá trị khuyết / Không áp dụng | `np.nan` (`NaN`). Tuyệt đối không chứa `inf`, `-inf`, hoặc `fillna(0)`. |
| Metadata truy vết | Ghi nhận `source`, `downloaded_at`, `dataset_version`, `schema_version` trong Parquet metadata / QC summary. |

#### B. Bảng Ánh xạ Đầy đủ 6 Nhóm Đặc trưng Tài chính & Định giá (Mục 10.4–10.6 `02_team_assignments.md`)

| Nhóm nhân tố | Tên biến chuẩn | Công thức toán học (qua `safe_div`) | Nhóm ngành áp dụng | Trạng thái hiện tại |
|---|---|---|---|---|
| **1. Quality (Chất lượng)** | `ROE_ttm` | `net_income_ttm / total_equity_avg` | Toàn bộ 49 mã | ✅ Đã có |
| | `ROA_ttm` | `net_income_ttm / total_assets_avg` | Toàn bộ 49 mã | ✅ Đã có |
| | `gross_margin_ttm` | `gross_profit_ttm / net_revenue_ttm` | `corporate`, `securities` | ✅ Đã có |
| | `operating_margin_ttm` | `operating_profit_ttm / net_revenue_ttm` | `corporate`, `securities` | 🔧 Cần bổ sung vào `features.py` |
| | `net_margin_ttm` | `net_income_ttm / net_revenue_ttm` (Bank: `/ bank_total_income_ttm`) | Toàn bộ 49 mã | ✅ Đã có (cần mở rộng cho Bank) |
| **2. Growth (Tăng trưởng YoY)** | `revenue_growth_yoy` | `(rev_t - rev_{t-4}) / rev_{t-4}` (hoặc bản `_ttm`) | Toàn bộ (Bank dùng `bank_total_income`) | 🔧 Cần bổ sung vào `features.py` |
| | `net_income_growth_yoy` | `(ni_t - ni_{t-4}) / ni_{t-4}` (khi `ni_{t-4} > 0`) | Toàn bộ 49 mã | 🔧 Cần bổ sung vào `features.py` |
| | `eps_growth_yoy` | `(eps_t - eps_{t-4}) / eps_{t-4}` (với `eps = net_income / shares`) | Toàn bộ 49 mã | 🔧 Cần bổ sung vào `features.py` |
| | `asset_growth_yoy` | `(total_assets_t - total_assets_{t-4}) / total_assets_{t-4}` | Toàn bộ 49 mã | 🔧 Cần bổ sung vào `features.py` |
| **3. Leverage & Liquidity** | `debt_to_equity` | `total_liabilities / total_equity` | Toàn bộ 49 mã | ✅ Đã có |
| | `debt_to_assets` | `total_liabilities / total_assets` | Toàn bộ 49 mã | 🔧 Cần bổ sung vào `features.py` |
| | `equity_to_assets` | `total_equity / total_assets` | Toàn bộ 49 mã | ✅ Đã có |
| | `current_ratio` | `current_assets / current_liabilities` | `corporate`, `securities` | ✅ Đã có |
| | `interest_coverage` | `ebit_ttm / abs(interest_expenses_ttm)` | `corporate` | 🔧 Cần bổ sung vào `features.py` |
| | `loan_to_deposit` | `customer_loans / customer_deposits` | `bank` | ✅ Đã có |
| **4. Cash Flow (Dòng tiền)** | `cfo_to_assets` (`OCF_to_assets`) | `cfo_ttm / total_assets_avg` | `corporate`, `securities` | 🔧 Cần bổ sung vào `features.py` |
| | `cfo_to_net_income_ttm` | `cfo_ttm / net_income_ttm` | `corporate`, `securities` | ✅ Đã có |
| | `free_cash_flow_ttm` | `cfo_ttm - abs(capex_ttm)` (hoặc `cfo_ttm + cfi_ttm` proxy) | `corporate`, `securities` | 🔧 Cần bổ sung vào `features.py` |
| | `FCF_margin_ttm` | `free_cash_flow_ttm / net_revenue_ttm` | `corporate`, `securities` | 🔧 Cần bổ sung vào `features.py` |
| **5. Shares & Size (Quy mô)** | `shares_outstanding` | `share_capital / 10_000` (đã qua `clean_share_capital`) | Toàn bộ 49 mã | ✅ Đã có |
| | `log_total_assets` | `np.log(total_assets)` (khi `total_assets > 0`) | Toàn bộ 49 mã | 🔧 Cần bổ sung vào `features.py` |
| | `market_cap` | `shares_outstanding * close_unadjusted` | Toàn bộ 49 mã (Daily) | ⏳ Phase 6 (`valuation.py`) |
| | `log_market_cap` | `np.log(market_cap)` | Toàn bộ 49 mã (Daily) | ⏳ Phase 6 (`valuation.py`) |
| **6. Value / Valuation (Định giá Daily)** | `PE` | `market_cap / net_income_ttm` | Toàn bộ 49 mã (Daily) | ⏳ Phase 6 (`valuation.py`) |
| | `PB` | `market_cap / total_equity` | Toàn bộ 49 mã (Daily) | ⏳ Phase 6 (`valuation.py`) |
| | `PS` | `market_cap / net_revenue_ttm` | `corporate`, `securities` | ⏳ Phase 6 (`valuation.py`) |
| | `EV_EBITDA` | `(market_cap + total_debt - cash) / ebitda_ttm` | `corporate` (`bank` = NaN) | ⏳ Phase 6 (`valuation.py`) |
| | `earnings_yield` | `net_income_ttm / market_cap` (nghịch đảo P/E, giữ được cả khi âm nếu cần hoặc qua `safe_div`) | Toàn bộ 49 mã (Daily) | ⏳ Phase 6 (`valuation.py`) |
| | `book_to_market` | `total_equity / market_cap` | Toàn bộ 49 mã (Daily) | ⏳ Phase 6 (`valuation.py`) |
| | `sales_to_price` | `net_revenue_ttm / market_cap` | `corporate`, `securities` | ⏳ Phase 6 (`valuation.py`) |
| | `FCF_yield` | `free_cash_flow_ttm / market_cap` | `corporate`, `securities` | ⏳ Phase 6 (`valuation.py`) |

---

## 3. PHÂN RÃ CHI TIẾT TỪNG PHASE & TASK (DETAILED WORKFLOW & CHECKPOINTS)

### PHASE 0 — THIẾT LẬP MÔI TRƯỜNG & KHUNG KIẾN TRÚC (ĐÃ HOÀN THÀNH ✅)

- **Task 0.1 — Môi trường & Dependencies:**
  - Thiết lập `.venv`, cài đặt `pandas`, `numpy`, `pyarrow`, `duckdb`, `pyyaml`, `playwright`, `beautifulsoup4`, `requests`, `tenacity`, `pytest`, `ruff`.
  - Lưu phiên bản cố định tại [requirements-fundamental.txt](file:///d:/PROJECT%20DATA%20MINING/PROJECT/requirements-fundamental.txt).
- **Task 0.2 — Cấu hình & Tiện ích I/O ([src/fundamental/config.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/config.py), [src/fundamental/io_utils.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/io_utils.py)):**
  - Cung cấp `load_config()`, `write_parquet()`, `read_parquet()`, `file_sha256()`, `append_manifest()`, `safe_write_raw()`.
- **Task 0.3 — Kiểm thử I/O ([tests/fundamental/test_io_utils.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/tests/fundamental/test_io_utils.py)):**
  - Đảm bảo round-trip Parquet giữ nguyên kiểu dữ liệu, `safe_write_raw` chặn ghi đè file đã tồn tại, SHA-256 nhất quán.

---

### PHASE 1 — KHẢO SÁT NGUỒN DỮ LIỆU & CHỐT KIẾN TRÚC (ĐÃ HOÀN THÀNH ✅)

- **Task 1.1 — Thử nghiệm đa nguồn (`scripts/explore_*.py`):**
  - Đã kiểm chứng `vnstock`, `tcbs`, `ssi`, `simplize`, `cafef` (HTML & AJAX/JSON API).
- **Task 1.2 — Báo cáo Source Audit ([docs/03_fundamental_source_audit.md](file:///d:/PROJECT%20DATA%20MINING/PROJECT/docs/03_fundamental_source_audit.md)):**
  - Chốt **CafeF Hybrid (Playwright HTML + Summary JSON API)** làm nguồn chính thức.
  - Chốt phương án **Regulatory Lag (45 ngày sau kỳ quý)** do các nguồn miễn phí tại Việt Nam không cung cấp lịch sử timestamp công bố BCTC chính xác từ 2017.

---

### PHASE 2 — THU THẬP DỮ LIỆU THÔ BẤT BIẾN (ĐÃ HOÀN THÀNH ✅)

- **Task 2.1 — Crawl BCTC Chi tiết HTML ([src/fundamental/crawler.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/crawler.py), [scripts/s01_crawl_raw.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s01_crawl_raw.py)):**
  - Thu thập 3 báo cáo (`BalanceSheet`, `IncomeStatement`, `CashFlow`) theo quý cho 49 mã VN30 lịch sử.
  - Kết quả: **146/147 file `.parquet`** trong `data/raw/` (riêng `BVH` không có bảng LCTT trên giao diện CafeF), kèm `data/raw/_MANIFEST.json`.
- **Task 2.2 — Crawl BCTC Tóm tắt API ([src/fundamental/cafef_api.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/cafef_api.py), [scripts/s01b_crawl_cafef_summary.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s01b_crawl_cafef_summary.py)):**
  - Thu thập `IncomeSummary` và `BalanceSummary` cho toàn bộ 49 mã.
  - Kết quả: **98/98 file `.parquet`** thành công 100% tại `data/raw/cafef_api/` kèm `_MANIFEST.json`.

---

### PHASE 3 — CHUẨN HÓA & ĐỒNG BỘ ĐA NGÀNH (ĐÃ HOÀN THÀNH ✅)

- **Task 3.1 — Ánh xạ chỉ tiêu ([config/fundamental_column_map.yaml](file:///d:/PROJECT%20DATA%20MINING/PROJECT/config/fundamental_column_map.yaml)):**
  - Ánh xạ tên chỉ tiêu tiếng Việt sang tên biến chuẩn tiếng Anh cho cả 3 bảng BCTC.
- **Task 3.2 — Chuẩn hóa bảng chi tiết ([src/fundamental/processing.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/processing.py), [scripts/s02_standardize.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s02_standardize.py)):**
  - Chuyển chuỗi số định dạng Việt Nam sang `float64` (đơn vị VND), chuẩn hóa `fiscal_period` (`YYYYQn`) và `period_end`.
  - Xuất 3 bảng `*_standardized.parquet` tại `data/processed/`.
- **Task 3.3 — Nhận diện ngành & Hợp nhất đa nguồn ([src/fundamental/universe.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/universe.py), [src/fundamental/pit.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/pit.py)):**
  - Phân loại tự động: `corporate` (33), `bank` (14), `insurance` (1), `securities` (1).
  - Với `bank` và `insurance`: xóa các cột bị lệch mẫu từ HTML, nạp các chỉ tiêu chuẩn ngành từ API (`bank_total_income`, `customer_loans`, `customer_deposits`, `insurance_premium`...).
  - Với `corporate` và `securities`: giữ bảng chi tiết, bù đắp các ô khuyết từ API và đếm vào `n_filled_from_summary`.
  - Khử nhiễu đột biến nguồn (`mask_source_spikes`) khi biến trạng thái nhảy ngoài ngưỡng `[0.2x, 5.0x]` so với quý liền trước.

---

### PHASE 4 — THIẾT LẬP POINT-IN-TIME (PIT) & AVAILABLE DATE (ĐÃ LÀM CỐT LÕI ✅ — CẦN NÂNG CẤP NHỎ 🔧)

- **Task 4.1 — Tính `available_date` theo độ trễ pháp lý ([src/fundamental/pit.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/pit.py)):**
  - Đã triển khai `available_date = period_end + pd.Timedelta(days=quarterly_lag_days)` (45 ngày) tính độc lập trên từng dòng sau khi merge (không bao giờ `ffill` trường ngày).
- **Task 4.2 — [CẦN NÂNG CẤP 🔧] Căn chỉnh `available_date` vào Ngày giao dịch kế tiếp (`next_trading_day`):**
  - **Lý do:** Nếu `period_end + 45 days` rơi vào Thứ Bảy, Chủ Nhật hoặc ngày nghỉ lễ (VD: Tết Nguyên Đán rơi vào giữa tháng 2 — đúng hạn công bố BCTC Quý 4!), nhà đầu tư thực tế chỉ có thể giao dịch vào phiên mở cửa tiếp theo.
  - **Logic cần bổ sung vào `src/fundamental/pit.py`:**
    1. Nếu có lịch giao dịch thực tế từ `VNINDEX` (`calendar: pd.DatetimeIndex`): dịch `available_date` sang ngày giao dịch đầu tiên $\ge$ `period_end + lag_days` (hoặc strictly $>$ nếu công bố sau giờ đóng cửa).
    2. Nếu chưa có lịch `VNINDEX`: tự động dịch Thứ Bảy (`weekday == 5` $\to$ `+2 days`) và Chủ Nhật (`weekday == 6` $\to$ `+1 day`) sang Thứ Hai kế tiếp.
  - **Test bắt buộc:** `test_available_date_is_business_or_trading_day` khẳng định 0 dòng nào có `available_date` rơi vào Thứ Bảy/Chủ Nhật.

---

### PHASE 5 — BẢNG FUNDAMENTAL PIT CẤP QUÝ & TÁI LẬP SỐ CỔ PHIẾU (ĐÃ HOÀN THÀNH CỐT LÕI ✅ — CẦN BỔ SUNG BIẾN MỤC 10.6 🔧)

- **Task 5.1 — Làm sạch Vốn điều lệ & Tính `shares_outstanding` ([src/fundamental/pit.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/pit.py)):**
  - Đã hoàn thành `clean_share_capital()`: loại bỏ các dòng lỗi nguồn (`share_capital >= 0.999 * total_equity` hoặc $\le 0$), nội suy tiến tối đa 4 quý từ quá khứ (`ffill(limit=4)`), gắn cờ `share_capital_source` (`reported` / `ffill`).
  - Tính `shares_outstanding = share_capital / 10_000` (đạt độ phủ 90.8%).
- **Task 5.2 — Tính TTM cho 19 chỉ tiêu luồng ([src/fundamental/features.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/features.py)):**
  - Đã hoàn thành `calculate_ttm()` kiểm tra nghiêm ngặt điều kiện 4 quý liên tiếp (`265 <= days_diff <= 285`).
- **Task 5.3 — [CẦN BỔ SUNG 🔧] Mở rộng `src/fundamental/features.py` để đủ 100% biến trong `02_team_assignments.md` (Mục 10.2 & 10.6):**
  - Bổ sung vào `calculate_ratios()` và hàm mới `calculate_growth_yoy()`:
    1. **Quality mở rộng:**
       - `operating_margin_ttm = safe_div(operating_profit_ttm, net_revenue_ttm)`
       - Với `bank`: `net_margin_ttm = safe_div(net_income_ttm, bank_total_income_ttm)` (hoặc tách cột rõ ràng).
       - `eps_ttm = safe_div(net_income_ttm, shares_outstanding)` và `book_value_per_share = safe_div(total_equity, shares_outstanding)`.
    2. **Growth YoY (so với cùng quý năm trước `shift(4)`, điều kiện `360 <= days <= 370`):**
       - `revenue_growth_yoy`: tăng trưởng doanh thu thuần quý YoY (với `bank` dùng `bank_total_income`, `insurance` dùng `insurance_premium`) và `revenue_ttm_growth_yoy`.
       - `net_income_growth_yoy`: `safe_div(net_income - net_income_lag4, net_income_lag4)` (chỉ tính khi `net_income_lag4 > 0` để tránh mẫu số âm làm đảo dấu tăng trưởng) và `net_income_ttm_growth_yoy`.
       - `eps_growth_yoy`: `safe_div(eps_ttm - eps_ttm_lag4, eps_ttm_lag4)`.
       - `asset_growth_yoy`: `safe_div(total_assets - total_assets_lag4, total_assets_lag4)`.
       - `equity_growth_yoy`: `safe_div(total_equity - total_equity_lag4, total_equity_lag4)`.
    3. **Leverage mở rộng:**
       - `debt_to_assets = safe_div(total_liabilities, total_assets)`
       - `interest_coverage = safe_div(operating_profit_ttm, interest_expenses_ttm.abs())`
    4. **Cash Flow mở rộng:**
       - `ocf_to_assets = safe_div(cfo_ttm, total_assets_avg)`
       - `free_cash_flow_ttm`: sử dụng `cfo_ttm - capex_ttm.abs()` (nếu có `capex`) hoặc `cfo_ttm + cfi_ttm` (dòng tiền tự do ước tính khi BCTC CafeF gộp đầu tư TSCĐ vào CFI).
       - `fcf_margin_ttm = safe_div(free_cash_flow_ttm, net_revenue_ttm)`
    5. **Size cấp Quý:**
       - `log_total_assets = np.log(total_assets.where(total_assets > 0))`

🛡️ **Checkpoint Phase 4 & 5 (Sau khi nâng cấp):**
```powershell
.\.venv\Scripts\python.exe scripts/run_all.py
.\.venv\Scripts\python.exe -m pytest tests/fundamental -q
.\.venv\Scripts\ruff.exe check src/fundamental scripts tests/fundamental
```
- [ ] `fundamental_pit.parquet` có đầy đủ các biến Quality, Growth YoY, Leverage, Cash Flow, Size.
- [ ] `available_date` 100% rơi vào ngày làm việc (Thứ Hai – Thứ Sáu) và `> period_end`.
- [ ] 0 giá trị `inf` / `-inf`, 0 dòng trùng `(ticker, period_end)`.

---

### PHASE 6 — ĐỊNH GIÁ HÀNG NGÀY (DAILY VALUATION PIT — `valuation_pit.parquet`) (CẦN TRIỂN KHAI ⏳)

> **Mục tiêu:** Kết hợp bảng `fundamental_pit.parquet` cấp Quý với chuỗi giá đóng cửa chưa điều chỉnh (`close_unadjusted`) cấp Ngày theo đúng cơ chế Point-in-Time (`merge_asof` backward) để tạo ra `data/processed/valuation_pit.parquet` và bản Daily của `data/processed/fundamental_features.parquet`.

#### Bước 6.1 — Chuẩn bị Đầu vào Giá & Lịch Giao dịch
- **Nguồn ưu tiên 1 (Chính thức từ Khoa):**
  - Đọc giá chưa điều chỉnh của 49 mã từ `quant_research_data/01_stock_vn30_orig_unadjusted/` hoặc `data/external_inputs/prices_unadjusted/`.
  - Đọc lịch giao dịch từ `02_index_vn/VNINDEX` hoặc `data/external_inputs/calendar/`.
- **Nguồn dự phòng / Kiểm thử kỹ thuật (Khi chờ Khoa bàn giao):**
  - Cho phép chạy chế độ `--use-fixture` hoặc kiểm tra tự động nếu thư mục giá của Khoa đã có mặt trong workspace. (Lưu ý: tuyệt đối **không** dùng file mock `TICKER_1..30` trong `data/raw/market/stock_daily.parquet` để xuất sản phẩm bàn giao thật).

#### Bước 6.2 — Xây dựng Module `src/fundamental/valuation.py`
Các hàm bắt buộc:
1. `load_unadjusted_prices(price_path: Path, tickers: list[str]) -> pd.DataFrame`:
   - Chuẩn hóa về schema `(date, ticker, close_unadjusted)`, lọc đúng 49 mã, sort theo `(date, ticker)`, kiểm tra `close_unadjusted > 0`.
2. `asof_join_daily(daily_grid: pd.DataFrame, fpit: pd.DataFrame) -> pd.DataFrame`:
   - Sort `daily_grid` theo `date`, sort `fpit` theo `available_date`.
   - Thực hiện `pd.merge_asof(daily_grid, fpit, left_on="date", right_on="available_date", by="ticker", direction="backward")`.
   - Đảm bảo tại mọi ngày $t$: chỉ những báo cáo có `available_date <= t` mới được nối vào; trước báo cáo đầu tiên của mã đó thì các cột fundamental là `NaN` (không backfill).
   - Kiểm tra độ tươi dữ liệu (Staleness guard): nếu `date - available_date > 365 days` (doanh nghiệp ngừng công bố BCTC quá 1 năm) $\to$ gắn cờ `stale_fundamental = True`.
3. `compute_daily_valuation(df: pd.DataFrame) -> pd.DataFrame`:
   - `market_cap = shares_outstanding * close_unadjusted` (đơn vị: VND; nếu `shares_outstanding` là `NaN` $\to$ `NaN`).
   - `log_market_cap = np.log(market_cap.where(market_cap > 0))`
   - `enterprise_value = market_cap + total_liabilities - cash.fillna(0)` (chỉ áp dụng cho `corporate`; với `bank`, `insurance` $\to$ `NaN`).
   - `PE = safe_div(market_cap, net_income_ttm)`
   - `PB = safe_div(market_cap, total_equity)`
   - `PS = safe_div(market_cap, net_revenue_ttm)` (`bank`, `insurance` $\to$ `NaN`)
   - `EV_EBITDA = safe_div(enterprise_value, operating_profit_ttm)` (hoặc `ebitda_ttm` nếu có khấu hao; `bank`, `insurance` $\to$ `NaN`)
   - `earnings_yield = safe_div(net_income_ttm, market_cap)`
   - `book_to_market = safe_div(total_equity, market_cap)`
   - `sales_to_price = safe_div(net_revenue_ttm, market_cap)`
   - `FCF_yield = safe_div(free_cash_flow_ttm, market_cap)`

#### Bước 6.3 — Viết Script Điều phối `scripts/s05_valuation_daily.py`
- Đọc `data/processed/fundamental_pit.parquet` + dữ liệu giá `prices_unadjusted`.
- Xuất 2 bảng cấp Ngày `(date, ticker)`:
  1. `data/processed/valuation_pit.parquet`: chứa định danh `(date, ticker, fiscal_period, period_end, available_date, statement_type)` + `shares_outstanding`, `close_unadjusted`, `market_cap`, `log_market_cap`, `enterprise_value`, `PE`, `PB`, `PS`, `EV_EBITDA`, `earnings_yield`, `book_to_market`, `sales_to_price`, `FCF_yield`.
  2. `data/processed/fundamental_features_daily.parquet` (nếu Người 4 cần bản nối sẵn theo ngày): chứa toàn bộ 6 nhóm nhân tố đã as-of join theo ngày.

🛡️ **Checkpoint Phase 6:**
```powershell
.\.venv\Scripts\python.exe -m pytest tests/fundamental/test_pipeline_units.py -k "valuation or asof" -q
```
Test bắt buộc:
- [ ] **Zero Look-ahead Daily Test:** Báo cáo Q4/2023 có `available_date = 2024-02-14` $\to$ tại ngày `2024-02-13` phải nhận dữ liệu Q3/2023; đúng ngày `2024-02-14` mới chuyển sang dữ liệu Q4/2023.
- [ ] Không backfill trước kỳ báo cáo đầu tiên.
- [ ] `PE`, `PB`, `PS` trả về `NaN` khi mẫu số $\le 0$; 0 giá trị `inf`.
- [ ] Nhóm `bank` có `PS` và `EV_EBITDA` bằng `NaN` 100%.

---

### PHASE 7 — ĐỒNG BỘ CẤU TRÚC BÀN GIAO & METADATA THEO MỤC 12 & 26–27 `02_team_assignments.md` (CẦN HOÀN THIỆN 🔧)

Để Người 4 tích hợp vào `research_panel_core.parquet` mà không gặp bất kỳ xung đột đường dẫn hay schema nào, cần thực hiện:

- **Task 7.1 — Đồng bộ file cấu hình `config/fundamental.yaml`:**
  - Cập nhật `source: "cafef_hybrid_playwright_and_json_api"`, ghi rõ `dataset_version: "v1.0"`, `schema_version: "1.0"`, đường dẫn input/output chuẩn.
- **Task 7.2 — Đồng bộ thư mục `data/raw_external/fundamentals/` và `data/processed/`:**
  - Đảm bảo `data/processed/` có đủ các deliverables mà Mục 12 của `02_team_assignments.md` quy định:
    - `data/processed/fundamental_pit.parquet`
    - `data/processed/fundamental_features.parquet`
    - `data/processed/valuation_pit.parquet` (ngay khi có giá từ Khoa; hoặc tạo sẵn script chạy tự động).
- **Task 7.3 — Gắn Metadata chuẩn (Mục 27 `02_team_assignments.md`):**
  - Đảm bảo metadata (`source`, `downloaded_at`, `dataset_version`, `schema_version`) được ghi vào Parquet schema metadata (thông qua `io_utils.write_parquet`) và trong `qc/fundamental_qc_summary.json`.

---

### PHASE 8 — KIỂM ĐỊNH CHẤT LƯỢNG (QC), REPRODUCIBILITY & BÀN GIAO CUỐI (ĐÃ HOÀN THÀNH CỐT LÕI ✅ — CẬP NHẬT THEO BIẾN MỚI 🔧)

- **Task 8.1 — Cập nhật `scripts/s04_qc_fundamental.py`:**
  - Kiểm định thêm độ phủ (non-null %) của các nhóm biến mới bổ sung (`revenue_growth_yoy`, `net_income_growth_yoy`, `asset_growth_yoy`, `operating_margin_ttm`, `debt_to_assets`, `ocf_to_assets`, `free_cash_flow_ttm`).
  - Kiểm định 0 ngày `available_date` rơi vào cuối tuần (Thứ Bảy/Chủ Nhật).
- **Task 8.2 — Cập nhật `docs/04_fundamental_data_dictionary.md`:**
  - Bổ sung định nghĩa và công thức của toàn bộ các cột mới (Growth YoY, Cash Flow mở rộng, Valuation module) vào Từ điển dữ liệu.
- **Task 8.3 — Kiểm tra Tái lập toàn trình (Full Reproducibility Check):**
  - Chạy `python scripts/run_all.py` 2 lần liên tiếp và xác nhận mã băm SHA-256 của `fundamental_pit.parquet` và `fundamental_features.parquet` khớp tuyệt đối 100%.

---

## 4. LỘ TRÌNH HÀNH ĐỘNG NGAY (ACTIONABLE ROADMAP CHO NGƯỜI 2)

Dựa trên rà soát trên, công việc của Người 2 hiện đã đạt **~85% khối lượng toàn dự án** (đã xong toàn bộ phần thu thập và xử lý lõi Phase 0–5). Để đạt **100% hoàn hảo theo đúng `02_team_assignments.md`**, cần thực hiện 4 bước hoàn thiện sau:

| Bước | Hạng mục thực hiện | File tác động | Thời gian ước tính | Phụ thuộc |
|---|---|:---:|:---:|:---:|
| **Bước 1** | **Nâng cấp quy tắc `available_date` sang ngày làm việc/giao dịch kế tiếp (`next_trading_day`)** và cập nhật `config/fundamental.yaml` đúng nguồn `cafef_hybrid`. | `src/fundamental/pit.py`<br/>`config/fundamental.yaml` | Ngay lập tức | Độc lập (0 phụ thuộc) |
| **Bước 2** | **Bổ sung đầy đủ nhóm biến Growth YoY, Cash Flow, Leverage & Quality còn thiếu** (theo Mục 10.6 `02_team_assignments.md`) vào `features.py` và chạy lại `s03`. | `src/fundamental/features.py`<br/>`scripts/s03_calculate_features.py` | Ngay lập tức | Độc lập (0 phụ thuộc) |
| **Bước 3** | **Xây dựng sẵn module `src/fundamental/valuation.py` và script `scripts/s05_valuation_daily.py`** kèm bộ Unit Test `merge_asof` + Valuation với dữ liệu fixture chuẩn. | `src/fundamental/valuation.py`<br/>`scripts/s05_valuation_daily.py`<br/>`tests/fundamental/test_pipeline_units.py` | Ngay lập tức | Code & Test độc lập; chạy dữ liệu thật khi Khoa gửi `prices_unadjusted` |
| **Bước 4** | **Cập nhật QC (`s04`), Data Dictionary (`04_fundamental_data_dictionary.md`) và chạy nghiệm thu E2E `run_all.py`.** | `scripts/s04_qc_fundamental.py`<br/>`docs/04_fundamental_data_dictionary.md` | Ngay sau Bước 1–3 | Độc lập |

---

## 5. NHẬT KÝ QUYẾT ĐỊNH KỸ THUẬT (DECISION LOG — ĐÃ CẬP NHẬT)

| Ngày | Hạng mục | Quyết định đã chốt | Lý do kỹ thuật & Nghiên cứu | Trạng thái |
|---|---|---|---|---|
| 09/10/2026 | Nguồn dữ liệu BCTC | Sử dụng **CafeF Hybrid** (Playwright HTML chi tiết + JSON Summary API); loại bỏ `vnstock`, Simplize, Fireant. | `vnstock` (TCBS/SSI) bị chặn Cloudflare 403; CafeF có lịch sử sâu nhất (từ 2006) và JSON API cung cấp chuẩn mẫu Ngân hàng/Bảo hiểm. | ✅ Đã chốt & Đã crawl 100% |
| 12/10/2026 | Xử lý nhóm Ngân hàng / Bảo hiểm | Xóa các cột chi tiết HTML bị lệch mẫu đối với `bank` (14 mã) và `insurance` (BVH); nạp chỉ tiêu chuẩn từ CafeF Summary API. | Bảng HTML chi tiết trên CafeF ép Ngân hàng vào mẫu Doanh nghiệp thường làm lệch dòng dữ liệu; JSON API trả đúng mã chỉ tiêu ngành (`TienChoVay`, `TienGui`, `VonQui`). | ✅ Đã chốt & Đạt 99.6% cân đối kế toán |
| 13/10/2026 | Quy tắc Point-in-Time (`available_date`) | Áp dụng `regulatory_lag = 45 days` sau `period_end`, đẩy sang ngày giao dịch/làm việc kế tiếp (`next_trading_day`). | Nguồn miễn phí tại VN không lưu lịch sử ngày công bố BCTC từ 2017; lag 45 ngày bảo thủ triệt tiêu 100% look-ahead bias theo Thông tư 96/2020/TT-BTC. | ✅ Đã chốt |
| 14/10/2026 | Tái lập số lượng cổ phiếu (`shares_outstanding`) | Tính từ `share_capital / 10_000`, lọc bỏ dòng lỗi nguồn (`share_capital >= 99.9% total_equity`), chỉ `ffill` từ quá khứ tối đa 4 quý. | Không có lịch sử daily shares từ Alpha; tái lập từ vốn điều lệ đạt độ phủ 90.8% và khớp >95% số cổ phiếu thực tế mà vẫn đảm bảo PIT. | ✅ Đã chốt |
| 16/10/2026 | Hoàn thiện 6 nhóm Features & Module Valuation | Bổ sung nhóm biến Growth YoY, Cash Flow mở rộng và viết sẵn module `valuation.py` (`asof_join` daily). | Đảm bảo khớp 100% yêu cầu tại Mục 10.4–10.6 của `02_team_assignments.md` và sẵn sàng chạy `valuation_pit.parquet` ngay khi Khoa gửi giá `prices_unadjusted`. | 🚀 Sẵn sàng thực thi |
