# BÁO CÁO TỔNG QUAN HỆ THỐNG & CẤU TRÚC WORKSTREAM NGƯỜI 2
## (Fundamental / Shares / Valuation Pipeline)

- **Dự án:** Regime-Aware Explainable ML for Stock Selection & Portfolio Construction
- **Phụ trách:** Người 2
- **Mục tiêu tài liệu:** Cung cấp cái nhìn bao quát về kiến trúc hệ thống, chức năng cụ thể của từng file, cấu trúc thư mục và nhận xét đánh giá tổng kết.

---

## 1. CÁI NHÌN BAO QUÁT VỀ LUỒNG DỮ LIỆU (Architecture & Pipeline Flow)

Hệ thống được thiết kế theo kiến trúc luồng dữ liệu một chiều khép kín, đảm bảo tính chất **Point-in-Time (PIT)** và **Reproducibility (Tái lập được 100%)**:

```text
[ Nguồn CafeF Web ] ──► s01_crawl_raw.py ─────────► data/raw/ (HTML Parquet chi tiết)
                                                                 │
[ Nguồn CafeF API ] ──► s01b_crawl_cafef_summary.py ─► data/raw/cafef_api/ (JSON Parquet)
                                                                 │
                                                                 ▼
                                                       s02_standardize.py
                                                                 │
                                                                 ▼
                                                  data/processed/*_standardized.parquet
                                                                 │
                                                                 ▼
                                                   s03_calculate_features.py
                                          (Phân loại ngành + Xử lý PIT + Tính TTM & Ratios)
                                                                 │
                                                                 ▼
                                      ┌──────────────────────────────────────────────────┐
                                      │ data/processed/fundamental_pit.parquet           │
                                      │ data/features/fundamental_features.parquet       │
                                      └──────────────────────────────────────────────────┘
                                                                 │
                                                                 ▼
                                                        s04_qc_fundamental.py
                                                                 │
                                                                 ▼
                                                 qc/fundamental_qc.csv + .json
```

---

## 2. CẤU TRÚC THƯ MỤC & CHỨC NĂNG CỤ THỂ TỪNG FILE

```text
PROJECT/
├── config/                                 # Cấu hình hệ thống & từ điển ánh xạ
│   ├── fundamental.yaml                    # Thiết lập universe, date range, lag rules (45 ngày)
│   └── fundamental_column_map.yaml         # Ánh xạ tên chỉ tiêu tiếng Việt CafeF sang chuẩn tiếng Anh
│
├── src/fundamental/                        # Core Logic & Library functions
│   ├── __init__.py                         # Package identifier
│   ├── config.py                           # Load file cấu hình YAML, định nghĩa đường dẫn chuẩn
│   ├── io_utils.py                         # Đọc/ghi Parquet, mã hóa SHA-256, kiểm soát Raw bất biến
│   ├── crawler.py                          # Playwright + BeautifulSoup bóc tách DOM trang BCTC CafeF
│   ├── cafef_api.py                        # Client API tóm tắt CafeF (lấy mẫu riêng Ngân hàng/Bảo hiểm)
│   ├── universe.py                         # Danh sách 49 mã & thuật toán nhận diện mô hình ngành tự động
│   ├── processing.py                       # Làm sạch số, chuẩn hóa chuỗi, quy đổi YYYYQn
│   ├── pit.py                              # Gộp 3 bảng, bù đắp tài chính, khử outlier, chia an toàn safe_div
│   └── features.py                         # Tính TTM 4 quý liên tục, tính ROE, ROA, biên lợi nhuận, đòn bẩy
│
├── scripts/                                # Các bước thực thi pipeline (Executable Steps)
│   ├── run_all.py                          # Lệnh điều phối 1-Click: tự động chạy tuần tự s02 -> s03 -> s04
│   ├── s01_crawl_raw.py                    # Thu thập dữ liệu BCTC chi tiết dạng bảng từ web CafeF
│   ├── s01b_crawl_cafef_summary.py         # Thu thập dữ liệu BCTC tóm tắt từ API CafeF
│   ├── s02_standardize.py                  # Chuẩn hóa đơn vị về VND, đổi tên biến chuẩn, chia quý
│   ├── s03_calculate_features.py           # Tạo bảng Fundamental PIT & Feature tài chính toàn diện
│   └── s04_qc_fundamental.py               # Kiểm tra chất lượng dữ liệu tự động, xuất báo cáo CSV & JSON
│
├── tests/fundamental/                      # Bộ kiểm thử tự động (CI/CD Verification)
│   ├── conftest.py                         # Cấu hình môi trường pytest
│   ├── test_io_utils.py                    # Kiểm thử tính toàn vẹn I/O và mã băm SHA-256
│   ├── test_pipeline_units.py              # Kiểm thử đơn vị logic: TTM, PIT date, safe_div, ffill, spike mask
│   └── test_output_data.py                 # Kiểm thử nghiệm thu trực tiếp trên dataset đầu ra thực tế
│
├── data/                                   # Lưu trữ dữ liệu (Git ignored)
│   ├── raw/                                # Dữ liệu thô bất biến (147 file chi tiết + _MANIFEST.json)
│   │   └── cafef_api/                      # Dữ liệu thô từ API (98 file tóm tắt + _MANIFEST.json)
│   ├── processed/                          # Dữ liệu BCTC chuẩn hóa & Dataset chính: fundamental_pit.parquet
│   └── features/                           # Bản sao đồng bộ sẵn sàng cho ML: fundamental_features.parquet
│
├── qc/                                     # Kết quả kiểm định chất lượng
│   ├── fundamental_qc.csv                  # Bảng QC chi tiết cho từng mã cổ phiếu
│   └── fundamental_qc_summary.json         # Báo cáo tổng kết chất lượng dạng JSON
│
└── docs/                                   # Tài liệu dự án có cấu trúc
    ├── 01_development_plan.md              # Master Plan & Hợp đồng làm việc kỹ thuật
    ├── 02_team_assignments.md              # Phân công nhiệm vụ nhóm 4 người
    ├── 03_fundamental_source_audit.md      # Đánh giá và đối chiếu các nguồn dữ liệu BCTC
    ├── 04_fundamental_data_dictionary.md   # Từ điển dữ liệu chi tiết cho 106 cột
    ├── 05_progress_report.md               # Báo cáo tiến độ sơ khởi
    └── 06_bao_cao_tien_do_nguoi2.md        # Báo cáo tiến độ nghiệm thu hoàn chỉnh gửi Nhóm trưởng
```

