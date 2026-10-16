"""Tải lại KOSPI (^KS11) và Nikkei 225 (^N225) từ Yahoo Finance để đối chiếu.

Raw bất biến: ghi file MỚI (*_yahoo.parquet), không đụng vào kospi.parquet / nikkei.parquet cũ.
Chạy: python src\\fetch_kospi_nikkei.py
"""
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

OUT_DIR = Path("data/raw_external/global_index")
TICKERS = {"kospi": "^KS11", "nikkei": "^N225"}

for name, symbol in TICKERS.items():
    out = OUT_DIR / f"{name}_yahoo.parquet"
    if out.exists():
        print(f"[BỎ QUA] {out} đã tồn tại, không ghi đè raw.")
        continue

    df = yf.download(symbol, start="2018-01-01", end="2025-01-01",
                     auto_adjust=False, progress=False)
    if df.empty:
        print(f"[LỖI] {symbol}: không tải được dữ liệu, thử lại sau ít phút.")
        continue
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.reset_index().rename(columns={
        "Date": "datetime", "Open": "open", "High": "high",
        "Low": "low", "Close": "close", "Volume": "volume"})
    df = df[["datetime", "open", "high", "low", "close", "volume"]]

    dt = pd.to_datetime(df["datetime"])
    if dt.dt.tz is not None:
        dt = dt.dt.tz_localize(None)
    df["datetime"] = dt.dt.normalize()

    df["source"] = f"yahoo_finance:{symbol}"
    df["downloaded_at"] = datetime.now(timezone.utc).isoformat()
    df["dataset_version"] = "v1"
    df["schema_version"] = "1.0"

    df.to_parquet(out, index=False)

    print(f"\n=== {name} ({symbol}) ===")
    print("rows:", len(df), "|", df["datetime"].min().date(), "->", df["datetime"].max().date())
    print("close min/max:", round(df["close"].min(), 2), round(df["close"].max(), 2))
    print("dòng cuối tuần (kỳ vọng 0):", int((df["datetime"].dt.dayofweek >= 5).sum()))
    print("số dòng mỗi năm (kỳ vọng khoảng 240-250):")
    print(df.groupby(df["datetime"].dt.year).size().to_string())

