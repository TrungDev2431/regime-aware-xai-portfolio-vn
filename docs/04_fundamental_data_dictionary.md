# Fundamental Data Dictionary

**Dataset Path:** `data/processed/fundamental_pit.parquet` (đồng thời xuất tại `data/features/fundamental_features.parquet`)  
**Format:** Parquet  
**Level of Granularity:** (ticker, fiscal_period / period_end)  
**Time Coverage:** 2016Q4 – 2024Q4 (1.617 records, trong đó 1.568 records thuộc cửa sổ phân tích 2017Q1–2024Q4 của đủ 49 mã)

---

## 1. Meta & Identifiers

| Tên Cột | Kiểu Dữ Liệu | Mô Tả (Description) |
|---|---|---|
| `ticker` | String | Mã cổ phiếu (49 mã VN30 lịch sử, viết hoa). |
| `statement_type` | String | Phân loại mẫu báo cáo tài chính: `corporate` (33), `bank` (14), `insurance` (1), `securities` (1). |
| `fiscal_period` | String | Kỳ tài chính chuẩn định dạng `YYYYQn` (VD: `2024Q1`, `2024Q4`). |
| `period_end` | Date (datetime64[ns]) | Ngày kết thúc kỳ kế toán (VD: `2024-03-31` cho Q1, `2024-12-31` cho Q4). |
| `available_date` | Date (datetime64[ns]) | Ngày báo cáo chính thức có hiệu lực sử dụng trong mô hình định lượng. Được tính bảo thủ bằng `period_end + 45 days` (đối với quý) để triệt tiêu hoàn toàn rủi ro nhìn trước tương lai (Look-ahead bias). |
| `date_source` | String | Nguồn gốc ngày khả dụng: `regulatory_lag`. |
| `share_capital_source` | String | Nguồn gốc vốn điều lệ: `reported` (lấy từ BCTC gốc) hoặc `ffill` (nội suy tiến từ kỳ quá khứ gần nhất $\le 4$ quý). |
| `share_capital_invalid` | Boolean | Cờ đánh dấu dòng có vốn điều lệ bất thường từ nguồn thô (VD: $\ge 99.9\%$ vốn chủ sở hữu). |
| `n_masked_spikes` | Integer | Số lượng chỉ tiêu bị khử do đột biến nguồn dị thường (so với giá trị hợp lệ trước đó). |
| `n_filled_from_summary` | Integer | Số lượng chỉ tiêu cốt lõi doanh nghiệp được bù đắp từ nguồn tóm tắt CafeF. |

---

## 2. Báo cáo Kết quả Kinh doanh (Income Statement)

| Tên Cột | Mô Tả | Nhóm Áp Dụng | Đơn Vị |
|---|---|---|:---:|
| `net_revenue` | Doanh thu thuần bán hàng & CCDV | `corporate` | VND |
| `cogs` | Giá vốn hàng bán | `corporate` | VND |
| `gross_profit` | Lợi nhuận gộp | `corporate` | VND |
| `financial_income` | Doanh thu hoạt động tài chính | `corporate` | VND |
| `financial_expenses` | Chi phí tài chính | `corporate` | VND |
| `interest_expenses` | Chi phí lãi vay | `corporate` | VND |
| `operating_profit` | Lợi nhuận thuần từ HĐKD | `corporate` | VND |
| `profit_before_tax` | Tổng lợi nhuận kế toán trước thuế | Toàn bộ 49 mã | VND |
| `net_income` | Lợi nhuận sau thuế TNDN | Toàn bộ 49 mã | VND |
| `net_income_parent` | LNST của cổ đông công ty mẹ | Toàn bộ 49 mã | VND |
| `bank_total_income` | Tổng doanh thu hoạt động ngân hàng | `bank` | VND |
| `bank_total_expenses` | Tổng chi phí hoạt động ngân hàng | `bank` | VND |
| `insurance_premium` | Thu phí bảo hiểm gốc | `insurance` | VND |
| `insurance_profit` | Lợi nhuận gộp kinh doanh bảo hiểm | `insurance` | VND |

