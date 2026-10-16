# BÁO CÁO TIẾN ĐỘ — NGƯỜI 3
**Workstream:** Macro / Foreign Flow / External Data
**Gửi:** Khoa (Team Leader)
**Ngày:** 15/10/2026
**Project:** Regime-Aware Explainable ML for Stock Selection and Portfolio Construction in the Vietnamese Stock Market

---

## 1. Tóm tắt

- Đã audit xong toàn bộ 14 file external hiện có (FX, rates, commodity, global index), kỳ 2018-01-02 → 2024-12-31.
- Phát hiện **2 file có lỗi nghiêm trọng**:
  - `hsi.parquet` sai nguồn (không phải chỉ số Hang Seng).
  - `kospi.parquet` và `nikkei.parquet` có nhãn ngày lệch từ 2024-03, kèm dòng trùng. Nếu dùng nguyên trạng sẽ gây **look-ahead leakage** trong khoảng 10 tháng cuối mẫu.
- Cả hai lỗi đã được xác định nguyên nhân bằng cách đối chiếu với Yahoo Finance. Đề xuất dùng bản Yahoo cho HSI, KOSPI, Nikkei ở bước `cleaned/`.
- Ngoài ra có 3 vấn đề nhỏ xử lý ở `cleaned/` (NASDAQ, DXY, rate_lsqd).
- Chưa bắt đầu: nguồn foreign flow, mở rộng lãi suất, CPI/PMI/Credit Growth, data dictionary.

---

## 2. Trạng thái theo Definition of Done

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Existing external data audit | Xong | 14 file, script `src/audit_external.py`, kết quả `qc/macro_external_qc.csv` |
| External indices QC | Xong phần audit | HSI đã thay; KOSPI/Nikkei đã xác định nguyên nhân, đề xuất dùng bản Yahoo; chưa tạo bản `cleaned/` |
| Commodity | Xong phần audit | Chọn `xauusd` làm chuỗi chính |
| FX alignment | Chưa | Mới audit `fx_usdvnd`, chưa căn lịch |
| Foreign flow source search | Chưa bắt đầu | |
| Rates extension | Chưa bắt đầu | |
| CPI / PMI / Credit Growth | Chưa bắt đầu | |
| Release-date alignment | Chưa bắt đầu | |
| Limitations documented | Đang làm | `docs/macro_external_data_dictionary.md` chưa viết |

---

## 3. Kết quả audit

**Kiểm tra chung:** cả 14 file không có ô null, không trùng ngày, đã sắp xếp theo thời gian, không có giá âm.

**Phạm vi thời gian:** hầu hết bắt đầu 2018-01-02 và kết thúc 2024-12-31. Ngoại lệ:
- IF1 bắt đầu từ 2021-03-11
- VXX bắt đầu từ 2018-01-25
- Nikkei bắt đầu từ 2018-01-04
- KOSPI và Nikkei kết thúc 2024-12-30 (nghỉ lễ)

**Chênh lệch `missing_bdays` giữa các file** (US 65, Nhật 105, Hàn 95, VN 94...) là do lịch nghỉ lễ mỗi nước khác nhau, không phải lỗi dữ liệu.

| File | Đánh giá | Hành động |
|---|---|---|
| `hsi.parquet` | **Sai nguồn** | Giữ nguyên raw, đánh dấu `invalid`, đã tải lại (mục 4.1) |
| `kospi.parquet` | **Nhãn ngày lệch +1 từ 2024-03, có dòng trùng** | Dùng bản Yahoo ở `cleaned/` (mục 4.2) |
| `nikkei.parquet` | **Nhãn ngày lệch +1 từ 2024-03, có dòng trùng** | Dùng bản Yahoo ở `cleaned/` (mục 4.2) |
| `nasdaq.parquet` | 197 dòng cuối tuần là dòng lấp chỗ | Loại ở `cleaned/` (mục 4.3) |
| `dxy.parquet` | `volume`, `value` luôn bằng 0 | Đổi thành NaN ở `cleaned/` |
| `rate_lsqd.parquet` | Lãi suất tính theo %, không dùng `pct_change` | Dùng thay đổi tuyệt đối (điểm %) |
| `xauusd` / `xauusdt` | Hai file gần như cùng một chuỗi giá; `xauusdt` chạy 7 ngày/tuần (2556 dòng) | Dùng `xauusd` (2170 dòng) làm chính |
| `fx_usdvnd` | 323 dòng cuối tuần | Ghi nhận, nhiều khả năng do ngân hàng giao dịch sáng thứ Bảy; cần kiểm tra không có dòng Chủ nhật |
| `if1` | 39 dòng cuối tuần | Ghi nhận, nhiều khả năng do ngày làm bù ở Trung Quốc |
| `oxy` | 11 ngày biến động >15% (tối đa khoảng 52%) | Khớp với cú sập dầu tháng 3/2020, không phải lỗi |
| `sp500`, `dji` | Biến động tối đa khoảng 12–13% | Khớp với tháng 3/2020, không phải lỗi |
| `vxx` | Giá giảm từ khoảng 1770 xuống 45.8 do ETN roll decay và điều chỉnh reverse split | Chỉ dùng return, không dùng mức giá |