---

## 3. NHẬN XÉT & ĐÁNH GIÁ TỔNG KẾT WORKSTREAM

### 3.1. Ưu điểm nổi bật (Strengths)
1. **Kiến trúc dữ liệu chặt chẽ & Tính toàn vẹn cao:**
   - Dữ liệu thô (`data/raw/`) được khóa bất biến kèm mã hash SHA-256 và `_MANIFEST.json`.
   - Pipeline đạt tính **tái lập 100%**: Xóa sạch toàn bộ dữ liệu đã xử lý và chạy lại `python scripts/run_all.py` cho kết quả đồng nhất đến từng byte (hash `81136f87d4ce6ae8`).
2. **Loại bỏ triệt để Look-ahead Bias (Point-in-Time nghiêm ngặt):**
   - Đảm bảo 100% bản ghi có `available_date > period_end`. Mọi chỉ tiêu tổng hợp TTM hay tính bình quân ROE/ROA đều chỉ sử dụng dữ liệu đã có hiệu lực trong quá khứ, không làm méo mó mô hình học máy.
3. **Giải quyết xuất sắc bài toán đa ngành (Sector-aware):**
   - Không ép các định chế tài chính (14 Ngân hàng, 1 Bảo hiểm, 1 Chứng khoán) vào khuôn mẫu doanh nghiệp thường. Bóc tách chính xác các chỉ tiêu đặc thù (`bank_total_income`, `customer_loans`, `customer_deposits`, `loan_to_deposit`), tuân thủ nguyên tắc `NaN ≠ 0`.
4. **Hệ thống phòng thủ lỗi tự động (Robustness):**
   - Cơ chế `safe_div` triệt tiêu hoàn toàn lỗi vô cực (`inf`) và tỷ số đòn bẩy đột biến.
   - Cơ chế `clean_share_capital` và `mask_source_spikes` tự động làm sạch dị thường từ nguồn công bố.
5. **Mức độ sẵn sàng kiểm thử:**
   - Đạt **26/26 tests pass** và sạch linter `ruff` 100%.

### 3.2. Giới hạn tồn tại & Điểm cần lưu ý (Limitations)
1. **Ngày khả dụng dùng luật định (Regulatory Lag):**
   - Đang cố định 45 ngày sau khi kết thúc quý. Đây là cách làm bảo thủ, an toàn nhất cho bài toán định lượng, nhưng sẽ trễ hơn 1–2 tuần đối với một số doanh nghiệp công bố BCTC sớm.
2. **Dữ liệu dòng tiền của nhóm Ngân hàng / Bảo hiểm:**
   - Nguồn công khai tổng hợp của CafeF không cung cấp bảng lưu chuyển tiền tệ chi tiết cho ngân hàng và BVH (các cột `cfo`, `cfi`, `cff` mang giá trị `NaN`). Điều này là bình thường trong phân tích tài chính vì dòng tiền ngân hàng có bản chất kế toán khác biệt.
3. **Phụ thuộc vào Alpha Market Data để tiến hành Phase 6:**
   - Phần việc nội bộ của Người 2 đã hoàn thành. Để tính toán tiếp các chỉ số định giá hàng ngày (P/E, P/B, Market Cap - Phase 6), cần dữ liệu giá đóng cửa chưa điều chỉnh (`prices_unadjusted`) từ Leader Khoa.

### 3.3. Kết luận
Workstream Người 2 đã hoàn thành xuất sắc toàn bộ các mục tiêu trọng tâm trong giai đoạn Fundamental Pipeline, vượt các chỉ tiêu nghiệm thu (Coverage 100%, Accounting Integrity 99.6%, PIT 100%), code và tài liệu được tổ chức chuyên nghiệp, sẵn sàng bàn giao cho Người 4 và tích hợp mô hình.
