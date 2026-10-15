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
  - `04_fundamental_data_dictionary.md`: Từ điển dữ liệu chuẩn hóa 106 cột features.
  - `06_bao_cao_tien_do_nguoi2.md`: Báo cáo tiến độ nghiệm thu hoàn chỉnh gửi nhóm trưởng.
  - `07_tong_quan_he_thong_va_danh_gia.md`: Tổng quan kiến trúc hệ thống và luồng dữ liệu.
  - `08_bao_cao_chi_tiet_tung_task.md`: Báo cáo chi tiết từng task (cần làm gì và đã làm được gì).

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

### 2. Chạy quy trình Fundamental Data Pipeline (Workstream Người 2)
Toàn bộ quy trình chuẩn hóa, phân loại đặc thù ngành (Ngân hàng, Bảo hiểm, Chứng khoán), tính TTM, ratios, và xuất báo cáo QC được tích hợp tự động qua 1 lệnh duy nhất:
```bash
python scripts/run_all.py
```
*Kết quả đầu ra sẽ được tạo tại:*
- `data/processed/fundamental_pit.parquet` (Bảng PIT chuẩn hóa 1.617 dòng × 106 cột)
- `data/features/fundamental_features.parquet` (Bảng features sẵn sàng tích hợp ML)
- `qc/fundamental_qc.csv` & `qc/fundamental_qc_summary.json`

*(Nếu cần thu thập lại dữ liệu thô từ nguồn CafeF: chạy `python scripts/s01_crawl_raw.py` và `python scripts/s01b_crawl_cafef_summary.py`)*

### 3. Kiểm định chất lượng và Unit Test
Chạy bộ kiểm thử tự động (26 tests pass 100%):
```bash
python -m pytest tests/fundamental -q
```

Kiểm tra định dạng mã nguồn (Linter):
```bash
ruff check src/fundamental scripts tests
```
