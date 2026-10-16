import pandas as pd, yfinance as yf
from datetime import datetime, timezone
from pathlib import Path

df = yf.download("^HSI", start="2018-01-01", end="2025-01-01",
                 auto_adjust=False, progress=False)
if isinstance(df.columns, pd.MultiIndex):
    df.columns = df.columns.get_level_values(0)

df = df.reset_index().rename(columns={"Date": "datetime", "Open": "open", "High": "high",
                                      "Low": "low", "Close": "close", "Volume": "volume"})
df = df[["datetime", "open", "high", "low", "close", "volume"]]
df["source"] = "yahoo_finance:^HSI"
df["downloaded_at"] = datetime.now(timezone.utc).isoformat()
df["dataset_version"] = "v1"
df["schema_version"] = "1.0"

out = Path("data/raw_external/global_index/hsi_yahoo.parquet")
assert not out.exists(), "File đã tồn tại, không ghi đè raw"
df.to_parquet(out, index=False)

print(len(df), df.datetime.min(), df.datetime.max())
print(df["close"].describe().round(0))
print(df.tail(2).to_string())