"""
s01c: Ingest and standardize market & price deliverables from Khoa (Alpha Platform lead).

Deliverables processed:
  1. data/quant_research_data/01_stock_vn30_orig_unadjusted/ -> data/external_inputs/prices_unadjusted.parquet
  2. data/quant_research_data/02_index_vn/vnindex.parquet -> data/external_inputs/trading_calendar.parquet
                                                          -> data/raw/market/index_daily.parquet
  3. data/quant_research_data/06_universe/sector_mapping.parquet -> data/raw/universe/sector_mapping.parquet
  4. data/quant_research_data/01_stock_vn30/ + unadjusted -> data/raw/market/stock_daily.parquet (real market panel)

Usage:
  python scripts/s01c_prepare_price_inputs.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from fundamental.io_utils import write_parquet


def compile_unadjusted_prices(src_dir: Path, out_path: Path) -> pd.DataFrame:
    """Read 49 unadjusted ticker parquet files and build standardized panel."""
    print(f"Reading unadjusted prices from: {src_dir}")
    dfs = []
    for f in sorted(src_dir.glob("*.parquet")):
        ticker = f.stem.upper().strip()
        df_t = pd.read_parquet(f)
        df_t["ticker"] = ticker
        dfs.append(df_t)

    if not dfs:
        raise FileNotFoundError(f"No parquet files found in {src_dir}")

    df = pd.concat(dfs, ignore_index=True)
    df = df.rename(columns={"datetime": "date", "close": "close_unadjusted"})

    # Alpha prices are in 1,000 VND; convert to VND to match financial statement VND figures
    if df["close_unadjusted"].median() < 1000:
        df["close_unadjusted"] = df["close_unadjusted"] * 1000.0

    df["date"] = pd.to_datetime(df["date"]).astype("datetime64[ns]")
    df["ticker"] = df["ticker"].astype(str).str.upper().str.strip()
    df["close_unadjusted"] = pd.to_numeric(df["close_unadjusted"], errors="coerce")

    # Filter positive close prices and sort
    df = df[df["close_unadjusted"] > 0].dropna(subset=["date", "ticker"])
    cols = ["date", "ticker", "close_unadjusted"]
    for extra in ["open", "high", "low", "volume", "value"]:
        if extra in df.columns:
            cols.append(extra)
    df = df[cols].sort_values(["date", "ticker"]).reset_index(drop=True)

    meta = {
        "source": "Alpha Platform (Khoa deliverable) - 01_stock_vn30_orig_unadjusted",
        "dataset_version": "v1.0",
        "price_unit": "VND",
        "n_tickers": str(df["ticker"].nunique()),
    }
    write_parquet(df, out_path, metadata=meta)
    print(f"  -> Saved {len(df):,} records ({df['ticker'].nunique()} tickers) to {out_path}")
    return df


def compile_trading_calendar(vnindex_path: Path, out_calendar: Path, out_market_idx: Path) -> pd.DataFrame:
    """Extract official HOSE trading calendar from VNINDEX and update market index."""
    print(f"Reading VNINDEX from: {vnindex_path}")
    df_idx = pd.read_parquet(vnindex_path)
    df_idx = df_idx.rename(columns={"datetime": "date"})
    df_idx["date"] = pd.to_datetime(df_idx["date"]).astype("datetime64[ns]")
    df_idx["index_name"] = "VNINDEX"

    # Filter out non-trading dates with zero volume if any
    df_idx = df_idx.sort_values("date").reset_index(drop=True)

    write_parquet(
        df_idx[["date", "index_name", "open", "high", "low", "close", "volume", "value"]],
        out_calendar,
        metadata={"source": "Alpha Platform - 02_index_vn/vnindex.parquet", "dataset_version": "v1.0"},
    )
    print(f"  -> Saved {len(df_idx):,} trading days to {out_calendar}")

    # Also sync data/raw/market/index_daily.parquet
    write_parquet(
        df_idx[["date", "index_name", "close"]],
        out_market_idx,
        metadata={"source": "Alpha Platform - 02_index_vn/vnindex.parquet", "dataset_version": "v1.0"},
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
        metadata={"source": "Alpha Platform - 06_universe/sector_mapping.parquet", "dataset_version": "v1.0"},
    )
    print(f"  -> Saved {len(df_sec)} sectors to {out_path}")


def compile_stock_daily_panel(adj_dir: Path, unadj_dir: Path, out_path: Path) -> None:
    """
    Build real stock_daily.parquet for technical features:
    29 adjusted tickers from 01_stock_vn30 + 20 unadjusted tickers with no transition events.
    """
    print(f"Compiling full adjusted stock_daily panel from {adj_dir} and {unadj_dir}...")
    adj_files = {f.stem.upper(): f for f in adj_dir.glob("*.parquet")}
    unadj_files = {f.stem.upper(): f for f in unadj_dir.glob("*.parquet")}

    all_tickers = sorted(set(adj_files.keys()) | set(unadj_files.keys()))
    dfs = []
    for t in all_tickers:
        # If adjusted version exists, use it; otherwise use unadjusted
        src_f = adj_files.get(t) or unadj_files.get(t)
        df_t = pd.read_parquet(src_f)
        df_t["ticker"] = t
        dfs.append(df_t)

    df_stock = pd.concat(dfs, ignore_index=True)
    df_stock = df_stock.rename(columns={"datetime": "date", "close": "adjusted_close", "value": "trading_value"})
    df_stock["date"] = pd.to_datetime(df_stock["date"]).astype("datetime64[ns]")
    df_stock["close"] = df_stock["adjusted_close"]

    # In Vietnam board, multiply by 1000 to get VND
    if df_stock["adjusted_close"].median() < 1000:
        for c in ["open", "high", "low", "close", "adjusted_close"]:
            if c in df_stock.columns:
                df_stock[c] = df_stock[c] * 1000.0

    df_stock = df_stock.sort_values(["date", "ticker"]).reset_index(drop=True)
    write_parquet(
        df_stock,
        out_path,
        metadata={
            "source": "Alpha Platform (Khoa) - 01_stock_vn30 + orig_unadjusted",
            "dataset_version": "v1.0",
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
    ext_dir.mkdir(parents=True, exist_ok=True)
    raw_market.mkdir(parents=True, exist_ok=True)
    raw_universe.mkdir(parents=True, exist_ok=True)

    # 1. Unadjusted prices for daily valuation
    compile_unadjusted_prices(
        base_khoa / "01_stock_vn30_orig_unadjusted",
        ext_dir / "prices_unadjusted.parquet",
    )

    # 2. Trading calendar
    compile_trading_calendar(
        base_khoa / "02_index_vn" / "vnindex.parquet",
        ext_dir / "trading_calendar.parquet",
        raw_market / "index_daily.parquet",
    )

    # 3. Sector mapping
    sync_sector_mapping(
        base_khoa / "06_universe" / "sector_mapping.parquet",
        raw_universe / "sector_mapping.parquet",
    )

    # 4. Stock daily panel
    compile_stock_daily_panel(
        base_khoa / "01_stock_vn30",
        base_khoa / "01_stock_vn30_orig_unadjusted",
        raw_market / "stock_daily.parquet",
    )

    print("\n[SUCCESS] Completed preparing all price inputs from Khoa's package.")


if __name__ == "__main__":
    main()
