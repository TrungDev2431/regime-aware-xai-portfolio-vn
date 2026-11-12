"""
s05: Build the daily Point-in-Time Valuation table (valuation_pit.parquet).

Inputs : data/processed/fundamental_pit.parquet
         data/external_inputs/prices_unadjusted.parquet (from Khoa / Market Data Lead)
Outputs: data/processed/valuation_pit.parquet

Usage:
    python scripts/s05_valuation_daily.py
    python scripts/s05_valuation_daily.py --fixture   # generate test panel when awaiting Khoa's price feed
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from fundamental.config import load_config
from fundamental.universe import UNIVERSE
from fundamental.valuation import (
    asof_join_daily,
    compute_daily_valuation,
    load_unadjusted_prices,
)


def create_demo_price_fixture(trading_dates: pd.DatetimeIndex, tickers: list[str]) -> pd.DataFrame:
    """Generate realistic unadjusted prices for technical verification when price feed is pending."""
    rows = []
    for t in tickers:
        base_price = 25_000.0 + (hash(t) % 40) * 1_000.0
        # Deterministic pseudo-random walk
        np.random.seed(abs(hash(t)) % 10000)
        daily_returns = np.random.normal(0.0003, 0.015, size=len(trading_dates))
        prices = base_price * np.exp(np.cumsum(daily_returns))
        for d, p in zip(trading_dates, prices):
            rows.append({"date": d, "ticker": t, "close_unadjusted": round(float(p), 0)})
    return pd.DataFrame(rows)


def find_price_source() -> Path | None:
    """Search possible locations for Khoa's unadjusted price data."""
    candidates = [
        Path("data/external_inputs/prices_unadjusted.parquet"),
        Path("data/external_inputs/prices_unadjusted.csv"),
        Path("data/quant_research_data/01_stock_vn30_orig_unadjusted"),
        Path("data/external_inputs/01_stock_vn30_orig_unadjusted"),
        Path("../quant_research_data/01_stock_vn30_orig_unadjusted"),
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def main():
    parser = argparse.ArgumentParser(description="Build daily valuation PIT table")
    parser.add_argument("--fixture", action="store_true", help="Use generated test fixture if price source is missing")
    args = parser.parse_args()

    config = load_config()
    processed_dir = config.get("processed_dir", "data/processed")
    fpit_path = os.path.join(processed_dir, "fundamental_pit.parquet")

    if not os.path.exists(fpit_path):
        sys.exit(f"Fundamental PIT table not found: {fpit_path}. Run s03 first.")

    fpit = pd.read_parquet(fpit_path)
    price_src = find_price_source()

    if price_src is not None:
        print(f"Loading unadjusted prices from: {price_src}")
        prices = load_unadjusted_prices(price_src, tickers=UNIVERSE)
    elif args.fixture or os.environ.get("RUN_VALUATION_FIXTURE") == "1":
        print("Using deterministic price fixture for technical validation...")
        idx_path = "data/raw/market/index_daily.parquet"
        if os.path.exists(idx_path):
            dates = pd.DatetimeIndex(pd.read_parquet(idx_path)["date"])
            dates = dates[dates >= pd.Timestamp("2017-01-01")]
        else:
            dates = pd.bdate_range(start="2017-01-01", end="2024-12-31")
        prices = create_demo_price_fixture(dates, UNIVERSE)
    else:
        print("NOTE: Official prices_unadjusted not found in data/external_inputs/.")
        print("Run with --fixture to generate a technical verification panel, or place Khoa's price feed in data/external_inputs/prices_unadjusted.parquet.")
        return

    print(f"Loaded {len(prices):,} daily price records across {prices['ticker'].nunique()} tickers.")
    merged = asof_join_daily(prices, fpit)
    val = compute_daily_valuation(merged)

    lead = [
        "date", "ticker", "statement_type", "fiscal_period", "period_end", "available_date",
        "close_unadjusted", "shares_outstanding", "market_cap", "log_market_cap", "enterprise_value",
        "PE", "PB", "PS", "EV_EBITDA", "earnings_yield", "book_to_market", "sales_to_price", "FCF_yield",
        "stale_fundamental",
    ]
    val = val[[c for c in lead if c in val.columns] + [c for c in val.columns if c not in lead]]
    out_path = os.path.join(processed_dir, "valuation_pit.parquet")
    val.to_parquet(out_path, index=False)
    print(f"Saved daily valuation PIT table: {out_path} ({len(val):,} rows, {val.shape[1]} columns)")


if __name__ == "__main__":
    main()
