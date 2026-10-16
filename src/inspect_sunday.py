import pandas as pd
from pathlib import Path

G = Path("data/raw_external/global_index")
pd.set_option("display.width", 200)

for n in ["kospi", "nikkei"]:
    df = pd.read_parquet(G / f"{n}.parquet")
    df["datetime"] = pd.to_datetime(df["datetime"]).dt.normalize()
    df = df.sort_values("datetime").reset_index(drop=True)

    w = df[(df.datetime >= "2024-07-31") & (df.datetime <= "2024-08-08")].copy()
    w["thu"] = w.datetime.dt.day_name()
    print(f"\n== {n}: quanh ngày sập 2024-08-05")
    print(w[["datetime", "thu", "open", "high", "low", "close", "volume"]].to_string())

    sun = df[df.datetime.dt.dayofweek == 6].index
    pairs = [(i, i + 1) for i in sun if i + 1 < len(df)]
    same = sum(df.loc[a, "close"] == df.loc[b, "close"] for a, b in pairs) / len(pairs)
    print(f"Tỉ lệ dòng Chủ nhật có close == dòng liền sau (thứ Hai): {same:.2f}")
    print(df.groupby(df.datetime.dt.year).size().to_string())