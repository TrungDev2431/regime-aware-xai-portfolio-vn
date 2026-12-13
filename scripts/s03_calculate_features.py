"""
s03: build the quarterly Point-in-Time fundamental table + accounting features.

Inputs : data/processed/{IncomeStatement,BalanceSheet,CashFlow}_standardized.parquet  (s02)
         data/raw/cafef_api/*_Summary.parquet                                         (s01b)
Outputs: data/processed/fundamental_pit.parquet
         data/features/fundamental_features.parquet  (same content, kept for compatibility)
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
from fundamental.config import load_config
from fundamental.features import (
    calculate_growth_yoy,
    calculate_ratios,
    calculate_ttm,
    calculate_ttm_from_ytd,
)
from fundamental.io_utils import write_parquet
from fundamental.pit import (
    FIN_TYPES,
    apply_statement_type,
    assign_available_date,
    clean_share_capital,
    filter_window,
    load_summary_wide,
    mask_source_spikes,
    merge_statements,
    statement_types,
)
from fundamental.universe import UNIVERSE

PAR_VALUE = 10_000  # VND per share

# IncomeStatement items from CafeF are discrete single-quarter flows -> sum 4 quarters for TTM
INCOME_FLOW_ITEMS = [
    'net_revenue', 'cogs', 'gross_profit', 'financial_income', 'financial_expenses',
    'interest_expenses', 'selling_expenses', 'general_and_admin_expenses',
    'operating_profit', 'profit_before_tax', 'current_cit', 'net_income',
    'net_income_parent', 'bank_total_income', 'insurance_premium',
]

# CashFlow items from CafeF are Year-to-Date (YTD) cumulative -> use YTD-aware TTM formula
CASHFLOW_YTD_ITEMS = [
    'cfo', 'cfi', 'cff', 'net_cash_flow',
    'depreciation', 'capex', 'dividends_paid',
]


def main():
    config = load_config()
    processed_dir = config.get("processed_dir", "data/processed")
    features_dir = config.get("features_dir", "data/features")
    api_dir = os.path.join("data", "raw", "cafef_api")
    lag_cfg = config.get("lag_rules", {})
    lag = lag_cfg.get("quarterly_lag_days", 45)
    annual_lag = lag_cfg.get("annual_lag_days", 90)
    start = "2016-10-01"   # keep 2016Q4 for lags / YoY of 2017
    end = config.get("date_range", {}).get("end", "2024-12-31")
    os.makedirs(features_dir, exist_ok=True)

    frames = []
    for s in ["IncomeStatement", "BalanceSheet", "CashFlow"]:
        p = os.path.join(processed_dir, f"{s}_standardized.parquet")
        frames.append(pd.read_parquet(p) if os.path.exists(p) else None)

    detailed = merge_statements(frames)
    summary = load_summary_wide(api_dir)
    tickers = sorted(set(detailed["ticker"]) | set(summary["ticker"]))
    types = statement_types(summary, tickers)

    df = apply_statement_type(detailed, summary, types)
    df = filter_window(df, start, end)
    df = mask_source_spikes(df, ["total_assets", "total_equity", "customer_loans", "customer_deposits"], FIN_TYPES)
    bank = df["statement_type"] == "bank"
    df.loc[bank, "total_liabilities"] = df.loc[bank, "total_assets"] - df.loc[bank, "total_equity"]
    df = clean_share_capital(df)

    calendar = None
    for cal_path in (
        os.path.join("data", "external_inputs", "trading_calendar.parquet"),
        os.path.join("data", "raw", "market", "index_daily.parquet"),
    ):
        if os.path.exists(cal_path):
            try:
                cal_df = pd.read_parquet(cal_path)
                calendar = pd.DatetimeIndex(cal_df["date"])
                break
            except (OSError, ValueError, KeyError):
                calendar = None

    df = assign_available_date(df, lag, calendar=calendar, q4_lag_days=annual_lag)

    # Shares reconstructed from charter capital (par 10,000 VND); invalid -> NaN
    df["shares_outstanding"] = (df["share_capital"] / PAR_VALUE).where(df["share_capital"] > 0)

    df = calculate_ttm(df, INCOME_FLOW_ITEMS)
    df = calculate_ttm_from_ytd(df, CASHFLOW_YTD_ITEMS)
    df = calculate_ratios(df)
    df = calculate_growth_yoy(df)

    # Drop raw summary helper columns from the published table
    df = df.drop(columns=[c for c in df.columns if c.startswith("sum_")])
    num = df.select_dtypes("number").columns
    df[num] = df[num].replace([np.inf, -np.inf], np.nan)

    lead = ["ticker", "statement_type", "fiscal_period", "period_end", "available_date", "date_source"]
    df = df[lead + [c for c in df.columns if c not in lead]]
    df = df.sort_values(["ticker", "period_end"]).reset_index(drop=True)

    print(f"rows={len(df)} tickers={df.ticker.nunique()} cols={df.shape[1]}")
    print("statement_type:", df.drop_duplicates('ticker').statement_type.value_counts().to_dict())
    missing_universe = sorted(set(UNIVERSE) - set(df.ticker))
    print("universe tickers missing:", missing_universe)

    meta = {
        "source": config.get("source", "cafef_hybrid_and_price_history"),
        "dataset_version": config.get("dataset_version", "v2.0"),
        "schema_version": config.get("schema_version", "2.0"),
        "grain": "quarterly",
        "n_tickers": str(df["ticker"].nunique()),
        "q1_q3_lag_days": str(lag),
        "q4_lag_days": str(annual_lag),
    }
    out1 = os.path.join(processed_dir, "fundamental_pit.parquet")
    out2 = os.path.join(processed_dir, "fundamental_features_quarterly.parquet")
    write_parquet(df, out1, metadata=meta)
    write_parquet(df, out2, metadata=meta)
    print(f"Saved {out1}\nSaved {out2}")


if __name__ == "__main__":
    main()