*(Quy tắc: Các trường không áp dụng cho nhóm ngành tài chính/ngân hàng được gán `NaN`, tuyệt đối không gán `0`).*

---

## 3. Bảng Cân đối Kế toán (Balance Sheet)

| Tên Cột | Mô Tả | Nhóm Áp Dụng | Đơn Vị |
|---|---|---|:---:|
| `total_assets` | Tổng cộng tài sản | Toàn bộ 49 mã | VND |
| `current_assets` | Tài sản ngắn hạn | `corporate`, `securities`, `insurance` | VND |
| `total_liabilities` | Tổng nợ phải trả | Toàn bộ 49 mã (ngân hàng = tài sản − vốn CSH) | VND |
| `current_liabilities` | Nợ ngắn hạn | `corporate`, `securities`, `insurance` | VND |
| `total_equity` | Tổng vốn chủ sở hữu (hoặc Vốn & các quỹ) | Toàn bộ 49 mã | VND |
| `share_capital` | Vốn góp của chủ sở hữu (vốn điều lệ sạch) | Toàn bộ 49 mã | VND |
| `customer_loans` | Dư nợ tiền cho vay khách hàng | `bank` | VND |
| `customer_deposits` | Tiền gửi của khách hàng | `bank` | VND |
| `investment_securities` | Chứng khoán đầu tư | `bank` | VND |

---

## 4. Báo cáo Lưu chuyển Tiền tệ (Cash Flow)

| Tên Cột | Mô Tả | Nhóm Áp Dụng | Đơn Vị |
|---|---|---|:---:|
| `cfo` | Lưu chuyển tiền thuần từ HĐKD | `corporate` | VND |
| `cfi` | Lưu chuyển tiền thuần từ HĐ Đầu tư | `corporate` | VND |
| `cff` | Lưu chuyển tiền thuần từ HĐ Tài chính | `corporate` | VND |
| `net_cash_flow` | Lưu chuyển tiền thuần trong kỳ | `corporate` | VND |

---

## 5. Chỉ số Tài chính Phái sinh (Derived Features & Accounting Ratios)

