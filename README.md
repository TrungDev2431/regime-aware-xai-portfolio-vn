# Regime-Aware Quant Research

Dự án nghiên cứu định lượng (Quantitative Research) ứng dụng Machine Learning trên thị trường chứng khoán Việt Nam. Dự án tập trung vào việc xây dựng mô hình học máy thích nghi theo trạng thái thị trường (Market Regimes) để lựa chọn cổ phiếu và xây dựng danh mục đầu tư.

## 🚀 Tính năng chính (Dự kiến)
- **Point-in-Time Data Pipeline**: Thu thập và xử lý dữ liệu chống Look-ahead bias.
- **Regime Detection**: Nhận diện trạng thái thị trường (Bull, Bear, Neutral) bằng Gaussian Mixture Model (GMM).
- **Regime-Aware ML**: Tối ưu hóa mô hình ML dự báo cổ phiếu dựa trên trạng thái thị trường.
- **Explainable AI**: Sử dụng SHAP để giải thích quyết định của mô hình.
- **Backtesting & Portfolio Construction**: Walk-forward backtest, có tính toán chi phí giao dịch (Transaction Costs).

## 📁 Cấu trúc thư mục
- `data/`: Chứa dữ liệu raw và processed (Được bỏ qua trên Git).
- `src/`: Mã nguồn pipeline dữ liệu và tính toán features.
- `scripts/`: Chứa các script chạy tuần tự để thu thập và xử lý (s01, s02, s03...).
- `notebooks/`: Các file Jupyter Notebook cho EDA và thử nghiệm mô hình.
- `config/`: File cấu hình dự án (ví dụ: `fundamental_column_map.yaml`).
- `outputs/`: Chứa kết quả chạy mô hình, plots.
- `qc/`: Chứa các báo cáo kiểm định chất lượng dữ liệu (`fundamental_qc.csv`, `fundamental_qc_summary.json`).
- `docs/`: Chứa toàn bộ tài liệu kỹ thuật, kế hoạch và báo cáo:
  - `01_development_plan.md`: Master Plan chi tiết từng Phase.
  - `02_team_assignments.md`: Kế hoạch phân công và quản lý data của nhóm Khoa.
  - `03_fundamental_source_audit.md`: Đánh giá các nguồn dữ liệu Fundamental.
  - `04_fundamental_data_dictionary.md`: Từ điển dữ liệu chuẩn hóa (Quarterly PIT, Daily Valuation & 6 nhóm ML features).
  - `06_bao_cao_tien_do_nguoi2.md`: Báo cáo tiến độ nghiệm thu gửi nhóm trưởng.
  - `07_tong_quan_he_thong_va_danh_gia.md`: Tổng quan kiến trúc hệ thống và luồng dữ liệu.
  - `08_bao_cao_chi_tiet_tung_task.md`: Báo cáo chi tiết từng task.
  - `09_master_plan_nguoi2_hoan_chinh.md`: Master Plan chuẩn hóa của Workstream 2.
  - `10_bao_cao_danh_gia_toan_du_an.md`: Báo cáo đánh giá tiến độ cả 4 workstream.
  - `11_bao_cao_hoan_thanh_tich_hop_du_lieu_khoa_va_valuation.md`: Báo cáo tích hợp dữ liệu Alpha Platform từ Khoa.
  - `12_bao_cao_nang_cap_va_khac_phuc_toan_dien.md`: Báo cáo nâng cấp toàn diện P0/P1/P2 (giá unadjusted thật, 54 mã, YTD CashFlow, True EV/EBITDA).

## 🛠 Hướng dẫn cài đặt và sử dụng (Setup & Reproduction)

### 1. Cài đặt môi trường
Khởi tạo virtual environment và cài đặt các thư viện cần thiết:
```bash
python -m venv .venv
# Trên Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Trên Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
pip install -r requirements-fundamental.txt
playwright install chromium
```

### 2. Chạy quy trình Fundamental & Valuation Data Pipeline (Workstream Người 2)
Toàn bộ quy trình chuẩn hóa dữ liệu thị trường sạch (1.748 phiên HOSE), chuẩn hóa BCTC 54 mã VN30 lịch sử, xử lý PIT (Q1–Q3 lag 45d, Q4 lag 90d), YTD CashFlow TTM, Daily Valuation trên giá chưa điều chỉnh thật và xuất báo cáo QC được tích hợp tự động qua 1 lệnh duy nhất:
```bash
python scripts/run_all.py
```
*Kết quả đầu ra sẽ được tạo tại:*
- `data/processed/fundamental_pit.parquet` (Bảng PIT cấp Quý: 1.781 dòng × 143 cột, đủ 54 mã)
- `data/processed/valuation_pit.parquet` (Bảng Định giá hàng ngày PIT: 87.698 dòng × 158 cột trên 53 mã có giao dịch, phủ 49/49 mã VN30 Khoa)
- `data/processed/fundamental_features.parquet` & `data/features/fundamental_features.parquet` (Bảng Daily 6-Factor ML Features: 87.698 dòng × 54 cột)
- `qc/fundamental_qc.csv` & `qc/fundamental_qc_summary.json`

*(Nếu cần thu thập lại dữ liệu thô từ nguồn CafeF: chạy `python scripts/s01_crawl_raw.py`, `python scripts/s01b_crawl_cafef_summary.py`, và `python scripts/s01d_crawl_cafef_prices.py`)*

### 3. Kiểm định chất lượng và Unit Test
Chạy bộ kiểm thử tự động (42 tests pass 100%):
```bash
python -m pytest tests/fundamental -q
```

Kiểm tra định dạng mã nguồn (Linter):
```bash
ruff check src/fundamental scripts tests/fundamental
```
