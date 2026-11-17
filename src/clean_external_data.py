"""Pipeline làm sạch toàn bộ dữ liệu External Data (Người 3).

Quy tắc làm sạch:
1. HSI, KOSPI, Nikkei: Sử dụng bản Yahoo Finance sạch (*_yahoo.parquet) thay thế bản cũ bị lỗi.
2. NASDAQ: Bản chất là E-mini Nasdaq 100 Futures (NQ=F), lọc bỏ các dòng cuối tuần (weekend).
3. S&P500, DJI, VXX: Chuỗi chuẩn, loại bỏ các dòng null/duplicate nếu có.
4. DXY: Chỉ số Dollar Index, volume/value bằng 0 đổi thành NaN.
5. OXY: Occidental Petroleum (proxy năng lượng), lưu kèm metadata adjusted.
6. FX USD/VND: Lọc bỏ các dòng cuối tuần, chuẩn hóa cột tỷ giá.
7. Commodity (Vàng): Dùng xauusd làm chuỗi chuẩn, lọc bỏ dòng cuối tuần nếu thị trường đóng cửa.
8. Rates (Lãi suất liên ngân hàng qua đêm): Lãi suất tính theo %, tính biến động tuyệt đối (điểm % / bps), không dùng pct_change.

Output: Lưu vào data/cleaned/external/
"""
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd

RAW = Path("data/raw_external")
CLEANED = Path("data/cleaned/external")
CLEANED.mkdir(parents=True, exist_ok=True)


def normalize_datetime(df, col="datetime"):
    df = df.copy()
    dt = pd.to_datetime(df[col], errors="coerce")
    if dt.dt.tz is not None:
        dt = dt.dt.tz_localize(None)
    df[col] = dt.dt.normalize()
    df = df.dropna(subset=[col]).sort_values(col).drop_duplicates(subset=[col]).reset_index(drop=True)
    return df


