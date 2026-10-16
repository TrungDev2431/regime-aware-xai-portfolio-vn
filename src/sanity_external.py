import pandas as pd
from pathlib import Path

RAW = Path("data/raw_external")
pd.set_option("display.width", 220)

# 1) Mức giá từng file: có đúng "thang" của tài sản đó không?
rows = []
for p in sorted(RAW.rglob("*.parquet")):
    df = pd.read_parquet(p)
    c = "close" if "close" in df.columns else "rate"
    s = df[c]
    rows.append({"file": p.name, "min": s.min(), "median": s.median(),
                 "max": s.max(), "first": s.iloc[0], "last": s.iloc[-1]})
print(pd.DataFrame(rows).round(2).to_string())

# 2) Test giả thuyết lệch ngày của KOSPI / Nikkei
for n in ["kospi", "nikkei"]:
    df = pd.read_parquet(RAW / "global_index" / f"{n}.parquet")
    df["datetime"] = pd.to_datetime(df["datetime"])
    df["ret"] = df["close"].pct_change()
    print(f"\n== {n}: 3 ngày giảm mạnh nhất")
    print(df.nsmallest(3, "ret")[["datetime", "close", "ret"]].to_string())
    df["dow"] = df["datetime"].dt.dayofweek   # 0=Thứ Hai ... 6=Chủ nhật
    df["period"] = (df["datetime"] >= "2024-03-01").map({False: "truoc_2024-03", True: "tu_2024-03"})
    print(pd.crosstab(df["period"], df["dow"]))