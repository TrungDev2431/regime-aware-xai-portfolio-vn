# MACRO & EXTERNAL DATA DICTIONARY

**Workstream:** Người 3 — Macro / Foreign Flow / External Data Lead  
**Dự án:** Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market  
**Phiên bản:** v1.0 (Cleaned & Processed Freeze)  
**Ngày cập nhật:** 17/11/2026  

---

## 1. TỔNG QUAN

Tài liệu này chuẩn hóa toàn bộ từ điển dữ liệu, nguồn gốc dữ liệu (data lineage), công thức tính toán và **quy tắc căn lịch chống rò rỉ thông tin tương lai (Look-ahead Leakage)** cho các luồng dữ liệu do **Người 3** phụ trách:
- Chỉ số thị trường tài chính quốc tế (Global Indices)
- Tỷ giá ngoại hối (FX USD/VND)
- Hàng hóa (Commodity - Vàng XAU/USD)
- Lãi suất liên ngân hàng & Trái phiếu Chính phủ Việt Nam (Rates & Yield Curve)
- Kinh tế vĩ mô Point-in-Time (Macro PIT: PMI, CPI, GDP)
- Dòng tiền khối ngoại (Foreign Flow)

---

## 2. QUY TẮC CĂN LỊCH CHỐNG LOOK-AHEAD BIAS (CALENDAR ALIGNMENT)

Đây là quy tắc quan trọng nhất trong nghiên cứu định lượng thị trường tài chính:

```text
       HOSE Phiên T (09:00 - 15:00 GMT+7)
                     ▲
                     │
  ┌──────────────────┴──────────────────┐
  │                                     │
Thị trường Châu Á                  Thị trường Mỹ / Âu
(Nikkei, KOSPI, HSI)               (S&P 500, Dow Jones, Nasdaq, DXY, VXX)
Đóng cửa trước 15:00 GMT+7         Đóng cửa 04:00 - 05:00 GMT+7 (Sáng hôm sau)
         │                                     │
         ▼                                     ▼
   Căn CÙNG NGÀY T                     BẮT BUỘC LAG 1 PHIÊN (T-1)
(ret_nikkei_1d, ret_kospi_1d)       (ret_sp500_lag1_1d, ret_nasdaq_lag1_1d)
```

1. **Thị trường Châu Á (Tokyo, Seoul, Hong Kong):**
   - Đóng cửa vào lúc 13:00 - 15:00 GMT+7, trước hoặc cùng lúc với giờ đóng cửa của Sở Giao dịch Chứng khoán TP.HCM (HOSE).
   - Được phép căn cùng ngày $T$ với thị trường Việt Nam.
2. **Thị trường Mỹ & Toàn cầu (New York, CME):**
   - Phiên giao dịch Mỹ kết thúc vào khoảng 04:00 - 05:00 sáng hôm sau theo giờ Việt Nam. Do đó, tại thời điểm phiên sáng của Việt Nam bắt đầu (09:00), nhà đầu tư chỉ biết kết quả của phiên đóng cửa tối hôm trước.
   - **BẮT BUỘC LAG 1 PHIÊN ($T-1$)** đối với toàn bộ biến số Mỹ: S&P500, Dow Jones, E-mini Nasdaq 100 Futures, Dollar Index (DXY), VXX, Occidental Petroleum (OXY).
3. **Dữ liệu Vĩ mô (PMI, CPI, GDP):**
   - Dữ liệu tháng $M$ chỉ được đưa vào feature panel từ ngày công bố chính thức (**`release_date`**).
   - Tuyệt đối không forward-fill ngược về quá khứ trước `release_date`.

---

## 3. TỪ ĐIỂN DỮ LIỆU ĐẶC TRƯNG (EXTERNAL MARKET FEATURES)

Được lưu tại: `data/processed/external_market_features.parquet` (1.826 dòng, 39 cột, kỳ 2018–2024).