**Thang giá đối chiếu** (từ `src/sanity_external.py`): `sp500` 2237–6090, `dji` 18592–45014, `dxy` 88.6–114.1, `kospi` 1458–3305, `nikkei` 16553–42224, `fx_usdvnd` 22.39–24.34, `rate_lsqd` 0.10–8.44. Các file này nằm trong khoảng hợp lý.

---

## 4. Vấn đề phát hiện

### 4.1. HSI sai nguồn — đã xử lý
- `hsi.parquet` có giá chỉ từ 0.62 đến 16.32 (đầu kỳ 1.25, cuối kỳ 3.40), trong khi chỉ số Hang Seng thực tế nằm quanh 14.000–33.000. Đây là chuỗi giá của một mã khác, nên các "ngày biến động 40%" trong audit chỉ là biến động của mã đó.
- **Xử lý:** giữ nguyên file cũ (raw bất biến), tải lại chỉ số Hang Seng thật từ Yahoo Finance (`^HSI`) vào `data/raw_external/global_index/hsi_yahoo.parquet`, kèm `source`, `downloaded_at`, `dataset_version = v1`, `schema_version = 1.0`.
- **Kết quả kiểm tra:** 1722 dòng, 2018-01-02 → 2024-12-31, close nằm trong 14.687–33.154, close cuối kỳ (2024-12-31) khoảng 20.060. Khớp kỳ vọng.
- **Lưu ý:** nguồn này là Yahoo, không phải Alpha, cần ghi rõ trong data dictionary.

### 4.2. KOSPI / Nikkei — nhãn ngày lệch từ 2024-03 — đã xác định nguyên nhân
**Phương pháp:** tải KOSPI (`^KS11`) và Nikkei (`^N225`) từ Yahoo (`kospi_yahoo.parquet`, `nikkei_yahoo.parquet`; 1719 và 1709 dòng, không có dòng cuối tuần). Với mỗi dòng của file cũ, kiểm tra close có khớp close của Yahoo ở ngày d + k không (k từ −3 đến +3, sai số tương đối ≤ 0.05%). Script `src/compare_kospi_nikkei.py`, kết quả `qc/kospi_nikkei_shift_check.csv`.

**Kết quả:**
- **Trước 2024-03:** file cũ khớp Yahoo 100% khi không lệch ngày (k = 0), cả KOSPI và Nikkei, mọi thứ trong tuần. Phần dữ liệu này sạch (mới so sánh close).
- **Từ 2024-03:** các dòng nhãn Chủ nhật đến thứ Năm mang dữ liệu của ngày kế tiếp, tức nhãn ngày sớm hơn ngày thật một ngày:
  - Dòng nhãn Chủ nhật khớp 100% với phiên thứ Hai kế tiếp (cả hai chỉ số).
  - Dòng nhãn thứ Năm khớp +1 ngày (phiên thứ Sáu): 98% (KOSPI), 93% (Nikkei).
  - Dòng nhãn thứ Hai, Ba, Tư khớp +1 ngày: 83–95%. Một phần nhỏ khớp ở cùng ngày thay vì +1, nên mức lệch không hoàn toàn đồng đều; chưa giải thích hết.
- **Dòng trùng:** dòng nhãn thứ Sáu khớp Yahoo cùng ngày 100% nên mang dữ liệu thật của phiên thứ Sáu, trùng với dòng nhãn thứ Năm. Ví dụ KOSPI: 2024-08-01 và 2024-08-02 cùng close 2676.19 (thật là phiên 2024-08-02). Mỗi tuần vì vậy có thêm một dòng.
- **Ví dụ phiên sập:** dòng Chủ nhật 2024-08-04 (KOSPI close 2441.55; Nikkei close 31458.42) khớp với Yahoo ngày 2024-08-05, tức phiên sập thật.
- **Giá trị là thật:** không có dòng nào của file cũ mà không khớp Yahoo ở một độ lệch nào trong ±3 ngày. Lỗi nằm ở nhãn ngày và dòng thừa, không phải giá bịa.
- **Rủi ro leakage:** nếu dùng file cũ từ 2024-03, close của phiên T xuất hiện ở ngày T−1, nên feature chứa thông tin tương lai trong khoảng 10 tháng cuối của mẫu.
- **Đính chính:** bản nháp trước của báo cáo (và phân tích ban đầu) cho rằng giả thuyết "lệch một ngày" đã bị bác bỏ dựa trên tỉ lệ trùng giữa dòng Chủ nhật và dòng thứ Hai. Kết luận đó chưa đủ: dòng Chủ nhật không trùng dòng thứ Hai chính vì nó là phiên thứ Hai bị gắn nhãn sớm một ngày.

