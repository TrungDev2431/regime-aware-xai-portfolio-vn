"""
s01b: crawl CafeF summary statements (JSON API) for all tickers.
Raw is immutable: existing files are skipped. Output: data/raw/cafef_api/{TICKER}_{Summary}.parquet
plus manifest data/raw/cafef_api/_MANIFEST.json
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
from fundamental.cafef_api import SUMMARY_TYPES, fetch_summary
from fundamental.io_utils import (
    append_manifest,
    file_sha256,
    safe_write_raw,
)
from fundamental.universe import UNIVERSE

OUT_DIR = os.path.join("data", "raw", "cafef_api")
MANIFEST = os.path.join(OUT_DIR, "_MANIFEST.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", nargs="*")
    args = ap.parse_args()
    tickers = args.tickers or UNIVERSE
    os.makedirs(OUT_DIR, exist_ok=True)

    stats = {"success": 0, "skipped_exists": 0, "empty": 0, "error": 0}
    for t in tickers:
        for type_id, name in SUMMARY_TYPES.items():
            path = os.path.join(OUT_DIR, f"{t}_{name}.parquet")
            if os.path.exists(path):
                stats["skipped_exists"] += 1
                continue
            rec = {"ticker": t, "statement": name, "source": "cafef_api",
                   "downloaded_at": datetime.now(timezone.utc).isoformat()}
            try:
                df = fetch_summary(t, type_id)
            except Exception as e:  # noqa: BLE001 - keep looping on failure
                rec.update(status="error", error=str(e))
                append_manifest(MANIFEST, rec)
                stats["error"] += 1
                print(f"[{t}] {name}: ERROR {e}")
                continue
            if df.empty:
                rec.update(status="empty")
                append_manifest(MANIFEST, rec)
                stats["empty"] += 1
                print(f"[{t}] {name}: empty")
                continue
            safe_write_raw(df, path)
            rec.update(status="success", file_path=path, row_count=len(df),
                       n_periods=int(df["time"].nunique()), sha256=file_sha256(path))
            append_manifest(MANIFEST, rec)
            stats["success"] += 1
            print(f"[{t}] {name}: {df['time'].nunique()} periods")
    print("\nSUMMARY:", json.dumps(stats))


if __name__ == "__main__":
    main()
