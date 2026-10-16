import pandas as pd
from pathlib import Path

RAW = Path("data/raw_external")
Path("qc").mkdir(exist_ok=True)

def load(p):
    df = pd.read_parquet(p)
    if isinstance(df.index, pd.DatetimeIndex) or (df.index.name or "").lower() in ("date", "time", "datetime"):
        df = df.reset_index()
    return df

rows, dates_by_file = [], {}

for p in sorted(RAW.rglob("*.parquet")):
    df = load(p)
    dcol = next((c for c in df.columns if str(c).lower() in ("date", "time", "datetime", "timestamp")), None)
    r = {"file": p.name, "folder": p.parent.name, "rows": len(df), "columns": "|".join(map(str, df.columns))}

    if dcol is None:
        r["note"] = "KHONG TIM THAY COT NGAY"
        rows.append(r)
        continue

    d = pd.to_datetime(df[dcol], errors="coerce").dt.normalize()
    r["date_unparseable"] = int(d.isna().sum())
    r["start"], r["end"] = d.min().date(), d.max().date()
    r["dup_dates"] = int(d.duplicated().sum())
    r["is_sorted"] = bool(d.dropna().is_monotonic_increasing)
    r["weekend_rows"] = int((d.dt.dayofweek >= 5).sum())
    r["missing_bdays"] = int(len(pd.bdate_range(d.min(), d.max()).difference(pd.DatetimeIndex(d.dropna().unique()))))
    dates_by_file[p.name] = set(d.dropna())

    num = df.select_dtypes("number")
    r["null_cells"] = int(num.isna().sum().sum())
    r["zero_cells"] = int((num == 0).sum().sum())
    r["negative_cells"] = int((num < 0).sum().sum())

    price = next((c for c in df.columns if str(c).lower() in ("close", "price", "value", "rate")), None)
    r["price_col"] = price
    if price is not None:
        ret = pd.to_numeric(df[price], errors="coerce").pct_change()
        r["extreme_gt15pct"] = int((ret.abs() > 0.15).sum())
        r["max_abs_ret"] = round(float(ret.abs().max()), 4)
    rows.append(r)

audit = pd.DataFrame(rows)
union = set().union(*dates_by_file.values())
audit["days_vs_union"] = audit["file"].map(lambda f: f"{len(dates_by_file.get(f, []))}/{len(union)}")

audit.to_csv("qc/macro_external_qc.csv", index=False, encoding="utf-8-sig")
pd.set_option("display.width", 250, "display.max_columns", None)
print(audit.to_string())