| Tên Cột | Mô Tả Kỹ Thuật | Công Thức / Cơ Chế Tính Toán |
|---|---|---|
| `{flow_item}_ttm` | Trailing Twelve Months | Tổng trượt 4 quý liên tiếp (chỉ tính khi khoảng cách giữa 4 kỳ liên tục từ 265–285 ngày). |
| `shares_outstanding` | Số lượng CP lưu hành ước tính | `= share_capital / 10.000` (Mệnh giá quy định tại Việt Nam là 10.000 VND). |
| `total_equity_avg` | Vốn CSH bình quân 1 năm | `= (total_equity + total_equity_lag4) / 2` (lag 4 quý, khoảng cách 360–370 ngày). |
| `total_assets_avg` | Tổng tài sản bình quân 1 năm | `= (total_assets + total_assets_lag4) / 2` (lag 4 quý, khoảng cách 360–370 ngày). |
| `ROE_ttm` | Tỷ suất sinh lời trên vốn CSH (TTM) | `= safe_div(net_income_ttm, total_equity_avg)`. |
| `ROA_ttm` | Tỷ suất sinh lời trên tổng tài sản (TTM) | `= safe_div(net_income_ttm, total_assets_avg)`. |
| `gross_margin_ttm` | Biên lợi nhuận gộp | `= safe_div(gross_profit_ttm, net_revenue_ttm)` (`corporate`, `securities`). |
| `operating_margin_ttm` | Biên lợi nhuận hoạt động | `= safe_div(operating_profit_ttm, net_revenue_ttm)` (`corporate`, `securities`). |
| `net_margin_ttm` | Biên lợi nhuận ròng | `= safe_div(net_income_ttm, net_revenue_ttm)` (Bank: `= safe_div(net_income_ttm, bank_total_income_ttm)`). |
| `eps_ttm` | Thu nhập trên mỗi cổ phiếu TTM | `= safe_div(net_income_ttm, shares_outstanding)`. |
| `book_value_per_share` | Giá trị sổ sách mỗi cổ phiếu | `= safe_div(total_equity, shares_outstanding)`. |
| `debt_to_equity` | Tỷ số Nợ trên Vốn CSH | `= safe_div(total_liabilities, total_equity)`. |
| `debt_to_assets` | Tỷ số Nợ trên Tổng tài sản | `= safe_div(total_liabilities, total_assets)`. |
| `equity_to_assets` | Tỷ số Vốn CSH trên Tổng tài sản | `= safe_div(total_equity, total_assets)`. |
| `current_ratio` | Tỷ số thanh toán hiện hành | `= safe_div(current_assets, current_liabilities)` (chỉ áp dụng corporate). |
| `interest_coverage` | Khả năng chi trả lãi vay | `= safe_div(operating_profit_ttm, interest_expenses_ttm.abs())` (`corporate`). |
| `loan_to_deposit` | Tỷ lệ Dư nợ / Tiền gửi (LDR) | `= safe_div(customer_loans, customer_deposits)` (chỉ áp dụng ngân hàng). |
| `cfo_to_net_income_ttm` | Chất lượng dòng tiền HĐKD | `= safe_div(cfo_ttm, net_income_ttm)`. |
| `ocf_to_assets` | Tỷ suất dòng tiền trên tài sản | `= safe_div(cfo_ttm, total_assets_avg)`. |
| `free_cash_flow_ttm` | Dòng tiền tự do TTM | `= cfo_ttm + cfi_ttm` (`corporate`, `securities`; Bank/Insurance = NaN). |
| `fcf_margin_ttm` | Biên dòng tiền tự do | `= safe_div(free_cash_flow_ttm, net_revenue_ttm)`. |
| `revenue_growth_yoy` | Tăng trưởng doanh thu quý YoY | So sánh quý $t$ với quý $t-4$ (Bank dùng `bank_total_income`, Insurance dùng `insurance_premium`). |
| `revenue_ttm_growth_yoy` | Tăng trưởng doanh thu TTM YoY | So sánh doanh thu trượt 4 quý so với cùng kỳ năm trước. |
| `net_income_growth_yoy` | Tăng trưởng lợi nhuận ròng YoY | `= safe_div(net_income - lag4, lag4)` (chỉ tính khi mẫu số kỳ trước $> 0$). |
| `net_income_ttm_growth_yoy` | Tăng trưởng LNST TTM YoY | So sánh LNST trượt 12 tháng với cùng kỳ năm trước. |
| `eps_growth_yoy` | Tăng trưởng EPS TTM YoY | So sánh EPS TTM với cùng kỳ năm trước. |
| `asset_growth_yoy` | Tăng trưởng Tổng tài sản YoY | So sánh Tổng tài sản quý hiện tại với cùng kỳ năm trước. |
| `equity_growth_yoy` | Tăng trưởng Vốn CSH YoY | So sánh Vốn chủ sở hữu quý hiện tại với cùng kỳ năm trước. |
| `log_total_assets` | Quy mô tài sản kế toán | `= np.log(total_assets)` khi `total_assets > 0`. |

*(Lưu ý về `safe_div`: Mọi mẫu số $\le 0$ hoặc thiếu dữ liệu đều cho kết quả `NaN`, không sinh ra `inf` hoặc giá trị âm méo mó).*

---

## 6. Bảng Định giá Hàng ngày (Daily Valuation PIT — `valuation_pit.parquet`)

**Dataset Path:** `data/processed/valuation_pit.parquet`  
**Level of Granularity:** (date, ticker)

