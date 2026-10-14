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
- `qc/`: Chứa các báo cáo kiểm định chất lượng dữ liệu.
- `docs/`: Chứa toàn bộ tài liệu kỹ thuật và kế hoạch, bao gồm:
  - `01_development_plan.md`: Kế hoạch phát triển chi tiết từng Phase.
  - `02_team_assignments.md`: Kế hoạch phân công và quản lý data của nhóm Khoa.
  - `03_fundamental_source_audit.md`: Đánh giá các nguồn dữ liệu Fundamental.
  - `04_fundamental_data_dictionary.md`: Từ điển dữ liệu mô tả ý nghĩa các cột features.
  - `05_progress_report.md`: Báo cáo tiến độ cập nhật các Phase đã làm.

## 🛠 Hướng dẫn chạy bước đầu
Cài đặt môi trường:
```bash
pip install -r requirements.txt
```

Sinh dữ liệu Mock và tạo Features:
```bash
python src/data_loader.py
python src/features.py
```
