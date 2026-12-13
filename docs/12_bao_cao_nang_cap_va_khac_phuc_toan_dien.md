# BÁO CÁO NÂNG CẤP & KHẮC PHỤC TOÀN DIỆN (P0 / P1 / P2) — WORKSTREAM NGƯỜI 2

- **Dự án:** *Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market*
- **Workstream:** Người 2 — Fundamental / Shares / Daily Valuation Lead
- **Ngày hoàn thành:** 14/12/2026
- **Phiên bản Dataset:** `v2.0` (`schema_version = 2.0`)
- **Trạng thái:** ✅ **ĐẠT CHUẨN NGHIÊN CỨU ĐỊNH LƯỢNG (RESEARCH-GRADE — 42/42 TESTS PASS, RUFF 0 ERRORS, REPRODUCIBLE 100%)**

---

## 1. BẢNG TỔNG HỢP SO SÁNH TRƯỚC VS SAU KHI NÂNG CẤP

| Hạng mục Kiểm định | Mức độ | Trước Nâng cấp (`v1.0`) | Sau Nâng cấp (`v2.0`) | Giải pháp Đã Triển khai |
|---|:---:|---|---|---|
| **1. Giá Unadjusted & Double-Dilution** | 🔴 **P0** | Dùng `01_stock_vn30_orig_unadjusted` của Khoa (thực tế là giá đã điều chỉnh từ Alpha Platform) $\to$ FPT 2018 bị ép P/E = **2,32**, HPG 2018 P/E = **2,03** | Crawl giá đóng cửa **thực sự chưa điều chỉnh** (`GiaDongCua * 1000`) qua CafeF PriceHistory API cho 53/54 mã $\to$ FPT 2018 P/E = **7,21**, HPG 2018 P/E = **7,84**, VCB 2024 close = **91.150 VND** | [cafef_prices.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/cafef_prices.py), [s01d_crawl_cafef_prices.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s01d_crawl_cafef_prices.py) |
| **2. Lệch 5 mã VN30 trong Universe** | 🔴 **P0** | Thiếu hoàn toàn BCTC cho `BMP`, `CII`, `DHG`, `KBC`, `PVD` (chỉ phủ 44/49 mã Khoa) | Mở rộng `UNIVERSE` lên **54 mã**; crawl đủ Summary + Detail (qua `apiweb.cafef.vn`) cho cả 5 mã $\to$ phủ **49/49 mã VN30 Khoa (100%)** | [universe.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/universe.py), [cafef_api.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/cafef_api.py) |
| **3. Lịch giao dịch HOSE lẫn ngày lễ** | 🔴 **P0** | `vnindex.parquet` chứa 1.826 ngày, lẫn 78 ngày nghỉ Tết/lễ (`volume == 0`) & 1 dòng `2018-01-01` | Lọc theo ngày có $\ge 10$ mã giao dịch (`volume > 0`) $\to$ **1.748 phiên HOSE thật** (khớp 100% `weight_vn30.parquet`), **0 ngày nghỉ lễ** | [s01c_prepare_price_inputs.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s01c_prepare_price_inputs.py) |
| **4. Độ phủ `shares_outstanding` & Lỗi lọc doanh nghiệp lỗ lũy kế** | 🟠 **P1** | `ACB`/`MBB`/`POW` chỉ có 6–11 quý raw BS; `clean_share_capital` loại nhầm 37 quý của `HAG` (16), `HNG` (21). Độ phủ tổng: **90,8%** | Backfill raw BS qua `apiweb.cafef.vn` (`ACB` 32/32, `MBB` 32/32, `POW` 30/32) + sửa `clean_share_capital()` phân biệt lỗi copy `total_equity` vs lỗ lũy kế $\to$ độ phủ đạt **97,0%** | [s01_crawl_raw.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s01_crawl_raw.py), [pit.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/pit.py) |
| **5. Mã `SSI` (`securities`) bị xóa trắng Doanh thu & P/S** | 🟠 **P1** | `SSI` có `net_revenue`, `PS`, `revenue_growth_yoy` = **0/32 quý (100% NaN)** | Bổ sung ánh xạ `DTTBHCCDV` vào `SUMMARY_MAP["securities"]` và mở `PS`/`sales_to_price` cho `securities` $\to$ **32/32 quý** có doanh thu thật | [pit.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/pit.py), [valuation.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/valuation.py) |
| **6. Lỗi `GAS 2024Q1 = 0` & Lag BCTC kiểm toán Q4** | 🟠 **P1** | `GAS 2024Q1` có `total_equity = 0`, `total_liabilities = 0`; Q4 dùng chung lag 45 ngày | Chuyển `0.0` bất thường khi `TotalAsset > 0` thành `NaN` (`99,7%` cân đối kế toán); áp dụng `q4_lag_days = 90` cho Q4 theo `config/fundamental.yaml` | [pit.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/pit.py), [s03_calculate_features.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s03_calculate_features.py) |
| **7. Lỗi cộng dồn YTD CashFlow & True EV/EBITDA/FCF/DivYield** | 🟠 **P1** | Cộng dồn thẳng 4 dòng YTD làm `cfo_ttm` FPT 2023Q4 vọt lên ~15.476 tỷ; `EV` dùng `total_liabilities`; `EV_EBITDA` thiếu khấu hao | Thêm `calculate_ttm_from_ytd()` (`FPT 2023Q4 cfo_ttm = 9.520,1 tỷ` chuẩn xác) + map `short_term_debt`, `long_term_debt`, `depreciation`, `capex`, `dividends_paid` $\to$ tính **True EV, True EBITDA, FCF (`CFO - |CapEx|`), `dividend_yield`** | [features.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/features.py), [valuation.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/src/fundamental/valuation.py) |
| **8. Metadata, Grain Daily Features, QC, Notebook & Tests** | 🟡 **P2** | Parquet thiếu custom metadata; `fundamental_features.parquet` trùng bản Quý; **31 tests** | Ghi đủ Parquet custom metadata; xuất bản Daily 6-Factor ML Features (`87.698 × 54`); tạo `notebooks/fundamental_spotcheck.ipynb`; nâng lên **42/42 tests pass** | [s05_valuation_daily.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s05_valuation_daily.py), [s04_qc_fundamental.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/scripts/s04_qc_fundamental.py), [test_output_data.py](file:///d:/PROJECT%20DATA%20MINING/PROJECT/tests/fundamental/test_output_data.py) |

---

## 2. KẾT QUẢ KIỂM CHỨNG ĐỊNH LƯỢNG & TÁI LẬP TOÀN TRÌNH (`v2.0`)

1. **Quy mô & Độ phủ:**
   - `fundamental_pit.parquet`: **1.781 dòng × 143 cột**, **54/54 mã** (độ phủ cửa sổ 2017Q1–2024Q4 đạt **99,94%**, cân đối kế toán đạt **99,7%**).
   - `valuation_pit.parquet`: **87.698 dòng × 158 cột**, **53/54 mã** có lịch sử giao dịch (chỉ thiếu `ITA` bị rỗng trên PriceHistory), phủ **49/49 mã VN30 Khoa (100%)**.
   - `fundamental_features.parquet` (Daily 6-Factor ML Features): **87.698 dòng × 54 cột** (khóa `(date, ticker)` duy nhất).
   - `stock_features.parquet`: **84.373 dòng × 22 cột** (đã loại bỏ sạch 78 ngày nghỉ lễ khỏi chuỗi giá Khoa).
2. **Kiểm tra Look-Ahead, Vô cực & Ngày nghỉ:**
   - `pit_violations = 0` trên cả bảng Quý và bảng Ngày.
   - `weekend_available_dates = 0`, `non_trading_dates = 0`.
   - `inf_values = 0`, `duplicate_keys = 0`.
3. **Kiểm chứng Tái lập 100% (2 lần chạy `scripts/run_all.py` liên tiếp khớp tuyệt đối SHA-256):**
   - `data/processed/fundamental_pit.parquet`: `83F48FB94378E4D6CC3E60E73F781130562272C72A12227F70CAB2C1736C1469`
   - `data/processed/fundamental_features.parquet`: `6426104E2C2B4CEC6568B58F017E329FFD527D13ECB4D5B15E464751AB4EE8A6`
   - `data/processed/valuation_pit.parquet`: `9B5C7270218DA4FB5A75532FC8D92024798971752DB360C44BAFD402BDF52184`
4. **Kiểm thử & Chất lượng Mã nguồn:**
   - `pytest tests/fundamental -v`: **42 passed in 1.25s (0 failed)**.
   - `ruff check src/fundamental scripts tests/fundamental`: **All checks passed! (0 errors)**.
