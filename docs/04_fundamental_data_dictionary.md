# Fundamental Data Dictionary

**Dataset Path:** `data/features/fundamental_features.parquet`
**Format:** Parquet
**Level of Granularity:** Ticker - Period (Quarter/Year)

## 1. Meta / Identifiers

| Tên Cột | Kiểu Dữ Liệu | Mô Tả (Description) |
|---|---|---|
| `ticker` | String | Mã chứng khoán (VD: FPT, HPG). |
| `period_end` | Date | Ngày kết thúc kỳ kế toán (VD: 2024-03-31 cho Quý 1). |
| `available_date` | Date | Ngày báo cáo chính thức được coi là "công bố" ra công chúng. Được tính bằng `period_end` + lag (45 ngày đối với Quý, 90 ngày đối với Năm). Đây là mốc thời gian an toàn tuyệt đối (Point-in-Time) để đưa vào mô hình nhằm tránh nhìn trước tương lai (Look-ahead bias). |

## 2. Income Statement (Kết quả Kinh doanh)

| Tên Cột | Mô Tả | Nguồn CafeF Mapping |
|---|---|---|
| `net_revenue` | Doanh thu thuần | 3. Doanh thu thuần về bán hàng và cung cấp dịch vụ |
| `cogs` | Giá vốn hàng bán | 4. Giá vốn hàng bán |
| `gross_profit` | Lợi nhuận gộp | 5. Lợi nhuận gộp về bán hàng... |
| `operating_profit` | Lợi nhuận từ HĐKD | 11. Lợi nhuận thuần từ hoạt động kinh doanh |
| `net_income` | Lợi nhuận sau thuế | 18. Lợi nhuận sau thuế thu nhập doanh nghiệp |
| `net_income_parent` | LNST của cổ đông CTM | 19. Lợi nhuận sau thuế công ty mẹ |
| `eps` | Lãi cơ bản trên cổ phiếu | 21. Lãi cơ bản trên cổ phiếu(*) |

*(Lưu ý: Đối với nhóm Ngân hàng/Tài chính, hiện tại chưa được ánh xạ (map) chi tiết nên sẽ bị NaN ở một số trường Doanh thu thuần thông thường).*

## 3. Balance Sheet (Cân đối Kế toán)

| Tên Cột | Mô Tả | Nguồn CafeF Mapping |
|---|---|---|
| `total_assets` | Tổng tài sản | TỔNG CỘNG TÀI SẢN |
| `current_assets` | Tổng tài sản ngắn hạn | A- TÀI SẢN NGẮN HẠN |
| `cash_and_equivalents`| Tiền & Tương đương tiền | I. Tiền và các khoản tương đương tiền |
| `total_liabilities` | Tổng nợ phải trả | C. NỢ PHẢI TRẢ |
| `total_equity` | Tổng Vốn chủ sở hữu | D.VỐN CHỦ SỞ HỮU / I. Vốn chủ sở hữu |
| `share_capital` | Vốn góp của chủ sở hữu | 1. Vốn góp của chủ sở hữu |

## 4. Cash Flow (Lưu chuyển Tiền tệ)

| Tên Cột | Mô Tả | Nguồn CafeF Mapping |
|---|---|---|
| `cfo` | Dòng tiền HĐ Kinh doanh | Lưu chuyển tiền thuần từ hoạt động kinh doanh |
| `cfi` | Dòng tiền HĐ Đầu tư | Lưu chuyển tiền thuần từ hoạt động đầu tư |
| `cff` | Dòng tiền HĐ Tài chính | Lưu chuyển tiền thuần từ hoạt động tài chính |
| `net_cash_flow` | Lưu chuyển tiền thuần trong kỳ| Lưu chuyển tiền thuần trong kỳ |

## 5. Derived Features & Ratios (Các chỉ số tính toán phái sinh)

Đây là các biến số được script `s03_calculate_features.py` tự động tính toán từ các số liệu gốc.

| Tên Cột | Mô Tả Kỹ Thuật | Ý Nghĩa / Công Thức |
|---|---|---|
| `{item}_ttm` | Trailing Twelve Months | Tính tổng 4 quý gần nhất của các chỉ tiêu Flow (ví dụ `net_income_ttm`). Yêu cầu 4 quý liên tiếp không đứt gãy. |
| `ROE_ttm` | Return on Equity (TTM) | `= net_income_ttm / Trung bình(total_equity hiện tại, total_equity 4 quý trước)` |
| `ROA_ttm` | Return on Assets (TTM) | `= net_income_ttm / Trung bình(total_assets hiện tại, total_assets 4 quý trước)` |
| `current_ratio` | Hệ số Thanh toán ngắn hạn| `= current_assets / current_liabilities` |
| `debt_to_equity` | Hệ số Nợ trên Vốn | `= total_liabilities / total_equity` |
| `shares_outstanding`| Số lượng CP lưu hành | `= share_capital / 10,000` (Chia cho mệnh giá 10k VND). |

## 6. Known Limitations (Hạn chế)
- Ngân hàng, Bảo hiểm và Chứng khoán (Ví dụ: ACB, CTG, BID, BVH...) sử dụng mẫu báo cáo tài chính riêng biệt của khối Tài chính. Do đó các trường như `net_revenue` hiện đang bị khuyết (NaN) ở nhóm này. Để sửa, có thể mở file `config/fundamental_column_map.yaml` và map thêm cụm từ "Thu nhập lãi thuần" cho ngân hàng vào `net_revenue`.
- `available_date` đang sử dụng luật định (Regulatory lag) là cách tính Point-in-Time an toàn nhất, nhưng không phản ánh việc một số công ty nộp BCTC sớm hơn quy định.
