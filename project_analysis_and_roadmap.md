# Phân tích Báo cáo Thiết kế Project Quant Research

Tài liệu `regime_aware_quant_research_full_report.md` là một **bản thiết kế (blueprint) cực kỳ chi tiết, chuyên nghiệp và hoàn chỉnh** cho một dự án nghiên cứu định lượng (Quantitative Research) ứng dụng Machine Learning trên thị trường chứng khoán Việt Nam. 

Tài liệu không chỉ dừng lại ở việc áp dụng mô hình ML, mà còn giải quyết một trong những vấn đề thực tế và khó nhất của thị trường tài chính: **Sự thay đổi của trạng thái thị trường (Market Regimes)** và **kiểm soát Data Leakage / Biases**.

Dưới đây là phân tích chi tiết các điểm cốt lõi của tài liệu và lộ trình hành động cụ thể dành cho bạn.

---

## 1. Phân tích các điểm cốt lõi của Dự án

### A. Triết lý Nghiên cứu (Core Philosophy)
Dự án đặt ra một giả thuyết rất thực tế: *Các yếu tố (features) ảnh hưởng đến giá cổ phiếu không cố định mà thay đổi theo chu kỳ/trạng thái thị trường (Bull, Bear, Neutral).* 
Thay vì dùng một mô hình "Global ML" duy nhất (dễ bị overfit hoặc mất phương hướng khi thị trường sập), dự án hướng tới việc:
1. Nhận diện trạng thái thị trường (Regime Detection).
2. Xây dựng mô hình dự phóng thích ứng (Regime-Aware ML).
3. Sử dụng AI có thể giải thích được (Explainable AI - SHAP) để hiểu tại sao mô hình đưa ra quyết định.

### B. Mức độ Chuyên môn & Thực tiễn
Tài liệu đạt tiêu chuẩn của một **Quant Desk chuyên nghiệp** vì nó chú trọng vào những vấn đề mà sinh viên hoặc data scientist tay ngang thường bỏ qua:
- **Point-in-Time Data:** Chỉ sử dụng dữ liệu thực sự có sẵn tại thời điểm dự phóng (ví dụ: BCTC Q4 kết thúc tháng 12 nhưng đến giữa tháng 3 mới công bố, thì tháng 1, 2 không được dùng).
- **Survivorship Bias:** Đòi hỏi *Historical Universe* thay vì lấy rổ VN30 hiện tại để test cho quá khứ.
- **Walk-Forward Validation:** Không dùng Random Split (K-Fold cross-validation truyền thống) vì chuỗi thời gian tài chính có tính phụ thuộc và không được rò rỉ dữ liệu tương lai.
- **Transaction Costs & Turnover:** Alpha (lợi nhuận vượt trội) trên giấy có thể biến mất hoàn toàn khi tính phí giao dịch và trượt giá (slippage).

### C. Kiến trúc Hệ thống (Architecture)
Hệ thống được thiết kế bài bản với:
- **Data Pipeline:** Raw Data -> Cleaning -> Feature Engineering (Point-in-Time).
- **Modeling Pipeline:** Regime Detection (K-Means/GMM) -> Global & Regime-Aware ML (Tree-based models như Random Forest, XGBoost) -> SHAP.
- **Portfolio & Backtest Engine:** Chuyển đổi từ dự phóng (predictions) sang thứ hạng (ranking), sau đó xây dựng danh mục (Top-K, Equal Weight) và backtest Walk-Forward có tính phí giao dịch.

---

## 2. Nhận xét chi tiết: Bạn Cần Làm Gì Ngay Bây Giờ?

Tài liệu đã vạch sẵn 24 bước (Mục 76). Khó khăn lớn nhất của dự án này không nằm ở phần Machine Learning, mà nằm ở **Data Pipeline và Kiểm soát Bias**. Dưới đây là lộ trình hành động ưu tiên dành cho bạn:

### Bước 1: Khởi tạo Project & Data Infrastructure (Ưu tiên cao nhất)
Đừng vội code mô hình ML. Hãy làm theo Mục 60 và 70.
1. **Thiết lập thư mục:** Tạo cấu trúc dự án như trong báo cáo (thư mục `data/raw/`, `data/processed/`, `src/`, `notebooks/`, v.v.).
2. **Thu thập Raw Data (Priority A):** Bạn CHỈ tập trung vào 5 file quan trọng nhất để làm MVP (Sản phẩm khả dụng tối thiểu):
   - `stock_daily` (Giá đã điều chỉnh - Adjusted OHLCV).
   - `index_daily` (VN-INDEX).
   - `historical_universe` (Thành phần rổ VN30/VN100 trong quá khứ).
   - `sector_mapping` (Phân ngành).
   - `corporate_actions` (Sự kiện doanh nghiệp).
