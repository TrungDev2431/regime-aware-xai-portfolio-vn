# BÁO CÁO GIAI ĐOẠN 2 — QC READINESS VÀ BÀN GIAO EXPLORATORY FEATURE ENGINEERING

**Project:** Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market  
**Giai đoạn:** QC readiness gate và bàn giao sang exploratory analysis  
**Thời điểm:** 2026-11-14  
**Nguồn quyết định:** `src/qc/qc_freeze_gate.json`

## 1. Quyết định QC

```text
exploratory_status: EXPLORATORY_ANALYSIS_ALLOWED
official_freeze_status: OFFICIAL_BACKTEST_BLOCKED
data_frozen_for_official_backtest: false
```

Dữ liệu đủ điều kiện cho exploratory analysis và exploratory feature engineering. Dữ liệu
chưa được freeze cho official point-in-time VN30 backtesting hoặc official
corporate-action-adjusted backtesting.

## 2. Các kiểm tra nội bộ đã đạt

- Audit đủ 49/49 core tickers.
- Không phát hiện giá âm, OHLC violation hoặc extreme return vượt 15%.
- Reconcile đủ 102 transition factors và 1 initial-listing bar của GVR.
- Phân loại đủ 102 missing dates; không còn trường hợp unresolved.
- Phân loại đủ 6.008 zero-volume rows; không tự động loại bỏ dữ liệu.
- Không có duplicate ticker/date trước deduplication.
- Hoàn tất schema, null và infinity audit cho các raw inputs.
- Downstream QC không còn critical failure; MA200 chỉ có warmup null và không có post-warmup null.
- Accounting của 102 empirical factors nhất quán; không có factor bị thiếu hoặc trùng.

## 3. Các giới hạn được chấp nhận cho exploratory work

- 6.008 non-trading/suspended zero-volume rows, chiếm 6,82%; phải loại khỏi
  denominator của liquidity và Amihud-style features.
- 102 transition bars bị loại khỏi adjusted series; các khoảng trống trong
  active-stock counts là expected effects.
- Breadth MA200 có warmup null trong 200 ngày đầu; sau warmup không còn null.
- Adjustment factors là empirical; 88 factor đơn-bar có cấu trúc hợp lệ và 14 factor
  thuộc consecutive transition gaps được reconcile cục bộ.

## 4. External blockers

### 4.1 Historical VN30 membership

Không có historical constituent-membership table với effective dates trong raw package.
`weight_vn30.parquet` không đủ để xác nhận membership point-in-time. Vì vậy:

```text
has_verified_historical_membership: false
survivorship_bias_risk: true
```

Không được dùng output hiện tại để kết luận historical VN30 eligibility chính xác.

### 4.2 Corporate-action verification

Không có official corporate-action source trong raw package:

```text
corporate_action_verified: false
```

Empirical factors có thể dùng cho exploratory analysis sau khi giữ nguyên provenance,
nhưng chưa đủ để chứng nhận adjusted data cho official backtesting.

## 5. Phạm vi Stage 2 được phép thực hiện

Có thể bắt đầu:

- exploratory EDA;
- feature engineering trên adjusted OHLCV;
- momentum, volatility, liquidity và risk features;
- cross-sectional normalization;
- kiểm tra feature missingness và stability;
- kiểm tra look-ahead bằng các test theo thời gian.

Mọi feature thanh khoản phải loại zero-volume rows khỏi denominator và giữ lại
coverage diagnostics. Mọi feature dùng universe phải đánh dấu membership là
unverified.

Chưa được bắt đầu official:

- historical VN30 point-in-time backtest;
- official corporate-action-adjusted backtest;
- kết luận alpha hoặc performance chính thức;
- sử dụng membership hiện tại như historical membership.

## 6. Handoff sang bước tiếp theo

Bước tiếp theo là xây dựng exploratory feature pipeline từ
`data/processed/stock_daily_core_clean.parquet`, với các yêu cầu:

1. Dùng rolling và shift theo chiều thời gian, không dùng dữ liệu tương lai.
2. Tách rõ feature availability khỏi feature value.
3. Gắn cờ zero-volume và transition gaps trong output.
4. Không ghi đè raw data hoặc QC artifacts.
5. Tạo validation cho look-ahead, warmup và missingness.

```text
QC handoff complete:
exploratory feature engineering may begin;
official research freeze remains blocked.
```
