"""So sánh kospi/nikkei (file cũ) với bản Yahoo để tìm kiểu lệch ngày.

Với mỗi độ lệch k (-3..+3 ngày), kiểm tra close của file cũ tại ngày d có khớp
close của Yahoo tại ngày d+k không. Độ lệch có tỉ lệ khớp cao nhất cho biết nhãn ngày
của file cũ bị lệch bao nhiêu.
Chạy: python src\\compare_kospi_nikkei.py  (sau khi đã chạy fetch_kospi_nikkei.py)
"""
from pathlib import Path

import numpy as np
import pandas as pd

G = Path("data/raw_external/global_index")
QC = Path("qc")
QC.mkdir(exist_ok=True)
pd.set_option("display.width", 200)
SHIFTS = range(-3, 4)
RTOL = 5e-4  # sai khác tương đối cho phép giữa hai nguồn


def load(path):
    df = pd.read_parquet(path)
    df["datetime"] = pd.to_datetime(df["datetime"]).dt.normalize()
    return df.sort_values("datetime").reset_index(drop=True)


def match_by_shift(old, new):
    new_close = new.drop_duplicates("datetime").set_index("datetime")["close"]
    res = pd.DataFrame(index=old.index)
    for k in SHIFTS:
        target = old["datetime"] + pd.Timedelta(days=k)
        nc = target.map(new_close)
        res[k] = ((old["close"] - nc).abs() <= RTOL * nc.abs())
    return res


summary = []
for name in ["kospi", "nikkei"]:
    old = load(G / f"{name}.parquet")
    new = load(G / f"{name}_yahoo.parquet")
    old["dow"] = old["datetime"].dt.day_name()
    old["period"] = np.where(old["datetime"] >= "2024-03-01", "from_2024-03", "before_2024-03")

    print(f"\n{'=' * 20} {name.upper()} {'=' * 20}")
    print(f"dòng file cũ: {len(old)} | dòng Yahoo: {len(new)}")
    print("dòng Chủ nhật: file cũ =", int((old['datetime'].dt.dayofweek == 6).sum()),
          "| Yahoo =", int((new['datetime'].dt.dayofweek == 6).sum()))

    # Các ngày quanh phiên sập 2024-08-05: so close hai nguồn cạnh nhau
    w_old = old[(old.datetime >= "2024-07-31") & (old.datetime <= "2024-08-08")]
    w_new = new[(new.datetime >= "2024-07-31") & (new.datetime <= "2024-08-08")]
    print("\n-- File cũ quanh 2024-08-05 --")
    print(w_old[["datetime", "dow", "close"]].to_string(index=False))
    print("-- Yahoo quanh 2024-08-05 --")
    print(w_new.assign(dow=w_new["datetime"].dt.day_name())[["datetime", "dow", "close"]].to_string(index=False))

    res = match_by_shift(old, new)

    for period, g in old.groupby("period"):
        r = res.loc[g.index]
        print(f"\n-- [{period}] tỉ lệ khớp close theo độ lệch ngày k (k=0 là không lệch) --")
        print(r.mean().round(3).to_string())
        by_dow = r.groupby(g["dow"]).mean().round(2)
        print("-- chi tiết theo thứ của file cũ --")
        print(by_dow.to_string())
        for dow, row in by_dow.iterrows():
            summary.append({"index": name, "period": period, "old_dow": dow,
                            "n_rows": int((g["dow"] == dow).sum()),
                            **{f"match_k{k:+d}": row[k] for k in SHIFTS}})

    none = ~res.any(axis=1)
    print(f"\nDòng file cũ KHÔNG khớp Yahoo ở bất kỳ độ lệch nào: {int(none.sum())}")
    if none.any():
        print(old.loc[none, ["datetime", "dow", "close"]].head(10).to_string(index=False))

pd.DataFrame(summary).to_csv(QC / "kospi_nikkei_shift_check.csv", index=False)
print("\nĐã lưu qc/kospi_nikkei_shift_check.csv")