| Tên Cột | Mô Tả Kỹ Thuật | Nhóm Ngành Áp Dụng |
|---|---|---|
| `close_unadjusted` | Giá đóng cửa thực tế chưa điều chỉnh tại ngày giao dịch $t$ | Toàn bộ 49 mã |
| `market_cap` | Vốn hóa thị trường `= shares_outstanding * close_unadjusted` | Toàn bộ 49 mã |
| `log_market_cap` | Quy mô vốn hóa logarit `= log(market_cap)` | Toàn bộ 49 mã |
| `enterprise_value` | Giá trị doanh nghiệp `= market_cap + total_liabilities - cash` | `corporate`, `securities` (Bank/Insurance = NaN) |
| `PE` | Tỷ số Giá / Lợi nhuận `= safe_div(market_cap, net_income_ttm)` | Toàn bộ 49 mã (chỉ tính khi LNST TTM $> 0$) |
| `PB` | Tỷ số Giá / Giá trị sổ sách `= safe_div(market_cap, total_equity)` | Toàn bộ 49 mã |
| `PS` | Tỷ số Giá / Doanh thu `= safe_div(market_cap, net_revenue_ttm)` | `corporate`, `securities` (Bank/Insurance = NaN) |
| `EV_EBITDA` | Tỷ số EV / Lợi nhuận HĐKD `= safe_div(enterprise_value, operating_profit_ttm)` | `corporate` (Bank/Insurance = NaN) |
| `earnings_yield` | Tỷ suất lợi nhuận trên giá `= safe_div(net_income_ttm, market_cap)` | Toàn bộ 49 mã |
| `book_to_market` | Tỷ lệ Giá trị sổ sách / Thị giá `= safe_div(total_equity, market_cap)` | Toàn bộ 49 mã |
| `sales_to_price` | Doanh thu trên thị giá `= safe_div(net_revenue_ttm, market_cap)` | `corporate`, `securities` (Bank/Insurance = NaN) |
| `FCF_yield` | Tỷ suất Dòng tiền tự do `= safe_div(free_cash_flow_ttm, market_cap)` | `corporate`, `securities` (Bank/Insurance = NaN) |
| `stale_fundamental` | Cờ cảnh báo BCTC cũ quá 365 ngày (`date - available_date > 365 days`) | Toàn bộ 49 mã |

---

## 6. Validation & Known Limitations

1. **Quy tắc ngày khả dụng (Regulatory Lag):**
   - Đang áp dụng trễ luật định 45 ngày sau khi kết thúc quý (`period_end + 45 days`). Đây là giải pháp bảo thủ, an toàn nhất về mặt định lượng để triệt tiêu look-ahead bias khi thị trường Việt Nam không có cơ sở dữ liệu ngày công bố chính xác lịch sử.
2. **Khối Định chế Tài chính:**
   - Ngân hàng, Bảo hiểm, Chứng khoán có đặc thù tài chính khác biệt so với doanh nghiệp phi tài chính. Các chỉ tiêu doanh thu công nghiệp (`net_revenue`), chi phí vốn (`cogs`), thanh khoản ngắn hạn (`current_ratio`) được đặt là `NaN` theo chuẩn thiết kế. Người 4 và nhóm ML khi xây dựng feature cần nhóm theo `statement_type` hoặc chọn đặc trưng tương thích.
3. **Số lượng cổ phiếu lưu hành tái lập:**
   - `shares_outstanding` được tái lập trực tiếp từ Vốn điều lệ (`share_capital / 10.000`). Phương pháp này khớp $\ge 95\%$ với khối lượng niêm yết chính thức, nhưng có thể phản ánh chậm hơn 1–2 tháng so với ngày chốt quyền chia cổ tức bằng cổ phiếu (do doanh nghiệp cần thời gian xin giấy phép thay đổi ĐKKD để tăng vốn điều lệ).