| Tên trường | Kiểu dữ liệu | Đơn vị | Quy tắc căn ngày | Ý nghĩa & Mô tả |
|---|---|---|---|---|
| `datetime` | `datetime64[ns]` | YYYY-MM-DD | Base | Ngày giao dịch chuẩn thị trường Việt Nam |
| `ret_nikkei_1d` | `float64` | Tỷ lệ (0.01 = 1%) | Cùng ngày T | Lợi nhuận 1 phiên của chỉ số Nikkei 225 (Nhật Bản) |
| `ret_nikkei_5d` | `float64` | Tỷ lệ | Cùng ngày T | Lợi nhuận 5 phiên của chỉ số Nikkei 225 |
| `ret_kospi_1d` | `float64` | Tỷ lệ | Cùng ngày T | Lợi nhuận 1 phiên của chỉ số KOSPI (Hàn Quốc) |
| `ret_kospi_5d` | `float64` | Tỷ lệ | Cùng ngày T | Lợi nhuận 5 phiên của chỉ số KOSPI |
| `ret_hsi_1d` | `float64` | Tỷ lệ | Cùng ngày T | Lợi nhuận 1 phiên của chỉ số Hang Seng (Hong Kong) |
| `ret_hsi_5d` | `float64` | Tỷ lệ | Cùng ngày T | Lợi nhuận 5 phiên của chỉ số Hang Seng |
| `ret_sp500_lag1_1d` | `float64` | Tỷ lệ | **Lag T-1** | Lợi nhuận 1 phiên của S&P 500 phiên trước đó |
| `ret_sp500_lag1_5d` | `float64` | Tỷ lệ | **Lag T-1** | Lợi nhuận 5 phiên của S&P 500 |
| `vol_sp500_lag1_20d` | `float64` | Độ lệch chuẩn | **Lag T-1** | Độ biến động lịch sử lăn 20 phiên của S&P 500 |
| `ret_dji_lag1_1d` | `float64` | Tỷ lệ | **Lag T-1** | Lợi nhuận 1 phiên của Dow Jones Industrial Average |
| `ret_nasdaq_lag1_1d`| `float64` | Tỷ lệ | **Lag T-1** | Lợi nhuận 1 phiên của Hợp đồng tương lai Nasdaq 100 (`NQ=F`) |
| `dxy_lag1_close` | `float64` | Điểm | **Lag T-1** | Điểm số chỉ số sức mạnh đồng USD (US Dollar Index) |
| `ret_dxy_lag1_1d` | `float64` | Tỷ lệ | **Lag T-1** | Biến động 1 phiên của Dollar Index |
| `ret_vxx_lag1_1d` | `float64` | Tỷ lệ | **Lag T-1** | Biến động 1 phiên của chỉ số đo lường tâm lý sợ hãi VXX |
| `ret_oxy_lag1_1d` | `float64` | Tỷ lệ | **Lag T-1** | Biến động 1 phiên của Occidental Petroleum (Proxy giá Dầu mỏ) |
| `usdvnd_rate` | `float64` | VND | PIT (Backward) | Tỷ giá giao ngay USD/VND tại Việt Nam |
| `ret_usdvnd_1d` | `float64` | Tỷ lệ | PIT | Biến động tỷ giá USD/VND 1 ngày |
| `ret_usdvnd_20d` | `float64` | Tỷ lệ | PIT | Biến động tỷ giá USD/VND 20 ngày (1 tháng) |
| `gold_price` | `float64` | USD/oz | PIT (Backward) | Giá vàng thế giới giao ngay (XAU/USD) |
| `ret_gold_1d` | `float64` | Tỷ lệ | PIT | Biến động giá vàng 1 ngày |
| `ret_gold_20d` | `float64` | Tỷ lệ | PIT | Biến động giá vàng 20 ngày |
| `rate_overnight` | `float64` | %/năm | PIT | Lãi suất cho vay qua đêm bình quân liên ngân hàng |
| `rate_change_1d` | `float64` | Điểm % | PIT | Thay đổi tuyệt đối của lãi suất qua đêm trong 1 ngày |
| `rate_volatility_20d`| `float64`| Điểm % | PIT | Độ biến động lãi suất liên ngân hàng lăn 20 phiên |
| `yield_gov_bond_10y`| `float64` | %/năm | PIT | Lợi suất Trái phiếu Chính phủ Việt Nam kỳ hạn 10 năm |
| `yield_curve_10y_overnight` | `float64` | Điểm % | PIT | Độ dốc đường cong lợi suất (10Y - Overnight) |
| `pmi_value` | `float64` | Điểm (0-100) | **Release Date** | Chỉ số Nhà quản trị mua hàng PMI sản xuất Việt Nam |
| `pmi_expansion` | `int64` | 0 hoặc 1 | **Release Date** | Trạng thái PMI: 1 nếu $\ge 50$ (Mở rộng), 0 nếu $< 50$ (Thu hẹp) |
| `pmi_diff_1m` | `float64` | Điểm | **Release Date** | Thay đổi điểm số PMI so với tháng trước |
| `cpi_yoy` | `float64` | % | **Release Date** | Lạm phát CPI Việt Nam so với cùng kỳ năm trước |
| `cpi_diff_1m` | `float64` | Điểm % | **Release Date** | Gia tốc lạm phát (tăng/giảm CPI YoY so với tháng trước) |
| `gdp_growth_yoy` | `float64` | % | **Release Date** | Tăng trưởng GDP thực tế quý so với cùng kỳ |
| `foreign_net_value`| `float64` | VND | Cùng ngày T | Giá trị mua ròng của khối ngoại (Mua - Bán) |
| `foreign_flow_ratio`| `float64` | Tỷ lệ | Cùng ngày T | Tỷ trọng mua ròng / Tổng giá trị giao dịch thị trường |
| `foreign_flow_zscore`| `float64`| Điểm Z | Cùng ngày T | Chuẩn hóa Z-score lăn 20 phiên của dòng tiền ngoại |

