# BÁO CÁO TIẾN ĐỘ DỰ ÁN DATA MINING - CẬP NHẬT KẾT QUẢ THU THẬP BCTC

**Ngày cập nhật:** 09/10/2026
**Trạng thái:** Hoàn thành xuất sắc Phase 1 & Phase 2 (Thu thập dữ liệu thô). Chuẩn bị bước vào Phase 3 (Chuẩn hóa).

---

## 1. CÁC CÔNG VIỆC ĐÃ HOÀN THÀNH

### Phase 1: Đánh giá và Chọn nguồn Dữ liệu (Source Audit)
- **Thực trạng ban đầu:**
  - `vnstock` bị lỗi do API nội bộ của TCBS/SSI đã bị chặn bởi hệ thống Cloudflare (Lỗi 403 Forbidden / 401 Unauthorized).
  - Các Public API khác (Simplize, Fireant) cũng áp dụng cơ chế xác thực hoặc chống bot khắt khe, không thể truy xuất tự động.
- **Giải pháp đưa ra & Đã chốt:**
  - Chuyển hướng sang xây dựng **Custom Crawler** nhắm vào nguồn **CafeF**, lấy dữ liệu thông qua giả lập trình duyệt (Headless Browser - Playwright) để vượt qua các cơ chế chống bot.
  - Báo cáo chi tiết quá trình đánh giá đã được lập tại: `docs/fundamental_source_audit.md`.

### Phase 2: Triển khai Cào dữ liệu Thô (Crawl Raw)
- **Xây dựng hệ thống Crawler tự động:**
  - Lập trình class `CafeFCrawler` (`src/fundamental/crawler.py`) ứng dụng Playwright và BeautifulSoup.
  - Xử lý các vấn đề kỹ thuật phức tạp của trang CafeF: Tự động click nút "Xem dữ liệu trước", tự động chờ tải trang AJAX, tự xử lý loại bỏ các cột dữ liệu bị trùng lặp do phân trang của CafeF.
- **Cơ chế quản lý tải dữ liệu thông minh (Idempotency & Manifest):**
  - Viết luồng `scripts/s01_crawl_raw.py` duyệt qua danh sách **49 mã cổ phiếu** (bao gồm VN30 hiện tại và các mã VN30 lịch sử như FLC, ROS, HAG...).
  - Quản lý quá trình tải bằng file `_MANIFEST.json` (ghi nhận số lượng dòng, file path, thời gian, và hash SHA256 bảo vệ toàn vẹn dữ liệu). Cơ chế này giúp tự động "skip" các mã đã tải thành công nếu phải chạy lại.
- **Kết quả thực thi toàn hệ thống:**
  - Quá trình chạy ngầm qua đêm (`/goal`) đã **HOÀN TẤT**.
  - **Số lượng:** Thu thập thành công **145 file `.parquet`** (bao gồm 3 loại: Kết quả kinh doanh, Cân đối kế toán, Lưu chuyển tiền tệ).
  - **Độ sâu dữ liệu:** Lấy được lịch sử tối đa của CafeF (thường từ 60-80 quý, lùi về tận năm 2006-2007 tùy mã).
  - **Tỷ lệ thành công:** **98.6%** (145/147 file). Toàn bộ dữ liệu nằm an toàn trong thư mục `data/raw`.

---

## 2. CÁC VẤN ĐỀ CÒN TỒN ĐỌNG (CẦN QUYẾT ĐỊNH)

Quá trình cào dữ liệu có **2 file** không thành công (trên tổng số 147 tác vụ):
1. **BVH (Lưu chuyển tiền tệ):** Không có dữ liệu hiển thị trên trang CafeF (Trống).
2. **KDH (Lưu chuyển tiền tệ):** Bị lỗi Timeout trong quá trình mô phỏng click chuột (có thể do kết nối máy chủ CafeF lúc đó bị chậm).

**Hướng giải quyết đề xuất:** 
- Tạm thời bỏ qua 2 lỗi nhỏ lẻ này để đi tiếp vào xử lý dữ liệu. KDH có thể dùng lệnh chạy lại riêng rẽ sau nếu cần. Dữ liệu vắng mặt sẽ được tự động xử lý bởi hàm điền Khuyết (NaN) ở bước sau.

---

## 3. KẾ HOẠCH TIẾP THEO (PHASE 3 - CHUẨN HÓA DỮ LIỆU)

Dữ liệu hiện tại là dạng bảng thô nguyên bản của CafeF (Tên chỉ tiêu bằng tiếng Việt, có dấu, không theo chuẩn). Phase tiếp theo cần thực hiện:

- [ ] **3.1 Lập Map Cột (Column Mapping):** 
      Xây dựng file `config/fundamental_column_map.yaml` để map các chỉ tiêu tiếng Việt của CafeF (VD: "Lợi nhuận sau thuế của cổ đông công ty mẹ") thành các biến chuẩn tiếng Anh để đưa vào mô hình (VD: `net_income`, `total_assets`, `revenue`).
- [ ] **3.2 Viết `s02_standardize.py`:**
      Script để đổi tên cột, ép kiểu dữ liệu chuỗi (String) về kiểu số (Float/Int).
- [ ] **3.3 Khớp Thời gian công bố (Look-ahead bias):**
      Tính toán và gắn chính xác mốc thời gian (lag) dữ liệu có sẵn trên thị trường theo quy tắc lag 45 ngày (Quý) hoặc 90 ngày (Năm) dựa vào `config`.
- [ ] **3.4 Xử lý Missing Values (NaN):**
      Xử lý hoặc điền khuyết các dữ liệu trống (Forward Fill hoặc điền 0 tùy tính chất chỉ tiêu).
- [ ] **3.5 Chốt Output:**
      Đưa dữ liệu đã chuẩn hóa sạch sẽ 100% ra thư mục `data/processed` sẵn sàng cho Phase 4 (Tính Ratio & Đánh điểm).
