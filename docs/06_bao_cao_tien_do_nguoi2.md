# BÁO CÁO TIẾN ĐỘ HOÀN THIỆN — WORKSTREAM NGƯỜI 2 (Fundamental / Shares / Valuation Lead)

- **Dự án:** Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market
- **Phụ trách Workstream:** Người 2 — Fundamental / Shares / Valuation Lead
- **Người nhận:** Nhóm trưởng (Khoa) & Nhóm nghiên cứu
- **Ngày báo cáo:** 14/10/2026
- **Tình trạng tổng thể:** **ĐÃ HOÀN TẤT & ĐẠT TOÀN BỘ CHỈ TIÊU NGHIỆM THU CỦA GIAI ĐOẠN FUNDAMENTAL DATA PIPELINE (Phase 0 $\to$ Phase 5 & Phase 8)**
- **Cam kết số liệu:** 100% số liệu nghiệm thu được trích xuất trực tiếp từ lần chạy kiểm thử thực tế trên hệ thống (`data/processed/fundamental_pit.parquet`, `tests/fundamental`, `qc/fundamental_qc_summary.json`).

---

## 1. TỔNG QUAN TIẾN ĐỘ & BẢNG ĐỐI CHIẾU CHỈ TIÊU CHẤT LƯỢNG

Toàn bộ các yêu cầu của Master Plan (`docs/01_development_plan.md`) và phân công nhóm (`docs/02_team_assignments.md`) cho Workstream Người 2 trong giai đoạn xử lý dữ liệu cơ bản đã được hoàn thành trọn vẹn, vượt mọi chỉ tiêu định lượng đề ra.

### Bảng đối chiếu nghiệm thu (Acceptance Criteria vs Thực tế):

| Tiêu chuẩn nghiệm thu (Mục 1.2 Master Plan) | Tiêu chí yêu cầu | Kết quả thực tế đạt được | Đánh giá |
|---|---|---|:---:|
| **Point-in-Time (PIT) 100%** | Mọi dòng có `available_date > period_end` | **1.568 / 1.568 dòng (100.0%)** — 0 vi phạm look-ahead | ✅ Đạt tuyệt đối |
| **Độ phủ Universe (Coverage)** | $\ge 90\%$ số (mã, quý) 2017Q1–2024Q4 | **100.0%** (1.568 / 1.568 quý của đủ 49/49 mã VN30) | ✅ Vượt chỉ tiêu |
| **Cân đối kế toán (Accounting Integrity)** | $\ge 98\%$ dòng thỏa `\|Tổng TS − (Nợ + Vốn CSH)\| < 1%` | **99.60%** (1.512 / 1.518 dòng kiểm định) | ✅ Vượt chỉ tiêu |
| **Khớp nguồn chéo (Cross-source check)** | Sai lệch giữa chi tiết & tóm tắt $< 0.5\%$ | **100.00%** khớp hoàn hảo trên $n \approx 968$ cặp kiểm chứng | ✅ Vượt chỉ tiêu |
| **Tính tái lập (Reproducibility)** | Xóa sạch chạy lại tạo cùng số dòng & hash nội dung | Hash `81136f87d4ce6ae8` khớp 100% qua 2 lượt build lại | ✅ Đạt tuyệt đối |
| **Kiểm thử tự động (Test Suite)** | 0 test failed trên toàn bộ test suite | **26 / 26 test pass** (100% pass) | ✅ Đạt |
| **Chất lượng code (Linter)** | Tuân thủ tiêu chuẩn code chuẩn quốc tế | **Ruff: 0 errors** (All checks passed) | ✅ Đạt |

---

## 2. KẾT QUẢ THỰC HIỆN CHI TIẾT THEO TỪNG GIAI ĐOẠN

### 2.1. Thu thập dữ liệu thô (Phase 1 & Phase 2) — Đã nghiệm thu ✅
- **Dữ liệu BCTC chi tiết (HTML scraping via Playwright):**
  - Thu thập đầy đủ 49 mã cổ phiếu VN30 lịch sử (từ 2016 đến 2024).
  - Đã re-crawl thành công file `KDH_CashFlow_Quarterly.parquet` (trước đó bị timeout do mạng).
  - File `_MANIFEST.json` ghi nhận đầy đủ 147 tác vụ với SHA-256 xác thực toàn vẹn.
- **Khai thác bổ sung nguồn API tóm tắt CafeF (CafeF JSON FinanceReport):**
  - Xây dựng module [cafef_api.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/cafef_api.py) và script [s01b_crawl_cafef_summary.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s01b_crawl_cafef_summary.py).
  - Thu thập thành công **98/98 file** tóm tắt (IncomeSummary và BalanceSummary) cho toàn bộ 49 mã. Đây là nguồn chuẩn hóa riêng cho các định chế tài chính (Ngân hàng, Bảo hiểm, Chứng khoán).