---

## 4. BẢN QUYỀN NGUỒN GỐC & XỬ LÝ (DATA LINEAGE)

1. **Chỉ số HSI (Hang Seng Index):**
   - *Phát hiện:* File raw gốc `hsi.parquet` sai nguồn (giá 0.62 - 16.32).
   - *Giải pháp:* Tải lại toàn bộ chuỗi chuẩn từ Yahoo Finance (`^HSI`). Đã xác minh khớp 100%.
2. **Chỉ số KOSPI & Nikkei 225:**
   - *Phát hiện:* File raw gốc bị lệch nhãn ngày +1 từ 2024-03, gây Look-ahead leakage nghiêm trọng.
   - *Giải pháp:* Tải lại toàn bộ chuỗi chuẩn từ Yahoo Finance (`^KS11`, `^N225`). Đã kiểm chứng 0 dòng trùng, 0 dòng cuối tuần.
3. **Chỉ số NASDAQ:**
   - *Phát hiện:* Bản chất là Hợp đồng tương lai E-mini Nasdaq 100 Futures (`NQ=F`) niêm yết trên CME. 197 dòng cuối tuần là các phiên mở cửa sớm tối Chủ nhật giờ Mỹ.
   - *Giải pháp:* Lọc bỏ 197 dòng weekend, chuẩn hóa thành chuỗi giao dịch các ngày trong tuần chuẩn.
4. **Dollar Index (DXY):**
   - *Phát hiện:* Do là chỉ số tiền tệ không có thanh khoản khối lượng, các ô `volume` và `value` bằng 0.
   - *Giải pháp:* Đổi toàn bộ sang `NaN` theo nguyên tắc `0 != missing`.
5. **Lãi suất liên ngân hàng (`rate_lsqd`):**
   - *Phát hiện:* Đơn vị là %, việc dùng `pct_change` gây ra 271 điểm dị thường ảo do chia cho số gần 0.
   - *Giải pháp:* Chuyển sang tính biến động tuyệt đối (điểm %) và đơn vị basis points (bps).

---

## 5. KẾT QUẢ KIỂM SOÁT CHẤT LƯỢNG (QC SUMMARY)

Toàn bộ 16 file cleaned và processed đã vượt qua đợt kiểm thử chất lượng nghiêm ngặt (xem chi tiết tại [qc/macro_external_qc.csv](file:///d:/regime-aware-xai-portfolio-vn/qc/macro_external_qc.csv) và [qc/final_macro_external_qc.json](file:///d:/regime-aware-xai-portfolio-vn/qc/final_macro_external_qc.json)):
- **Tỷ lệ trùng ngày (Duplicate dates):** 0% (Hoàn toàn không có ngày trùng).
- **Tính đơn điệu (Monotonic increasing):** 100% các chuỗi thời gian tăng dần liên tục.
- **Dòng cuối tuần (Weekend rows):** Đã loại bỏ 100% (0 dòng weekend).
- **Sẵn sàng tích hợp:** Đã bàn giao đầy đủ cho Người 4 để ghép vào Research Panel v1.0.
