# Fundamental Data Source Audit

## 1. Mục tiêu
Xác định nguồn cung cấp dữ liệu báo cáo tài chính (BCTC) phù hợp để xây dựng bộ dữ liệu PIT (Point-in-Time) cho universe 49 mã VN30 lịch sử từ năm 2017 đến 2024.

## 2. Các nguồn đã thử nghiệm

### 2.1 Thư viện `vnstock` (SSI / TCBS API Wrapper) - THẤT BẠI
- **Lý do:** Kể từ đầu năm 2024, các công ty chứng khoán (như SSI, TCBS) đã cập nhật hệ thống chặn bot của Cloudflare (trả về lỗi 403 Forbidden kèm Captcha). Điều này khiến các thư viện open-source dựa trên public API (như `vnstock` nguyên bản và `vnstock3`) hoàn toàn bị tê liệt, không thể truy cập dữ liệu. Ngoài ra, phiên bản `vnstock3` hiện tại bị lỗi cài đặt do phụ thuộc vào thư viện `vnai` đã bị xóa khỏi PyPI.
- **Kết luận:** **Loại bỏ hoàn toàn**.

### 2.2 API của Simplize / Fireant - THẤT BẠI
- **Lý do:** Yêu cầu Authorization Bearer token (401 Unauthorized) hoặc cấu trúc URL/hệ thống đã thay đổi (404 Not Found), không thể truy cập ẩn danh liên tục để cào lượng lớn dữ liệu.
- **Kết luận:** **Loại bỏ**.

### 2.3 Web CafeF (Scraping bằng Playwright) - ĐỀ XUẤT
- **Coverage:** CafeF lưu trữ dữ liệu BCTC rất sâu (từ trước 2017), có đủ các bảng (CĐKT, KQKD, LCTT).
- **Reliability:** Dữ liệu báo chí tài chính tiêu chuẩn, công khai.
- **Cách thức lấy:** Trang web sử dụng cấu trúc DOM ẩn hoặc AJAX loading. Ta cần sử dụng **Playwright** (trình duyệt headless) mô phỏng người dùng thật để mở trang web, chờ bảng dữ liệu xuất hiện và bóc tách cấu trúc HTML bằng `BeautifulSoup` và `pandas`.
- **Kết luận:** **Sử dụng làm nguồn chính duy nhất khả thi hiện tại**.

## 3. Chốt phương án
- **Nguồn chính:** CafeF (giao diện BCTC tổng hợp).
- **Công cụ thực thi:** `playwright`, `bs4`, `pandas`.
- **Hành động tiếp theo:** Viết script `s01_crawl_raw_playwright.py` tự động hóa việc mở URL CafeF, lấy đủ 3 bảng và ghi lại thành dữ liệu Raw (file `.parquet`). Mọi thao tác đều phải idempotent và có Manifest theo đúng Master Plan.
