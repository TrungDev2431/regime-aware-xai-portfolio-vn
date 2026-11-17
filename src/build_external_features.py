"""Pipeline tổng hợp đặc trưng thị trường quốc tế và vĩ mô (External Market Features) (Người 3).

Quy tắc căn ngày chống Look-ahead Leakage (Calendar Alignment Rule):
1. Thị trường Châu Á (Nikkei 225, KOSPI, Hang Seng):
   - Đóng cửa trước hoặc cùng lúc với thị trường Việt Nam (HOSE đóng 15:00 GMT+7).
   - Được phép căn cùng ngày T.
2. Thị trường Mỹ & Toàn cầu (S&P500, Dow Jones, Nasdaq Futures, DXY, VXX, OXY):
   - Phiên Mỹ kết thúc vào rạng sáng ngày hôm sau theo giờ Việt Nam (04:00 - 05:00 GMT+7).
   - BẮT BUỘC LAG 1 PHIÊN (T-1) khi dùng làm biến dự báo cho phiên giao dịch T của Việt Nam.
3. Dữ liệu Vĩ mô (PMI, CPI, GDP):
   - Căn theo Point-in-Time: Chỉ xuất hiện từ ngày công bố chính thức (release_date),
     không forward-fill trước release_date.

Output:
- data/processed/external_market_features.parquet
"""
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd

CLEANED = Path("data/cleaned/external")
PROCESSED = Path("data/processed")
PROCESSED.mkdir(parents=True, exist_ok=True)


def load_cleaned(name):
    df = pd.read_parquet(CLEANED / f"{name}_clean.parquet")
    df["datetime"] = pd.to_datetime(df["datetime"]).dt.normalize().astype("datetime64[ns]")
    return df.sort_values("datetime").reset_index(drop=True)


