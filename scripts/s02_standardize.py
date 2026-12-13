import glob
import os
import sys

import pandas as pd
import yaml

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
from fundamental.config import load_config
from fundamental.io_utils import write_parquet
from fundamental.processing import standardize_dataframe


def main():
    config = load_config()
    raw_dir = config.get("raw_dir", "data/raw")
    processed_dir = config.get("processed_dir", "data/processed")
    os.makedirs(processed_dir, exist_ok=True)
    
    lag_rules = config.get("lag_rules", {"quarterly_lag_days": 45, "annual_lag_days": 90})
    
    # Load mapping
    map_path = os.path.join("config", "fundamental_column_map.yaml")
    with open(map_path, "r", encoding="utf-8") as f:
        col_map = yaml.safe_load(f)
        
    reports = ["IncomeStatement", "BalanceSheet", "CashFlow"]
    
    for report in reports:
        print(f"\n--- Standardizing {report} ---")
        if report not in col_map:
            print(f"Mapping for {report} not found in yaml. Skipping.")
            continue
            
        report_map = col_map[report]
        
        # Find all raw parquet files for this report; process original files before *_backfill.parquet
        search_pattern = os.path.join(raw_dir, f"*_{report}_*.parquet")
        files = sorted(
            glob.glob(search_pattern),
            key=lambda p: (os.path.basename(p).endswith("_backfill.parquet"), p),
        )
        print(f"Found {len(files)} raw files for {report}.")
        
        all_dfs = []
        for file in files:
            ticker = os.path.basename(file).split("_")[0]
            try:
                df = pd.read_parquet(file)
            except (OSError, ValueError, KeyError) as e:
                print(f"Error reading {file}: {e}")
                continue
                
            std_df = standardize_dataframe(df, ticker, report, report_map, lag_rules)
            if not std_df.empty:
                std_df["_is_backfill"] = os.path.basename(file).endswith("_backfill.parquet")
                all_dfs.append(std_df)
                
        if all_dfs:
            master_df = pd.concat(all_dfs, ignore_index=True)
            # Prioritize original crawl over backfill and coalesce missing values without creating duplicate (ticker, period_end)
            master_df = master_df.sort_values(["ticker", "period_end", "_is_backfill"])
            master_df = master_df.drop(columns=["_is_backfill"])
            master_df = (
                master_df.groupby(["ticker", "period_end"], as_index=False, sort=False)
                .first()
                .sort_values(["ticker", "period_end"])
                .reset_index(drop=True)
            )
            print(f"Master {report} shape: {master_df.shape}")
            
            # Logic check example: 
            if report == "IncomeStatement" and "net_income" in master_df.columns:
                nans = master_df['net_income'].isna().sum()
                print(f"[Sanity Check] {report} - net_income NaNs: {nans}/{len(master_df)}")
                
            if report == "BalanceSheet" and "total_assets" in master_df.columns and "total_capital" in master_df.columns:
                # Check A == L + E
                diff = (master_df['total_assets'] - master_df['total_capital']).abs()
                mismatches = (diff > 1e-3).sum() # Allow small floating point diffs
                print(f"[Sanity Check] {report} - Assets != Liabilities + Equity in {mismatches} rows")
            
            out_path = os.path.join(processed_dir, f"{report}_standardized.parquet")
            # Enforce schema types to float for all metrics
            exclude_cols = ['ticker', 'period_end', 'available_date', 'fiscal_period', 'raw_period', 'statement']
            for col in master_df.columns:
                if col not in exclude_cols:
                    master_df[col] = master_df[col].astype(float)
                    
            write_parquet(
                master_df,
                out_path,
                metadata={
                    "source": config.get("source", "cafef_hybrid_and_price_history"),
                    "dataset_version": config.get("dataset_version", "v2.0"),
                    "schema_version": config.get("schema_version", "2.0"),
                    "statement": report,
                    "grain": "quarterly_raw_standardized",
                },
            )
            print(f"Saved standardized {report} to {out_path}")
        else:
            print(f"No valid data to standardize for {report}")

if __name__ == "__main__":
    main()
