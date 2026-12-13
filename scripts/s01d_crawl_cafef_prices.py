"""
s01d: Crawl true daily unadjusted & adjusted prices from CafeF PriceHistory API.

Raw is immutable: existing files in data/raw/cafef_prices/ are skipped.
Output:
    data/raw/cafef_prices/{TICKER}_prices.parquet
    data/raw/cafef_prices/_MANIFEST.json

Usage:
    python scripts/s01d_crawl_cafef_prices.py
    python scripts/s01d_crawl_cafef_prices.py --tickers FPT HPG VCB --workers 4
"""
import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from fundamental.cafef_prices import fetch_unadjusted_history
from fundamental.io_utils import append_manifest, file_sha256, safe_write_raw
from fundamental.universe import UNIVERSE

OUT_DIR = ROOT / "data" / "raw" / "cafef_prices"
MANIFEST_PATH = OUT_DIR / "_MANIFEST.json"


def _crawl_one(ticker: str, start_year: int, end_year: int) -> tuple[str, dict]:
    out_path = OUT_DIR / f"{ticker}_prices.parquet"
    if out_path.exists():
        return "skipped", {"ticker": ticker, "status": "skipped_exists"}

    rec = {
        "ticker": ticker,
        "source": "cafef_price_history",
        "start_year": start_year,
        "end_year": end_year,
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        df = fetch_unadjusted_history(ticker, start_year=start_year, end_year=end_year)
    except Exception as exc:  # noqa: BLE001
        rec.update(status="error", error=str(exc))
        return "error", rec

    if df.empty:
        rec.update(status="empty", row_count=0)
        return "empty", rec

    safe_write_raw(df, out_path)
    rec.update(
        status="success",
        file_path=os.path.relpath(out_path, ROOT),
        row_count=len(df),
        min_date=df["date"].min().strftime("%Y-%m-%d"),
        max_date=df["date"].max().strftime("%Y-%m-%d"),
        sha256=file_sha256(out_path),
    )
    return "success", rec


def main():
    ap = argparse.ArgumentParser(description="Crawl true unadjusted prices from CafeF")
    ap.add_argument("--tickers", nargs="*", help="Subset of tickers to crawl")
    ap.add_argument("--start-year", type=int, default=2018)
    ap.add_argument("--end-year", type=int, default=2024)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    tickers = [t.upper().strip() for t in (args.tickers or UNIVERSE)]
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    stats = {"success": 0, "skipped": 0, "empty": 0, "error": 0}
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = {
            pool.submit(_crawl_one, t, args.start_year, args.end_year): t
            for t in tickers
        }
        for fut in as_completed(futures):
            status, rec = fut.result()
            stats[status] += 1
            if status != "skipped":
                append_manifest(MANIFEST_PATH, rec)
                if status == "success":
                    print(
                        f"[{rec['ticker']}] OK: {rec['row_count']} rows "
                        f"({rec['min_date']}..{rec['max_date']})"
                    )
                else:
                    print(f"[{rec['ticker']}] {status.upper()}: {rec.get('error', '')}")

    print("\nPRICE CRAWL SUMMARY:", json.dumps(stats))


if __name__ == "__main__":
    main()
