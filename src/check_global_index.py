"""Đối chiếu các file global_index còn lại với Yahoo Finance.

Với mỗi dòng của file cũ, kiểm tra close có khớp close của Yahoo ở ngày d + k không
(k từ -2 đến +2). Tỉ lệ khớp theo từng năm cho biết nhãn ngày có lệch không và lệch từ khi nào.
Raw bất biến: chỉ ghi file *_yahoo.parquet mới, không đụng file cũ, không ghi đè.

Chạy: python src\\check_global_index.py
"""
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

G = Path("data/raw_external/global_index")
QC = Path("qc")
QC.mkdir(exist_ok=True)
pd.set_option("display.width", 200)

SHIFTS = range(-2, 3)
RTOL = 5e-4  # sai khác tương đối cho phép giữa hai nguồn

# (file cũ, tên bản Yahoo, mã Yahoo)
CHECKS = [
    ("sp500", "sp500", "^GSPC"),
    ("dji", "dji", "^DJI"),
    ("dxy", "dxy", "DX-Y.NYB"),
    ("nasdaq", "nasdaq_ndx", "^NDX"),    # thử cả Nasdaq-100 ...
    ("nasdaq", "nasdaq_ixic", "^IXIC"),  # ... và Nasdaq Composite để nhận diện đúng chỉ số
    ("oxy", "oxy", "OXY"),
    ("vxx", "vxx", "VXX"),
]


def normalize(df):
    dt = pd.to_datetime(df["datetime"])
    if dt.dt.tz is not None:
        dt = dt.dt.tz_localize(None)
    df = df.copy()
    df["datetime"] = dt.dt.normalize()
    return df.sort_values("datetime").reset_index(drop=True)


def fetch(tag, symbol):
    out = G / f"{tag}_yahoo.parquet"
    if out.exists():
        return normalize(pd.read_parquet(out))

    df = yf.download(symbol, start="2018-01-01", end="2025-01-01",
                     auto_adjust=False, progress=False)
    if df.empty:
        print(f"[LỖI] {symbol}: không tải được dữ liệu, thử lại sau ít phút.")
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.reset_index().rename(columns={
        "Date": "datetime", "Open": "open", "High": "high",
        "Low": "low", "Close": "close", "Volume": "volume"})
    df = normalize(df[["datetime", "open", "high", "low", "close", "volume"]])
    df["source"] = f"yahoo_finance:{symbol}"
    df["downloaded_at"] = datetime.now(timezone.utc).isoformat()
    df["dataset_version"] = "v1"
    df["schema_version"] = "1.0"
    df.to_parquet(out, index=False)
    return df


def match_by_shift(old, new):
    new_close = new.drop_duplicates("datetime").set_index("datetime")["close"]
    res = pd.DataFrame(index=old.index)
    for k in SHIFTS:
        target = old["datetime"] + pd.Timedelta(days=k)
        nc = target.map(new_close)
        res[k] = ((old["close"] - nc).abs() <= RTOL * nc.abs())
    return res


summary = []
for old_name, tag, symbol in CHECKS:
    old = normalize(pd.read_parquet(G / f"{old_name}.parquet"))
    new = fetch(tag, symbol)
    if new is None:
        continue

    res = match_by_shift(old, new)
    per_year = res.groupby(old["datetime"].dt.year).mean().round(2)
    overall = res.mean()
    best_k = int(overall.idxmax())
    none = ~res.any(axis=1)

    print(f"\n{'=' * 8} {old_name} (file cũ) vs {tag} ({symbol}) {'=' * 8}")
    print(f"dòng file cũ: {len(old)} | dòng Yahoo: {len(new)}")
    print("dòng cuối tuần: file cũ =", int((old['datetime'].dt.dayofweek >= 5).sum()),
          "| Yahoo =", int((new['datetime'].dt.dayofweek >= 5).sum()))
    print("-- tỉ lệ khớp close theo năm và độ lệch ngày k (k=0 là không lệch) --")
    print(per_year.to_string())
    print(f"dòng file cũ KHÔNG khớp Yahoo ở bất kỳ k nào: {int(none.sum())}")
    if none.any():
        print(old.loc[none, ["datetime", "close"]].head(5).to_string(index=False))

    summary.append({
        "old_file": old_name, "yahoo_tag": tag, "symbol": symbol,
        "rows_old": len(old), "rows_yahoo": len(new),
        "weekend_old": int((old["datetime"].dt.dayofweek >= 5).sum()),
        "weekend_yahoo": int((new["datetime"].dt.dayofweek >= 5).sum()),
        "match_k0": round(float(overall[0]), 3),
        "best_k": best_k, "best_k_rate": round(float(overall[best_k]), 3),
        "unmatched_rows": int(none.sum()),
    })

if summary:
    s = pd.DataFrame(summary)
    s.to_csv(QC / "global_index_vs_yahoo.csv", index=False)
    print("\n" + "=" * 8 + " TÓM TẮT " + "=" * 8)
    print(s.to_string(index=False))
    print("\nĐã lưu qc/global_index_vs_yahoo.csv")