3. **Lưu trữ:** Set up Parquet + DuckDB (như tài liệu khuyến nghị) để xử lý dữ liệu nhanh và tối ưu bộ nhớ.

### Bước 2: Xây dựng Pipeline Tính Toán Feature (Features Engineering)
- Viết script để tính toán các chỉ số cơ bản từ chuỗi giá: *Momentum, Volatility, Liquidity, Risk* (theo Mục 9).
- Viết hàm chuẩn hóa *Cross-Sectional Normalization* (Z-score tại mỗi ngày t cho từng cổ phiếu để so sánh công bằng).
- **Checklist quan trọng:** Kiểm tra cẩn thận Data Leakage. Đảm bảo tính toán tại ngày `t` không vô tình dùng giá của ngày `t+1`.

### Bước 3: Xây dựng Baseline Model (MVP - Mục 64)
Khoan dùng HMM, Deep Learning hay Fundamentals. Hãy chứng minh luồng logic hoạt động được:
1. **Target:** Tính `FutureReturn_20d` làm nhãn (target).
2. **Regime Detection:** Chạy thử GMM (Gaussian Mixture Model) với 3 regimes dựa trên Return và Volatility của VN-INDEX.
3. **ML Model:** Huấn luyện một mô hình Random Forest hoặc XGBoost đơn giản (Global Model).
4. **Backtest:** Viết hàm Walk-forward testing đơn giản. Chọn Top-5 cổ phiếu có điểm cao nhất mỗi tháng, tính lợi nhuận danh mục.

### Bước 4: Review và Mở rộng (Scale Up)
Một khi MVP chạy từ đầu đến cuối mà không bị lỗi logic:
- Bắt đầu thêm dữ liệu BCTC (Fundamentals), chú ý tuyệt đối quy tắc **Announcement Date** (Mục 14 & 30).
- Chạy thí nghiệm So sánh (Experiment A vs B vs C trong Mục 56): Global ML so với Regime-Aware ML.
- Tích hợp hàm tính Transaction Cost (Phí giao dịch) vào Backtest Engine.
- Sử dụng thư viện `shap` để vẽ biểu đồ giải thích đặc trưng.

### Bước 5: Báo cáo & Trực quan hóa
- Thiết kế Dashboard (Streamlit) hoặc chạy các Jupyter Notebook để xuất ra các bảng biểu (EDA, ML metrics, Portfolio metrics) theo Mục 57 & 58.

---

## 💡 Cảnh báo rủi ro cho bạn
1. **Quá tải dữ liệu (Data Overload):** Dễ nản nếu bạn cố gom tất cả dữ liệu (Vĩ mô, BCTC, Dòng tiền khối ngoại, Sổ lệnh) ngay từ đầu. **Hãy bám chặt vào Mục 70 (Raw Data tối thiểu).**
2. **Sai lệch giá điều chỉnh (Adjusted Price Bug):** Nếu giá adjusted tính sai do gộp nhầm chia tách/cổ tức, mô hình ML sẽ thấy lợi nhuận ảo (ví dụ giá giảm 50% do chia tách nhưng mô hình tưởng lỗ 50%). Hãy kiểm tra tay vài mã (ví dụ FPT, HPG) xem biểu đồ giá có trơn tru không.
3. **Nhìn lén tương lai (Look-ahead Bias):** Lỗi kinh điển. Bất cứ khi nào bạn dùng hàm `shift()` hay `rolling()` trong Pandas, hãy kiểm tra lại 3 lần xem index đã chuẩn chưa.

## Bạn muốn bắt đầu từ đâu?
Tôi có thể giúp bạn viết code cho từng phần. Bạn muốn chúng ta bắt đầu từ việc:
1. Tạo cấu trúc thư mục tự động bằng Python?
2. Viết script tải hoặc mock data cho **Priority A**?
3. Hay viết các hàm tính toán `Feature Engineering` cơ bản trước?
