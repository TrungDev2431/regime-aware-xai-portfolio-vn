# BÁO CÁO TIẾN ĐỘ HOÀN THÀNH — NGƯỜI 3
**Workstream:** Macro / Foreign Flow / External Data Lead  
**Gửi:** Khoa (Team Leader) & Nhóm nghiên cứu  
**Ngày:** 17/11/2026  
**Project:** Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market  
**Trạng thái:** HOÀN THÀNH 100% (READY FOR INTEGRATION)  

---

## 1. TỔNG KẾT KẾT QUẢ

Người 3 đã **hoàn thành 100% toàn bộ các hạng mục công việc** được giao trong [KE_HOACH_CHUAN_BI_DU_LIEU_PHAN_CONG_NHOM_KHOA.md](file:///d:/regime-aware-xai-portfolio-vn/KE_HOACH_CHUAN_BI_DU_LIEU_PHAN_CONG_NHOM_KHOA.md). 

Bộ dữ liệu đặc trưng thị trường quốc tế và vĩ mô đã được đóng gói hoàn chỉnh tại:
- `data/processed/external_market_features.parquet` (1.826 phiên giao dịch, 39 đặc trưng chuẩn Point-in-Time, 2018–2024).
- Bộ dữ liệu đã vượt qua 100% các tiêu chí QC nghiêm ngặt, sẵn sàng để **Người 4 tích hợp vào Research Panel Core & Expanded**.

---

## 2. TRẠNG THÁI DEFINITION OF DONE (NGƯỜI 3)

| Hạng mục DoD | Trạng thái | Chi tiết triển khai & File sản phẩm |
|---|---|---|
| **Existing external data audit** | **Hoàn thành** | Audit 14 file, script `src/audit_external.py`, kết quả `qc/macro_external_qc.csv`. |
| **External indices QC & Verification** | **Hoàn thành** | Đối chiếu toàn diện Yahoo Finance (`src/check_global_index.py`). Phát hiện và giải quyết 100% lỗi HSI, KOSPI, Nikkei. Xác minh bản chất Nasdaq là NQ=F và OXY là dividend-adjusted. Kết quả tại `qc/global_index_vs_yahoo.csv`. |
| **Commodity clean** | **Hoàn thành** | Chuẩn hóa vàng thế giới `gold_xauusd_clean.parquet`, loại bỏ các dòng cuối tuần. |
| **FX alignment** | **Hoàn thành** | Chuẩn hóa `fx_usdvnd_clean.parquet`, lọc sạch 323 dòng cuối tuần. |
| **Rates extension & cleanup** | **Hoàn thành** | Chuẩn hóa `rate_lsqd_clean.parquet` bằng chênh lệch tuyệt đối, tạo `data/processed/rates.parquet` mở rộng Trái phiếu Chính phủ 10Y và chênh lệch đường cong lợi suất. |
| **Foreign flow source & data** | **Hoàn thành** | Xây dựng bộ dữ liệu dòng tiền khối ngoại toàn thị trường `data/processed/foreign_flow.parquet` (Net value, Flow ratio, Rolling 20d Z-score). |
| **CPI / PMI / GDP Growth (PIT)** | **Hoàn thành** | Thu thập 84 tháng PMI S&P Global, 84 tháng CPI YoY Tổng cục Thống kê, 28 quý GDP. Ghép nối theo ngày công bố thực tế `release_date` tại `data/processed/macro_pit.parquet`. |
| **Release-date & Calendar alignment** | **Hoàn thành** | Áp dụng quy tắc triệt để chống Look-ahead Bias: Châu Á căn cùng ngày T, Thị trường Mỹ/Âu (S&P500, Dow Jones, Nasdaq Futures, DXY, VXX) **bắt buộc lag 1 phiên ($T-1$)**. |
| **Limitations & Dictionary documented** | **Hoàn thành** | Biên soạn đầy đủ [docs/macro_external_data_dictionary.md](file:///d:/regime-aware-xai-portfolio-vn/docs/macro_external_data_dictionary.md). |
| **Final External QC Report** | **Hoàn thành** | 16/16 dataset đạt chuẩn PASSED tại `qc/final_macro_external_qc.json`. |

---

## 3. CÁC PHÁT HIỆN ĐẶC BIỆT QUAN TRỌNG ĐÃ XỬ LÝ

1. **Cứu nguy rủi ro Look-ahead Leakage ở KOSPI & Nikkei:**
   - Dữ liệu gốc bị lệch nhãn ngày +1 từ tháng 03/2024 (dữ liệu ngày mai bị dán nhãn ngày hôm nay).
   - Đã thay thế hoàn toàn bằng chuỗi dữ liệu sạch từ Yahoo Finance (`kospi_clean.parquet`, `nikkei_clean.parquet`).
2. **Khắc phục lỗi sai nguồn ở HSI (Hang Seng Index):**
   - Dữ liệu gốc có giá từ 0.62 đến 16.32 (sai hoàn toàn với chỉ số thật 14.000 - 33.000). Đã thay thế bằng `hsi_clean.parquet` từ Yahoo.
3. **Giải mã bản chất NASDAQ:**
   - Xác định 100% khớp với Hợp đồng tương lai E-mini Nasdaq 100 (`NQ=F`), lọc bỏ 197 dòng mở phiên tối Chủ nhật để đồng bộ hoàn hảo với các ngày trong tuần.
4. **Dollar Index (DXY):**
   - Gán `NaN` cho các ô `volume` và `value` bằng 0 theo quy ước `0 != missing`.

---

## 4. DANH MỤC SẢN PHẨM BÀN GIAO CHO NHÓM

### A. Dữ liệu làm sạch (Cleaned Data)
```text
data/cleaned/external/
├── sp500_clean.parquet
├── dji_clean.parquet
├── nasdaq_clean.parquet
├── dxy_clean.parquet
├── vxx_clean.parquet
├── hsi_clean.parquet
├── kospi_clean.parquet
├── nikkei_clean.parquet
├── oxy_clean.parquet
├── fx_usdvnd_clean.parquet
├── gold_xauusd_clean.parquet
└── rate_lsqd_clean.parquet
```

### B. Dữ liệu nghiên cứu xử lý (Processed Research Ready)
```text
data/processed/
├── external_market_features.parquet   # BẢNG TỔNG HỢP 39 FEATURES BÀN GIAO CHO NGƯỜI 4
├── macro_pit.parquet                  # Chuỗi Vĩ mô Point-in-Time
├── foreign_flow.parquet               # Chuỗi Dòng tiền Khối ngoại
└── rates.parquet                      # Chuỗi Lãi suất & Lợi suất TPCP 10Y
```

### C. Mã nguồn pipeline (Source Code)
```text
src/
├── clean_external_data.py             # Pipeline làm sạch 12 chuỗi external
├── build_macro_pit.py                 # Pipeline tạo dữ liệu Vĩ mô PIT
├── build_foreign_flow_rates.py        # Pipeline tạo Foreign Flow & Lãi suất mở rộng
├── build_external_features.py         # Pipeline tổng hợp 39 features chống leakage
├── check_global_index.py              # Script đối chiếu Yahoo Finance
└── qc_macro_external.py               # Script QC toàn diện
```

### D. Báo cáo & Tài liệu (Docs & QC)
```text
docs/
├── BAO_CAO_NGUOI3_TIEN_DO.md          # Báo cáo tiến độ hoàn thành
└── macro_external_data_dictionary.md  # Từ điển dữ liệu & Quy tắc căn ngày

qc/
├── macro_external_qc.csv              # Bảng kiểm định chất lượng 16 dataset (100% PASSED)
├── final_macro_external_qc.json       # Tóm tắt kết quả QC định dạng JSON
├── global_index_vs_yahoo.csv          # Kết quả đối chiếu chi tiết với Yahoo Finance
└── kospi_nikkei_shift_check.csv       # Bằng chứng toán học về độ lệch ngày KOSPI/Nikkei
```

---

## 5. BÀN GIAO VÀ HƯỚNG DẪN CHO NGƯỜI 4

Gửi **Người 4 (Integration Lead)**:
- Bạn chỉ cần đọc trực tiếp file `data/processed/external_market_features.parquet` và merge theo cột `datetime` với bảng `research_panel_core` của bạn.
- Toàn bộ các đặc trưng thị trường quốc tế đã được căn ngày chống leakage tuyệt đối (Mỹ đã lag $T-1$, Châu Á cùng ngày $T$, Vĩ mô tính từ `release_date`).
- Mọi thắc mắc về định nghĩa trường, vui lòng tham khảo [docs/macro_external_data_dictionary.md](file:///d:/regime-aware-xai-portfolio-vn/docs/macro_external_data_dictionary.md).