### 2.2. Chuẩn hóa & Xử lý chuyên sâu theo đặc thù ngành (Phase 3) — Đã nghiệm thu ✅
- **Phân loại mô hình báo cáo tài chính tự động ([universe.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/universe.py)):**
  - **33 Doanh nghiệp sản xuất / dịch vụ thông thường (`corporate`)**
  - **14 Ngân hàng thương mại (`bank`):** ACB, BID, CTG, EIB, HDB, MBB, SHB, SSB, STB, TCB, TPB, VCB, VIB, VPB.
  - **1 Công ty bảo hiểm (`insurance`):** BVH.
  - **1 Công ty chứng khoán (`securities`):** SSI.
- **Xử lý triệt để sai lệch bảng biểu tài chính:**
  - Nhóm Ngân hàng: Loại bỏ hoàn toàn việc gán nhầm chỉ tiêu doanh thu công nghiệp; trích xuất chính xác `bank_total_income` (Tổng doanh thu hoạt động), `total_assets`, `total_equity` (Vốn và các quỹ), `customer_loans` (Dư nợ cho vay), `customer_deposits` (Tiền gửi khách hàng).
  - Áp dụng nghiêm ngặt nguyên tắc **"NaN ≠ 0"**: Các chỉ tiêu không áp dụng (như `cogs`, `gross_margin`, `current_ratio` của ngân hàng) được gán `NaN`, không gán `0` để tránh làm sai lệch mô hình ML.
  - Tính toán các chỉ số chuyên biệt cho ngân hàng: `loan_to_deposit` (LDR), `equity_to_assets`.

### 2.3. Khắc phục toàn bộ các lỗi tiềm ẩn dữ liệu (Phase 4 & Phase 5) — Đã nghiệm thu ✅
1. **Chuẩn hóa nhãn kỳ báo cáo:** Quy đổi 100% sang định dạng chuẩn `YYYYQn` (VD: `2024Q1`, `2024Q4`), loại bỏ nhãn text thô tiếng Việt.
2. **Quy tắc ngày khả dụng Point-in-Time:** Tính toán trực tiếp theo nguyên tắc bảo thủ: `available_date = period_end + 45 days` (đối với quý). Triệt tiêu hoàn toàn rủi ro look-ahead bias và không còn tình trạng lag ảo (trước đây có 58 dòng lag lệch do `ffill` sai).
3. **Làm sạch số lượng cổ phiếu lưu hành (`shares_outstanding`):**
   - Loại bỏ các giá trị dị thường từ nguồn thô (`share_capital >= total_equity`).
   - Sử dụng cơ chế nội suy tiến từ kỳ quá khứ gần nhất ($\le 4$ quý) tuân thủ tính chất PIT, giúp tỷ lệ khả dụng của `shares_outstanding` đạt **90.8%**.
4. **Bộ chia an toàn (`safe_div`) & Chống biến dị số liệu:**
   - Mọi phép chia tỷ số tài chính đều đi qua hàm an toàn: mẫu số $\le 0$ hoặc thiếu dữ liệu tự động cho ra `NaN`, triệt tiêu hoàn toàn giá trị vô cực (`inf`) hoặc tỷ lệ đòn bẩy đột biến giả tạo.
   - Tỷ số $D/E$ trung vị toàn thị trường đạt **1.79**, cực đại **25.0** (thuộc nhóm ngân hàng có đòn bẩy tài sản tự nhiên, hoàn toàn hợp lý).

