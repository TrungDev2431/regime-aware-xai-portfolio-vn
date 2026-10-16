import pandas as pd
from pathlib import Path

G = Path("data/raw_external/global_index")
pd.set_option("display.width", 200)

def load(name):
    df = pd.read_parquet(G / name)
    df["datetime"] = pd.to_datetime(df["datetime"]).dt.normalize()
    return df

# 1) Dòng cuối tuần của nasdaq / kospi / nikkei
for n in ["nasdaq", "kospi", "nikkei"]:
    df = load(f"{n}.parquet")
    wk = df[df["datetime"].dt.dayofweek >= 5]
    print(f"\n=== {n}: {len(wk)} dòng cuối tuần ===")
    print(wk.head(8).to_string())

# 2) HSI: các ngày biến động bất thường
h = load("hsi.parquet")
h["ret"] = h["close"].pct_change()
print("\n=== HSI top biến động ===")
print(h.reindex(h["ret"].abs().sort_values(ascending=False).index).head(10).to_string())

# 3) HSI: các dòng có giá bằng 0
print("\n=== HSI dòng có open/high/low/close = 0 ===")
print(h[(h[["open", "high", "low", "close"]] == 0).any(axis=1)].head(8).to_string())