**Đề xuất xử lý:**
- Dùng bản Yahoo cho KOSPI và Nikkei trong `cleaned/` (một nguồn duy nhất, không có điểm nối giữa hai nguồn).
- Giữ nguyên `kospi.parquet`, `nikkei.parquet` trong raw, đánh dấu không dùng từ 2024-03.
- Lưu ý: bản Yahoo không có cột `value`.

### 4.3. Các vấn đề xử lý ở `cleaned/`
- **NASDAQ:** các dòng cuối tuần xuất hiện từ 2021-02, có open = high = low = close và volume = 0. Là dòng lấp chỗ, sẽ loại.
- **DXY:** chỉ số không có volume/value nên các ô bằng 0 sẽ đổi thành NaN (quy tắc `0 != missing`).
- **rate_lsqd:** 271 "biến động cực đoan" chỉ là artifact do dùng `pct_change` trên chuỗi lãi suất. Sẽ dùng thay đổi tuyệt đối.

### 4.4. Nhận diện bản chất từng file (dựa trên đối chiếu thang giá, chưa xác minh với nguồn)
- `nasdaq`: nhiều khả năng là Nasdaq-100, không phải Nasdaq Composite (max 22.110 khớp đỉnh NDX tháng 12/2024).
- `if1`: nhiều khả năng là hợp đồng tương lai CSI 300 (Trung Quốc), giá cuối kỳ 3934.91.
- `oxy`: cổ phiếu Occidental Petroleum, dùng làm proxy giá dầu, không phải giá dầu.

---

## 5. Cần hỗ trợ / quyết định

1. **Xác nhận hướng xử lý với Khoa:** dùng Yahoo làm nguồn cho HSI, KOSPI, Nikkei trong `cleaned/`.
2. **Nguồn gốc file cũ (không còn chặn công việc):** nhờ Khoa cho biết `hsi`, `kospi`, `nikkei` cũ lấy từ đâu. Nếu từ Alpha, nhờ kiểm tra raw Alpha có nhãn ngày lệch và dòng Chủ nhật từ 2024-03 không, để biết lỗi phát sinh ở nguồn hay ở bước crawl. Nếu lỗi nằm ở nguồn, các dataset Alpha khác cũng cần kiểm tra.
3. **Quy tắc căn ngày (tránh leakage):** đề xuất KOSPI/Nikkei/HSI (đóng cửa trước giờ đóng cửa Việt Nam) dùng cùng ngày; S&P500, NASDAQ, DJI, VXX (đóng cửa sau) phải lag một phiên khi làm feature cho ngày giao dịch Việt Nam. Cần Khoa và Người 4 xác nhận.

---

## 6. Kế hoạch tiếp theo

1. Tạo bản `cleaned/` cho HSI, KOSPI, Nikkei từ bản Yahoo; xử lý NASDAQ, DXY, rate_lsqd theo mục 4.3.
2. Đối chiếu các file global_index còn lại (S&P500, DJI, NASDAQ, DXY, VXX) với nguồn ngoài, vì lỗi nhãn ngày có thể không chỉ ở KOSPI/Nikkei.
3. Viết `docs/macro_external_data_dictionary.md` (quy tắc `cleaned/`, quy tắc căn ngày, limitations).
4. Tìm nguồn foreign flow (ưu tiên stock-level, dự phòng market-level kèm ghi chú limitation).
5. Mở rộng lãi suất (kỳ hạn 1M–12M, trái phiếu 1Y/5Y/10Y) nếu khả thi.
6. Thu thập CPI / PMI / Credit Growth kèm `release_date`, không forward-fill trước ngày công bố.

---

## 7. Sản phẩm đã có

```text
src/audit_external.py              # audit 14 file
src/inspect_anomalies.py           # xem chi tiết dòng nghi vấn
src/sanity_external.py             # kiểm tra thang giá, test lệch ngày
src/fetch_hsi.py                   # tải lại HSI
src/inspect_sunday.py              # kiểm tra dòng Chủ nhật KOSPI/Nikkei
src/fetch_kospi_nikkei.py          # tải KOSPI, Nikkei từ Yahoo
src/compare_kospi_nikkei.py        # so sánh với file cũ theo độ lệch ngày
qc/macro_external_qc.csv           # bảng audit
qc/kospi_nikkei_shift_check.csv    # tỉ lệ khớp theo độ lệch ngày
data/raw_external/global_index/hsi_yahoo.parquet
data/raw_external/global_index/kospi_yahoo.parquet
data/raw_external/global_index/nikkei_yahoo.parquet
```