### 2.4. Tự động hóa Pipeline & Kiểm thử độc lập (Phase 8) — Đã nghiệm thu ✅
- **Thực thi 1-Click:** Script [run_all.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/run_all.py) điều phối tự động từ chuẩn hóa ([s02_standardize.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s02_standardize.py)) $\to$ tính đặc trưng PIT ([s03_calculate_features.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s03_calculate_features.py)) $\to$ xuất báo cáo chất lượng ([s04_qc_fundamental.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s04_qc_fundamental.py)).
- **Báo cáo QC tự động:** Xuất file [qc/fundamental_qc.csv](file:///d:/PROJECT%20DATA%20MINING/PROJECT/qc/fundamental_qc.csv) (chi tiết 49 mã) và [qc/fundamental_qc_summary.json](file:///d:/PROJECT%20DATA%20MINING/PROJECT/qc/fundamental_qc_summary.json) (tổng hợp toàn universe).
- **Bộ 26 Unit & Data Tests:** Phủ kín toàn bộ các hàm chuyển đổi, logic TTM, bộ chia an toàn, nhận diện ngành và các ràng buộc dữ liệu đầu ra trên tập `fundamental_pit.parquet` thực tế (đều pass 100%).
- **Phiên bản hóa Git:** Đã thực hiện commit toàn bộ mã nguồn, cấu hình, dữ liệu QC và tài liệu hướng dẫn vào kho Git cục bộ (Commit `4495307`).

---

## 3. THÔNG SỐ BỘ DỮ LIỆU BÀN GIAO CHO NGƯỜI 4 & NHÓM NGHIÊN CỨU

Bộ dữ liệu cốt lõi đã được lưu trữ an toàn và sẵn sàng tích hợp tại:
- **`data/processed/fundamental_pit.parquet`** (Dataset Point-in-Time chuẩn)
- **`data/features/fundamental_features.parquet`** (Bảng đặc trưng tài chính đồng bộ)

**Quy mô dataset:**
- **Số dòng:** 1.617 dòng (1.568 dòng thuộc cửa sổ phân tích 2017Q1–2024Q4, còn lại là quý đệm 2016Q4 để tính lag/YoY).
- **Số cột:** 106 trường thông tin (đầy đủ định danh, ngày PIT, các khoản mục BCTC gốc, các khoản mục TTM, tỷ số sinh lời, thanh khoản, đòn bẩy và tăng trưởng).
- **Số mã cổ phiếu:** Đủ **49/49 mã** trong vũ trụ đầu tư VN30 lịch sử.

**Kiểm tra thực tế số liệu quý 4/2024 (Đơn vị: Tỷ VND):**
- **FPT** (Doanh nghiệp): Doanh thu = 17.607,8 | LNST = 2.493,5 | Tổng tài sản = 72.013,2 | Vốn CSH = 35.796,6 | ROE TTM = **28,6%**
- **HPG** (Doanh nghiệp): Doanh thu = 34.491,0 | LNST = 2.809,6 | Tổng tài sản = 224.426,1 | Vốn CSH = 114.647,5 | ROE TTM = **11,1%**
- **VCB** (Ngân hàng): Thu nhập HĐ = 28.850,4 | LNST = 8.565,4 | Tổng tài sản = 2.085.397,2 | Vốn CSH = 198.859,8 | ROE TTM = **18,4%**
- **MBB** (Ngân hàng): Thu nhập HĐ = 24.178,8 | LNST = 6.284,2 | Tổng tài sản = 1.128.801,1 | Vốn CSH = 112.148,7 | ROE TTM = **22,1%**
- **SSI** (Chứng khoán): LNST = 438,4 | Tổng tài sản = 73.507,3 | Vốn CSH = 26.826,7 | ROE TTM = **11,4%**

---

## 4. KẾ HOẠCH BƯỚC TIẾP THEO & ĐỀ XUẤT PHỐI HỢP

Với việc hoàn thành 100% các công việc trong phạm vi trách nhiệm độc lập của Workstream Người 2 (thu thập, làm sạch, chuẩn hóa, phân loại ngành, tính TTM/ratios, xây dựng dataset PIT và kiểm định chất lượng), tiến độ chuyển sang bước tích hợp tiếp theo:

### 4.1. Bàn giao cho Người 4 (Data Integration Lead)
- Dữ liệu `fundamental_pit.parquet` và `fundamental_features.parquet` đã đạt chuẩn và sẵn sàng để Người 4 thực hiện merge vào bảng điều khiển nghiên cứu chính (`research_panel_core.parquet`).
- Tài liệu từ điển dữ liệu và giải thích các trường thông tin đã được cập nhật chi tiết tại [docs/04_fundamental_data_dictionary.md](file:///d:/PROJECT%20DATA%20MINING/PROJECT/docs/04_fundamental_data_dictionary.md).

### 4.2. Đề xuất phối hợp với Khoa (Phase 6 — Valuation Daily)
Theo phân công nhiệm vụ tại `docs/02_team_assignments.md`, Người 2 phụ trách phần tính toán Valuation (P/E, P/B, P/S, Market Cap). Hiện tại cấu trúc tính toán `asof_join_fundamentals` và các công thức định giá đã sẵn sàng.

Để hoàn thiện bảng định giá hàng ngày `valuation_pit.parquet` (Phase 6), Người 2 đề nghị Khoa hỗ trợ xuất từ kho dữ liệu Alpha:
1. **Chuỗi giá đóng cửa chưa điều chỉnh (Unadjusted Close):** Của 49 mã VN30 (2018–2024) để tính Market Cap và Valuation chính xác tại từng thời điểm quá khứ mà không bị sai lệch do chia tách cổ tức.
2. **Lịch giao dịch chính thức (VNINDEX Daily):** Để căn chỉnh ngày khả dụng sang đúng phiên giao dịch kế tiếp (`next_trading_day`).

Ngay khi nhận được dữ liệu giá từ Khoa, Người 2 sẽ tích hợp Phase 6 vào pipeline trong vòng 1 ngày làm việc.
