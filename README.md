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
- `notebooks/`: Các file Jupyter Notebook cho EDA và thử nghiệm mô hình.
- `config/`: File cấu hình dự án.
- `outputs/`: Chứa kết quả chạy mô hình, plots.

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
