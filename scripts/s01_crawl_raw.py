import os
import sys
from datetime import datetime, timezone

# Add src to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

import json

from fundamental.cafef_api import fetch_detailed_report_api
from fundamental.config import load_config
from fundamental.crawler import CafeFCrawler
from fundamental.io_utils import append_manifest, file_sha256, safe_write_raw
from fundamental.universe import UNIVERSE


def get_crawled_keys(manifest_path):
    keys = set()
    if os.path.exists(manifest_path):
        with open(manifest_path, "r", encoding="utf-8") as f:
            try:
                manifest = json.load(f)
                for record in manifest:
                    if record.get("status") == "success":
                        fp = os.path.basename(record.get("file_path", ""))
                        if fp.endswith("_backfill.parquet"):
                            keys.add(f'{record["ticker"]}_{record["statement"]}_{record.get("frequency", "Quarterly")}_backfill')
                        else:
                            keys.add(f'{record["ticker"]}_{record["statement"]}_{record.get("frequency", "Quarterly")}')
            except (json.JSONDecodeError, OSError):
                pass
    return keys

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", nargs="*", help="Only crawl these tickers")
    ap.add_argument("--backfill", action="store_true",
                    help="Crawl full historical BalanceSheet (2016-2024) into *_backfill.parquet without overwriting raw")
    ap.add_argument("--playwright", action="store_true",
                    help="Use legacy Playwright HTML scraper instead of apiweb.cafef.vn JSON API")
    args = ap.parse_args()

    config = load_config()
    universe = args.tickers or UNIVERSE
    print(f"Using {len(universe)} tickers.")
        
    raw_dir = config.get("raw_dir", "data/raw")
    manifest_path = config.get("manifest_path", "data/raw/_MANIFEST.json")
    
    os.makedirs(raw_dir, exist_ok=True)
    crawler = CafeFCrawler(headless=True) if args.playwright else None
    crawled_keys = get_crawled_keys(manifest_path)
    
    reports = ["BalanceSheet"] if args.backfill else ["IncomeStatement", "BalanceSheet", "CashFlow"]
    frequencies = ["Quarterly"]
    
    for ticker in universe:
        for report_type in reports:
            for freq in frequencies:
                suffix = "_backfill" if args.backfill else ""
                file_name = f"{ticker}_{report_type}_{freq}{suffix}.parquet"
                file_path = os.path.join(raw_dir, file_name)
                manifest_key = f"{ticker}_{report_type}_{freq}{suffix}"
                if manifest_key in crawled_keys or os.path.exists(file_path):
                    print(f"Skipping {manifest_key}, already exists.")
                    continue
                    
                print(f"\n--- Crawling {manifest_key} ---")
                source_tag = "cafef_playwright" if args.playwright else "cafef_apiweb"
                try:
                    if args.playwright and crawler is not None:
                        df = crawler.fetch_report(ticker, report_type, frequency=freq, max_clicks=30)
                    else:
                        df = fetch_detailed_report_api(ticker, report_type, start_year=2016, end_year=2024)
                except Exception as e:  # noqa: BLE001
                    print(f"Error crawling {manifest_key}: {e}")
                    append_manifest(manifest_path, {
                        "ticker": ticker, "statement": report_type, "frequency": freq,
                        "status": "error", "error": str(e), "source": source_tag,
                        "downloaded_at": datetime.now(timezone.utc).isoformat()
                    })
                    continue

                if df.empty:
                    print(f"No data returned for {manifest_key}")
                    append_manifest(manifest_path, {
                        "ticker": ticker, "statement": report_type, "frequency": freq,
                        "status": "empty", "source": source_tag,
                        "downloaded_at": datetime.now(timezone.utc).isoformat()
                    })
                    continue

                # Make sure columns are strings
                df.columns = df.columns.astype(str)

                safe_write_raw(df, file_path)

                # Update manifest
                sha256_hash = file_sha256(file_path)
                append_manifest(manifest_path, {
                    "ticker": ticker,
                    "statement": report_type,
                    "frequency": freq,
                    "status": "success",
                    "file_path": file_path,
                    "row_count": len(df),
                    "source": source_tag,
                    "downloaded_at": datetime.now(timezone.utc).isoformat(),
                    "sha256": sha256_hash
                })
                print(f"Saved {manifest_key} to {file_path} (shape={df.shape})")

if __name__ == "__main__":
    main()