def clean_global_indices():
    print("--> Làm sạch Global Indices...")
    # 1. S&P500
    df_sp = pd.read_parquet(RAW / "global_index/sp500.parquet")
    df_sp = normalize_datetime(df_sp)
    df_sp = df_sp[df_sp["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    df_sp["source"] = "alpha_v0:sp500"
    df_sp["clean_status"] = "verified_clean"
    df_sp.to_parquet(CLEANED / "sp500_clean.parquet", index=False)

    # 2. Dow Jones (DJI)
    df_dji = pd.read_parquet(RAW / "global_index/dji.parquet")
    df_dji = normalize_datetime(df_dji)
    df_dji = df_dji[df_dji["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    df_dji["source"] = "alpha_v0:dji"
    df_dji["clean_status"] = "verified_clean"
    df_dji.to_parquet(CLEANED / "dji_clean.parquet", index=False)

    # 3. DXY (Dollar Index)
    df_dxy = pd.read_parquet(RAW / "global_index/dxy.parquet")
    df_dxy = normalize_datetime(df_dxy)
    df_dxy = df_dxy[df_dxy["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    # volume và value luôn = 0 đổi thành NaN theo quy tắc 0 != missing
    df_dxy["volume"] = np.nan
    df_dxy["value"] = np.nan
    df_dxy["source"] = "alpha_v0:dxy"
    df_dxy["clean_status"] = "verified_clean_no_volume"
    df_dxy.to_parquet(CLEANED / "dxy_clean.parquet", index=False)

    # 4. VXX (VIX Short-Term Futures ETN)
    df_vxx = pd.read_parquet(RAW / "global_index/vxx.parquet")
    df_vxx = normalize_datetime(df_vxx)
    df_vxx = df_vxx[df_vxx["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    df_vxx["source"] = "alpha_v0:vxx"
    df_vxx["clean_status"] = "verified_clean"
    df_vxx.to_parquet(CLEANED / "vxx_clean.parquet", index=False)

    # 5. NASDAQ (NQ=F - E-mini Nasdaq 100 Futures)
    df_nasdaq = pd.read_parquet(RAW / "global_index/nasdaq.parquet")
    df_nasdaq = normalize_datetime(df_nasdaq)
    # Lọc bỏ 197 dòng weekend (phiên mở tối Chủ nhật của sàn tương lai CME)
    df_nasdaq = df_nasdaq[df_nasdaq["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    df_nasdaq["source"] = "alpha_v0:nasdaq_futures_nq"
    df_nasdaq["clean_status"] = "weekend_filtered_nq_futures"
    df_nasdaq.to_parquet(CLEANED / "nasdaq_clean.parquet", index=False)

    # 6. HSI (Hang Seng Index - thay bằng bản Yahoo sạch)
    df_hsi = pd.read_parquet(RAW / "global_index/hsi_yahoo.parquet")
    df_hsi = normalize_datetime(df_hsi)
    df_hsi = df_hsi[df_hsi["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    df_hsi["source"] = "yahoo_finance:^HSI"
    df_hsi["clean_status"] = "re_sourced_yahoo"
    df_hsi.to_parquet(CLEANED / "hsi_clean.parquet", index=False)

    # 7. KOSPI (thay bằng bản Yahoo sạch, loại bỏ lỗi lệch ngày +1)
    df_kospi = pd.read_parquet(RAW / "global_index/kospi_yahoo.parquet")
    df_kospi = normalize_datetime(df_kospi)
    df_kospi = df_kospi[df_kospi["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    df_kospi["source"] = "yahoo_finance:^KS11"
    df_kospi["clean_status"] = "re_sourced_yahoo"
    df_kospi.to_parquet(CLEANED / "kospi_clean.parquet", index=False)

    # 8. Nikkei 225 (thay bằng bản Yahoo sạch, loại bỏ lỗi lệch ngày +1)
    df_nikkei = pd.read_parquet(RAW / "global_index/nikkei_yahoo.parquet")
    df_nikkei = normalize_datetime(df_nikkei)
    df_nikkei = df_nikkei[df_nikkei["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    df_nikkei["source"] = "yahoo_finance:^N225"
    df_nikkei["clean_status"] = "re_sourced_yahoo"
    df_nikkei.to_parquet(CLEANED / "nikkei_clean.parquet", index=False)

    # 9. OXY (Occidental Petroleum - proxy dầu mỏ)
    df_oxy = pd.read_parquet(RAW / "global_index/oxy.parquet")
    df_oxy = normalize_datetime(df_oxy)
    df_oxy = df_oxy[df_oxy["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    df_oxy["source"] = "alpha_v0:oxy"
    df_oxy["clean_status"] = "dividend_adjusted_stock"
    df_oxy.to_parquet(CLEANED / "oxy_clean.parquet", index=False)
    print("   [OK] Đã hoàn tất làm sạch 9 chỉ số Global Index.")


def clean_fx():
    print("--> Làm sạch FX USD/VND...")
    df_fx = pd.read_parquet(RAW / "fx/fx_usdvnd.parquet")
    df_fx = normalize_datetime(df_fx)
    # Lọc bỏ các dòng cuối tuần (thứ 7, Chủ nhật)
    df_fx = df_fx[df_fx["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    df_fx["source"] = "alpha_v0:fx_usdvnd"
    df_fx["clean_status"] = "weekend_filtered"
    df_fx.to_parquet(CLEANED / "fx_usdvnd_clean.parquet", index=False)
    print(f"   [OK] FX USD/VND: {len(df_fx)} ngày giao dịch sạch.")


def clean_commodity():
    print("--> Làm sạch Commodity (Vàng XAU/USD)...")
    df_gold = pd.read_parquet(RAW / "commodity/xauusd.parquet")
    df_gold = normalize_datetime(df_gold)
    # Lọc bỏ các dòng cuối tuần khi thị trường vàng quốc tế đóng cửa
    df_gold = df_gold[df_gold["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    df_gold["source"] = "alpha_v0:xauusd"
    df_gold["clean_status"] = "weekend_filtered"
    df_gold.to_parquet(CLEANED / "gold_xauusd_clean.parquet", index=False)
    print(f"   [OK] Vàng XAU/USD: {len(df_gold)} ngày giao dịch sạch.")


def clean_rates():
    print("--> Làm sạch Lãi suất qua đêm liên ngân hàng...")
    df_rate = pd.read_parquet(RAW / "rates/rate_lsqd.parquet")
    df_rate = normalize_datetime(df_rate)
    df_rate = df_rate[df_rate["datetime"].dt.day_of_week < 5].reset_index(drop=True)
    # rate_lsqd là lãi suất (đơn vị: %/năm)
    # Tính thay đổi tuyệt đối (điểm %) thay vì pct_change để tránh bẫy chia số gần 0
    df_rate["rate_diff_1d"] = df_rate["rate"].diff()
    df_rate["rate_diff_5d"] = df_rate["rate"].diff(5)
    df_rate["rate_bps_1d"] = df_rate["rate_diff_1d"] * 100.0  # quy ra basis points
    df_rate["source"] = "alpha_v0:rate_lsqd"
    df_rate["clean_status"] = "absolute_diff_calculated"
    df_rate.to_parquet(CLEANED / "rate_lsqd_clean.parquet", index=False)
    print(f"   [OK] Lãi suất qua đêm: {len(df_rate)} ngày giao dịch sạch.")


if __name__ == "__main__":
    print(f"Bắt đầu pipeline làm sạch External Data lúc {datetime.now(timezone.utc).isoformat()}")
    clean_global_indices()
    clean_fx()
    clean_commodity()
    clean_rates()
    print("HOÀN TẤT BƯỚC LÀM SẠCH EXTERNAL DATA.")
