"""
s01c: Ingest and standardize market & price inputs for valuation and technical features.

Deliverables processed:
  1. Official HOSE trading calendar (excluding holidays & non-trading dates) ->
       data/external_inputs/trading_calendar.parquet
       data/raw/market/index_daily.parquet
  2. True unadjusted close prices (preferring data/raw/cafef_prices/ GiaDongCua * 1000;
     fallback to Khoa's 01_stock_vn30_orig_unadjusted only if cafef_prices is absent) ->
       data/external_inputs/prices_unadjusted.parquet
  3. Sector mapping -> data/raw/universe/sector_mapping.parquet
  4. Adjusted stock daily panel (29 fixed + 20 unadjusted from Khoa, filtered to HOSE calendar) ->
       data/raw/market/stock_daily.parquet

Usage:
  python scripts/s01c_prepare_price_inputs.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from fundamental.io_utils import write_parquet


def get_valid_hose_trading_dates(unadj_dir: Path, min_active_tickers: int = 10) -> pd.DatetimeIndex:
    """
    Identify genuine HOSE trading days (2018-2024) from Khoa's raw constituent files:
    a date is a real trading day iff >= `min_active_tickers` stocks have volume > 0.
    This cleanly drops all 78 Tet/national holidays and 2018-01-01 while preserving
    115 genuine trading days where Khoa's vnindex.parquet recorded volume == 0.
    """
    dfs = []
    for f in sorted(unadj_dir.glob("*.parquet")):
        df_t = pd.read_parquet(f, columns=["datetime", "volume"])
        df_t["ticker"] = f.stem.upper().strip()
        dfs.append(df_t)
    if not dfs:
        raise FileNotFoundError(f"No parquet files found in {unadj_dir}")

    panel = pd.concat(dfs, ignore_index=True)
    panel["date"] = pd.to_datetime(panel["datetime"]).astype("datetime64[ns]")
    active_counts = panel[panel["volume"] > 0].groupby("date")["ticker"].nunique()
    valid_dates = pd.DatetimeIndex(sorted(active_counts[active_counts >= min_active_tickers].index))
    print(f"Identified {len(valid_dates):,} genuine HOSE trading days (min_active={min_active_tickers}).")
    return valid_dates


def compile_unadjusted_prices(
    cafef_prices_dir: Path,
    khoa_unadj_dir: Path,
    valid_dates: pd.DatetimeIndex,
    out_path: Path,
) -> pd.DataFrame:
    """
    Build standardized true unadjusted daily price panel in VND.
    Strongly prefers CafeF PriceHistory (`GiaDongCua * 1000`) to prevent double-dilution look-ahead bias.
    """
    valid_date_set = set(valid_dates)
    cafef_files = sorted(cafef_prices_dir.glob("*_prices.parquet")) if cafef_prices_dir.exists() else []

    if cafef_files:
        print(f"Reading TRUE unadjusted prices from CafeF raw cache ({len(cafef_files)} files)...")
        dfs = [pd.read_parquet(f) for f in cafef_files]
        df = pd.concat(dfs, ignore_index=True)
        df["date"] = pd.to_datetime(df["date"]).astype("datetime64[ns]")
        df["ticker"] = df["ticker"].astype(str).str.upper().str.strip()
        df["close_unadjusted"] = pd.to_numeric(df["close_unadjusted"], errors="coerce")
        # Keep genuine HOSE trading dates (or valid positive-volume rows if outside 2018-2024 range)
        df = df[df["date"].isin(valid_date_set)]
        df = df[df["close_unadjusted"] > 0].dropna(subset=["date", "ticker"])
        df = df.drop_duplicates(subset=["date", "ticker"]).sort_values(["date", "ticker"]).reset_index(drop=True)
        cols = [c for c in ["date", "ticker", "close_unadjusted", "close_adjusted", "open_unadjusted", "high_unadjusted", "low_unadjusted", "volume", "value"] if c in df.columns]
        df = df[cols]
        meta = {
            "source": "cafef_price_history_unadjusted",
            "price_type": "true_unadjusted_close",
            "price_unit": "VND",
            "dataset_version": "v2.0",
            "schema_version": "2.0",
            "n_tickers": str(df["ticker"].nunique()),
        }
    else:
        print(f"WARNING: {cafef_prices_dir} not found; falling back to Khoa's {khoa_unadj_dir} (split-adjusted!).")
        dfs = []
        for f in sorted(khoa_unadj_dir.glob("*.parquet")):
            df_t = pd.read_parquet(f)
            df_t["ticker"] = f.stem.upper().strip()
            dfs.append(df_t)
        if not dfs:
            raise FileNotFoundError(f"No parquet files found in {khoa_unadj_dir}")
        df = pd.concat(dfs, ignore_index=True)
        df = df.rename(columns={"datetime": "date", "close": "close_unadjusted"})
        if df["close_unadjusted"].median() < 1000:
            df["close_unadjusted"] = df["close_unadjusted"] * 1000.0
        df["date"] = pd.to_datetime(df["date"]).astype("datetime64[ns]")
        df["ticker"] = df["ticker"].astype(str).str.upper().str.strip()
        df["close_unadjusted"] = pd.to_numeric(df["close_unadjusted"], errors="coerce")
        df = df[df["date"].isin(valid_date_set) & (df["close_unadjusted"] > 0)].dropna(subset=["date", "ticker"])
        df = df.drop_duplicates(subset=["date", "ticker"]).sort_values(["date", "ticker"]).reset_index(drop=True)
        cols = [c for c in ["date", "ticker", "close_unadjusted", "open", "high", "low", "volume", "value"] if c in df.columns]
        df = df[cols]
        meta = {
            "source": "Alpha Platform (Khoa deliverable) - 01_stock_vn30_orig_unadjusted (fallback)",
            "price_type": "alpha_pre_transition_fix",
            "price_unit": "VND",
            "dataset_version": "v2.0",
            "schema_version": "2.0",
            "n_tickers": str(df["ticker"].nunique()),
        }

    write_parquet(df, out_path, metadata=meta)
    print(f"  -> Saved {len(df):,} records ({df['ticker'].nunique()} tickers) to {out_path}")
    return df


def compile_trading_calendar(
    vnindex_path: Path,
    valid_dates: pd.DatetimeIndex,
    out_calendar: Path,
    out_market_idx: Path,
) -> pd.DataFrame:
    """Extract clean HOSE trading calendar from VNINDEX filtered to genuine trading days."""
    print(f"Reading VNINDEX from: {vnindex_path}")
    df_idx = pd.read_parquet(vnindex_path)
    df_idx = df_idx.rename(columns={"datetime": "date"})
    df_idx["date"] = pd.to_datetime(df_idx["date"]).astype("datetime64[ns]")
    df_idx["index_name"] = "VNINDEX"

    raw_len = len(df_idx)
    df_idx = df_idx[df_idx["date"].isin(set(valid_dates))].sort_values("date").reset_index(drop=True)
    print(f"  -> Filtered VNINDEX: {raw_len:,} raw rows -> {len(df_idx):,} genuine trading days (dropped {raw_len - len(df_idx)} holidays).")

    write_parquet(
        df_idx[["date", "index_name", "open", "high", "low", "close", "volume", "value"]],
        out_calendar,
        metadata={
            "source": "Alpha Platform - 02_index_vn/vnindex.parquet (holiday-filtered)",
            "dataset_version": "v2.0",
            "schema_version": "2.0",
        },
    )
    print(f"  -> Saved {len(df_idx):,} trading days to {out_calendar}")

    write_parquet(
        df_idx[["date", "index_name", "close"]],
        out_market_idx,
        metadata={
            "source": "Alpha Platform - 02_index_vn/vnindex.parquet (holiday-filtered)",
            "dataset_version": "v2.0",
            "schema_version": "2.0",
        },
    )
    print(f"  -> Updated market index daily: {out_market_idx}")
    return df_idx


def sync_sector_mapping(src_path: Path, out_path: Path) -> None:
    """Sync official sector mapping to universe data folder."""
    print(f"Syncing sector mapping from {src_path} -> {out_path}")
    df_sec = pd.read_parquet(src_path)
    df_sec["ticker"] = df_sec["ticker"].str.upper().str.strip()
    write_parquet(
        df_sec,
        out_path,
        metadata={
            "source": "Alpha Platform - 06_universe/sector_mapping.parquet",
            "dataset_version": "v2.0",
            "schema_version": "2.0",
        },
    )
    print(f"  -> Saved {len(df_sec)} sectors to {out_path}")


def compile_stock_daily_panel(
    adj_dir: Path,
    unadj_dir: Path,
    valid_dates: pd.DatetimeIndex,
    out_path: Path,
) -> None:
    """
    Build real adjusted stock_daily.parquet for technical features:
    29 adjusted tickers from 01_stock_vn30 + 20 unadjusted tickers with no transition events,
    filtered strictly to genuine HOSE trading days.
    """
    print(f"Compiling full adjusted stock_daily panel from {adj_dir} and {unadj_dir}...")
    adj_files = {f.stem.upper(): f for f in adj_dir.glob("*.parquet")}
    unadj_files = {f.stem.upper(): f for f in unadj_dir.glob("*.parquet")}

    all_tickers = sorted(set(adj_files.keys()) | set(unadj_files.keys()))
    dfs = []
    for t in all_tickers:
        src_f = adj_files.get(t) or unadj_files.get(t)
        df_t = pd.read_parquet(src_f)
        df_t["ticker"] = t
        dfs.append(df_t)

    df_stock = pd.concat(dfs, ignore_index=True)
    df_stock = df_stock.rename(columns={"datetime": "date", "close": "adjusted_close", "value": "trading_value"})
    df_stock["date"] = pd.to_datetime(df_stock["date"]).astype("datetime64[ns]")
    df_stock = df_stock[df_stock["date"].isin(set(valid_dates))].copy()
    df_stock["close"] = df_stock["adjusted_close"]

    # Alpha prices are in 1,000 VND; convert to VND
    if df_stock["adjusted_close"].median() < 1000:
        for c in ["open", "high", "low", "close", "adjusted_close"]:
            if c in df_stock.columns:
                df_stock[c] = df_stock[c] * 1000.0

    df_stock = df_stock.sort_values(["date", "ticker"]).reset_index(drop=True)
    write_parquet(
        df_stock,
        out_path,
        metadata={
            "source": "Alpha Platform (Khoa) - 01_stock_vn30 + orig_unadjusted (holiday-filtered)",
            "dataset_version": "v2.0",
            "schema_version": "2.0",
            "n_tickers": str(len(all_tickers)),
        },
    )
    print(f"  -> Saved {len(df_stock):,} rows ({len(all_tickers)} tickers) to {out_path}")


def main():
    base_khoa = ROOT / "data" / "quant_research_data"
    if not base_khoa.exists():
        sys.exit(f"Source folder not found: {base_khoa}")

    ext_dir = ROOT / "data" / "external_inputs"
    raw_market = ROOT / "data" / "raw" / "market"
    raw_universe = ROOT / "data" / "raw" / "universe"
    cafef_prices_dir = ROOT / "data" / "raw" / "cafef_prices"
    ext_dir.mkdir(parents=True, exist_ok=True)
    raw_market.mkdir(parents=True, exist_ok=True)
    raw_universe.mkdir(parents=True, exist_ok=True)

    valid_dates = get_valid_hose_trading_dates(base_khoa / "01_stock_vn30_orig_unadjusted")

    # 1. True unadjusted prices for daily valuation
    compile_unadjusted_prices(
        cafef_prices_dir,
        base_khoa / "01_stock_vn30_orig_unadjusted",
        valid_dates,
        ext_dir / "prices_unadjusted.parquet",
    )

    # 2. Clean HOSE trading calendar
    compile_trading_calendar(
        base_khoa / "02_index_vn" / "vnindex.parquet",
        valid_dates,
        ext_dir / "trading_calendar.parquet",
        raw_market / "index_daily.parquet",
    )

    # 3. Sector mapping
    sync_sector_mapping(
        base_khoa / "06_universe" / "sector_mapping.parquet",
        raw_universe / "sector_mapping.parquet",
    )

    # 4. Adjusted stock daily panel (holiday-filtered)
    compile_stock_daily_panel(
        base_khoa / "01_stock_vn30",
        base_khoa / "01_stock_vn30_orig_unadjusted",
        valid_dates,
        raw_market / "stock_daily.parquet",
    )

    print("\n[SUCCESS] Completed preparing all price inputs cleanly.")


if __name__ == "__main__":
    main()