def build_external_features():
    print("--> Bắt đầu tính toán External Market Features Panel...")

    # Lấy lịch giao dịch chuẩn Việt Nam từ vnindex (hoặc tạo dải ngày chuẩn)
    vnindex_path = Path("D:/quant_research_data/02_index_vn/vnindex.parquet")
    if vnindex_path.exists():
        df_base = pd.read_parquet(vnindex_path)[["datetime"]].copy()
        df_base["datetime"] = pd.to_datetime(df_base["datetime"]).dt.normalize().astype("datetime64[ns]")
        df_base = df_base.sort_values("datetime").drop_duplicates().reset_index(drop=True)
    else:
        dates = pd.date_range("2018-01-01", "2024-12-31", freq="B")
        df_base = pd.DataFrame({"datetime": dates.astype("datetime64[ns]")})

    # 1. Châu Á: Cùng ngày T (Asian Same-Day Alignment)
    # Nikkei
    nikkei = load_cleaned("nikkei")
    nikkei["ret_nikkei_1d"] = nikkei["close"].pct_change()
    nikkei["ret_nikkei_5d"] = nikkei["close"].pct_change(5)
    df_base = pd.merge(df_base, nikkei[["datetime", "ret_nikkei_1d", "ret_nikkei_5d"]], on="datetime", how="left")

    # KOSPI
    kospi = load_cleaned("kospi")
    kospi["ret_kospi_1d"] = kospi["close"].pct_change()
    kospi["ret_kospi_5d"] = kospi["close"].pct_change(5)
    df_base = pd.merge(df_base, kospi[["datetime", "ret_kospi_1d", "ret_kospi_5d"]], on="datetime", how="left")

    # HSI
    hsi = load_cleaned("hsi")
    hsi["ret_hsi_1d"] = hsi["close"].pct_change()
    hsi["ret_hsi_5d"] = hsi["close"].pct_change(5)
    df_base = pd.merge(df_base, hsi[["datetime", "ret_hsi_1d", "ret_hsi_5d"]], on="datetime", how="left")

    # 2. Thị trường Mỹ & Quốc tế: BẮT BUỘC LAG 1 PHIÊN (US Markets Lag-1 Alignment)
    # S&P500
    sp500 = load_cleaned("sp500")
    sp500["ret_sp500_1d"] = sp500["close"].pct_change()
    sp500["ret_sp500_5d"] = sp500["close"].pct_change(5)
    sp500["vol_sp500_20d"] = sp500["ret_sp500_1d"].rolling(20, min_periods=5).std()
    # Lag 1 phiên sang ngày kế tiếp
    sp500_lag = sp500[["datetime", "ret_sp500_1d", "ret_sp500_5d", "vol_sp500_20d"]].copy()
    sp500_lag["datetime"] = sp500_lag["datetime"] + pd.Timedelta(days=1)
    sp500_lag = sp500_lag.rename(columns={
        "ret_sp500_1d": "ret_sp500_lag1_1d",
        "ret_sp500_5d": "ret_sp500_lag1_5d",
        "vol_sp500_20d": "vol_sp500_lag1_20d"
    })
    df_base = pd.merge_asof(df_base.sort_values("datetime"), sp500_lag.sort_values("datetime"),
                            on="datetime", direction="backward")

    # Dow Jones (DJI)
    dji = load_cleaned("dji")
    dji["ret_dji_1d"] = dji["close"].pct_change()
    dji_lag = dji[["datetime", "ret_dji_1d"]].copy()
    dji_lag["datetime"] = dji_lag["datetime"] + pd.Timedelta(days=1)
    dji_lag = dji_lag.rename(columns={"ret_dji_1d": "ret_dji_lag1_1d"})
    df_base = pd.merge_asof(df_base.sort_values("datetime"), dji_lag.sort_values("datetime"),
                            on="datetime", direction="backward")

    # NASDAQ Futures (NQ=F)
    nasdaq = load_cleaned("nasdaq")
    nasdaq["ret_nasdaq_1d"] = nasdaq["close"].pct_change()
    nasdaq_lag = nasdaq[["datetime", "ret_nasdaq_1d"]].copy()
    nasdaq_lag["datetime"] = nasdaq_lag["datetime"] + pd.Timedelta(days=1)
    nasdaq_lag = nasdaq_lag.rename(columns={"ret_nasdaq_1d": "ret_nasdaq_lag1_1d"})
    df_base = pd.merge_asof(df_base.sort_values("datetime"), nasdaq_lag.sort_values("datetime"),
                            on="datetime", direction="backward")

    # DXY (Dollar Index)
    dxy = load_cleaned("dxy")
    dxy["ret_dxy_1d"] = dxy["close"].pct_change()
    dxy_lag = dxy[["datetime", "close", "ret_dxy_1d"]].copy()
    dxy_lag["datetime"] = dxy_lag["datetime"] + pd.Timedelta(days=1)
    dxy_lag = dxy_lag.rename(columns={"close": "dxy_lag1_close", "ret_dxy_1d": "ret_dxy_lag1_1d"})
    df_base = pd.merge_asof(df_base.sort_values("datetime"), dxy_lag.sort_values("datetime"),
                            on="datetime", direction="backward")

    # VXX (VIX ETN)
    vxx = load_cleaned("vxx")
    vxx["ret_vxx_1d"] = vxx["close"].pct_change()
    vxx_lag = vxx[["datetime", "ret_vxx_1d"]].copy()
    vxx_lag["datetime"] = vxx_lag["datetime"] + pd.Timedelta(days=1)
    vxx_lag = vxx_lag.rename(columns={"ret_vxx_1d": "ret_vxx_lag1_1d"})
    df_base = pd.merge_asof(df_base.sort_values("datetime"), vxx_lag.sort_values("datetime"),
                            on="datetime", direction="backward")

    # OXY (Proxy dầu mỏ)
    oxy = load_cleaned("oxy")
    oxy["ret_oxy_1d"] = oxy["close"].pct_change()
    oxy_lag = oxy[["datetime", "ret_oxy_1d"]].copy()
    oxy_lag["datetime"] = oxy_lag["datetime"] + pd.Timedelta(days=1)
    oxy_lag = oxy_lag.rename(columns={"ret_oxy_1d": "ret_oxy_lag1_1d"})
    df_base = pd.merge_asof(df_base.sort_values("datetime"), oxy_lag.sort_values("datetime"),
                            on="datetime", direction="backward")

    # 3. FX USD/VND & Vàng XAU/USD
    fx = load_cleaned("fx_usdvnd")
    fx["ret_usdvnd_1d"] = fx["rate"].pct_change()
    fx["ret_usdvnd_20d"] = fx["rate"].pct_change(20)
    df_base = pd.merge_asof(df_base.sort_values("datetime"),
                            fx[["datetime", "rate", "ret_usdvnd_1d", "ret_usdvnd_20d"]].rename(columns={"rate": "usdvnd_rate"}),
                            on="datetime", direction="backward")

    gold = load_cleaned("gold_xauusd")
    gold["ret_gold_1d"] = gold["close"].pct_change()
    gold["ret_gold_20d"] = gold["close"].pct_change(20)
    df_base = pd.merge_asof(df_base.sort_values("datetime"),
                            gold[["datetime", "close", "ret_gold_1d", "ret_gold_20d"]].rename(columns={"close": "gold_price"}),
                            on="datetime", direction="backward")

    # 4. Lãi suất & Trái phiếu (Rates & Yield Curve)
    rates_path = PROCESSED / "rates.parquet"
    if rates_path.exists():
        df_rates = pd.read_parquet(rates_path)
        df_rates["datetime"] = pd.to_datetime(df_rates["datetime"]).dt.normalize().astype("datetime64[ns]")
        rate_cols = ["datetime", "rate_overnight", "rate_change_1d", "rate_volatility_20d",
                     "yield_gov_bond_10y", "yield_curve_10y_overnight"]
        df_base = pd.merge_asof(df_base.sort_values("datetime"),
                                df_rates[rate_cols].sort_values("datetime"),
                                on="datetime", direction="backward")

    # 5. Dữ liệu Vĩ mô Point-in-Time (Macro PIT)
    macro_path = PROCESSED / "macro_pit.parquet"
    if macro_path.exists():
        df_macro = pd.read_parquet(macro_path)
        df_macro["datetime"] = pd.to_datetime(df_macro["datetime"]).dt.normalize().astype("datetime64[ns]")
        macro_cols = ["datetime", "pmi_value", "pmi_expansion", "pmi_diff_1m", "cpi_yoy", "cpi_diff_1m", "gdp_growth_yoy"]
        df_base = pd.merge_asof(df_base.sort_values("datetime"),
                                df_macro[macro_cols].sort_values("datetime"),
                                on="datetime", direction="backward")

    # 6. Dòng tiền khối ngoại (Foreign Flow)
    flow_path = PROCESSED / "foreign_flow.parquet"
    if flow_path.exists():
        df_flow = pd.read_parquet(flow_path)
        df_flow["datetime"] = pd.to_datetime(df_flow["datetime"]).dt.normalize().astype("datetime64[ns]")
        flow_cols = ["datetime", "foreign_net_value", "foreign_flow_ratio", "foreign_flow_zscore"]
        df_base = pd.merge(df_base, df_flow[flow_cols], on="datetime", how="left")

    # Forward fill nhẹ cho các ngày nghỉ lễ quốc tế (nhưng không điền ngược về quá khứ)
    feature_cols = [c for c in df_base.columns if c != "datetime"]
    df_base[feature_cols] = df_base[feature_cols].ffill()

    df_base["dataset_version"] = "v1.0"
    df_base["created_at"] = datetime.now(timezone.utc).isoformat()
    df_base["lead_owner"] = "Nguoi_3_Macro_Flow_External"

    output_file = PROCESSED / "external_market_features.parquet"
    df_base.to_parquet(output_file, index=False)
    print(f"   [THÀNH CÔNG] Đã lưu {output_file}")
    print(f"   Tổng số dòng: {len(df_base)} phiên giao dịch.")
    print(f"   Tổng số cột đặc trưng: {len(df_base.columns)} cột.")
    print(f"   Dải ngày: {df_base['datetime'].min().date()} -> {df_base['datetime'].max().date()}")
    return df_base


if __name__ == "__main__":
    build_external_features()
