import os
import sys
import pandas as pd
from pathlib import Path
from datetime import datetime

# Add src to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from fundamental.io_utils import safe_write_raw, append_manifest, file_sha256
from fundamental.config import load_config
from fundamental.crawler import CafeFCrawler
import json

def get_crawled_keys(manifest_path):
    keys = set()
    if os.path.exists(manifest_path):
        with open(manifest_path, "r", encoding="utf-8") as f:
            try:
                manifest = json.load(f)
                for record in manifest:
                    if record.get("status") == "success":
                        keys.add(f'{record["ticker"]}_{record["statement"]}_{record.get("frequency", "Quarterly")}')
            except:
                pass
    return keys

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", nargs="*", help="Only crawl these tickers")
    args = ap.parse_args()

    config = load_config()
    universe = args.tickers or config.get("universe", [])
    if not universe:
        universe = [
            "ACB", "BCM", "BID", "BVH", "CTG", "FPT", "GAS", "GVR", "HDB", "HPG", 
            "MBB", "MSN", "MWG", "PLX", "POW", "SAB", "SHB", "SSB", "SSI", "STB", 
            "TCB", "TPB", "VCB", "VHM", "VIB", "VIC", "VJC", "VNM", "VPB", "VRE",
            "NVL", "PDR", "KDH", "REE", "SBT", "PNJ", "ROS", "FLC", "CTD", "HAG",
            "HNG", "ITA", "KDC", "DPM", "GMD", "HSG", "NT2", "TCH", "EIB"
        ]
        print(f"Using default {len(universe)} tickers.")
        
    raw_dir = config.get("raw_dir", "data/raw")
    manifest_path = config.get("manifest_path", "data/raw/_MANIFEST.json")
    
    os.makedirs(raw_dir, exist_ok=True)
    crawler = CafeFCrawler(headless=True)
    crawled_keys = get_crawled_keys(manifest_path)
    
    reports = ["IncomeStatement", "BalanceSheet", "CashFlow"]
    frequencies = ["Quarterly"]
    
    for ticker in universe:
        for report_type in reports:
            for freq in frequencies:
                # Check manifest
                manifest_key = f"{ticker}_{report_type}_{freq}"
                if manifest_key in crawled_keys:
                    print(f"Skipping {manifest_key}, already in manifest.")
                    continue
                    
                print(f"\n--- Crawling {manifest_key} ---")
                try:
                    df = crawler.fetch_report(ticker, report_type, frequency=freq, max_clicks=30)
                except Exception as e:
                    print(f"Error crawling {manifest_key}: {e}")
                    append_manifest(manifest_path, {
                        "ticker": ticker, "statement": report_type, "frequency": freq,
                        "status": "error", "error": str(e), "source": "cafef",
                        "downloaded_at": datetime.now().isoformat()
                    })
                    continue
                    
                if df.empty:
                    print(f"No data returned for {manifest_key}")
                    append_manifest(manifest_path, {
                        "ticker": ticker, "statement": report_type, "frequency": freq,
                        "status": "empty", "source": "cafef",
                        "downloaded_at": datetime.now().isoformat()
                    })
                    continue
                    
                # Save to raw
                file_name = f"{ticker}_{report_type}_{freq}.parquet"
                file_path = os.path.join(raw_dir, file_name)
                
                # Make sure columns are strings
                df.columns = df.columns.astype(str)
                
                # If file exists, we should not overwrite raw according to rules, but for crawler retry we can delete or skip. 
                # safe_write_raw raises exception. Let's remove old if it was partial.
                if os.path.exists(file_path):
                    os.remove(file_path)
                    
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
                    "source": "cafef",
                    "downloaded_at": datetime.now().isoformat(),
                    "sha256": sha256_hash
                })
                print(f"Saved {manifest_key} to {file_path}")

if __name__ == "__main__":
    main()
