import numpy as np
import pandas as pd


def calculate_ttm(df: pd.DataFrame, flow_columns: list) -> pd.DataFrame:
    """
    Calculate Trailing Twelve Months (TTM) for specified flow columns.
    Assumes df is sorted by ticker and period_end, and contains quarterly data.
    Requires exactly 4 consecutive quarters to compute TTM safely.
    """
    df = df.copy()
    
    # Ensure sorted
    df = df.sort_values(by=['ticker', 'period_end'])
    
    # Calculate period differences to ensure they are consecutive quarters
    # Check distance to the quarter 4 periods ago (should be 1 year)
    df['prev_period_end_4'] = df.groupby('ticker')['period_end'].shift(4)
    
    # Actually, the rolling sum of 4 quarters includes the current quarter.
    # To check if the 4 quarters are consecutive, we can check if the distance to shift(3) is ~275 days
    # OR we can just check if shift(4) is ~365 days, which means 4 steps took 1 year.
    # Let's check shift(3) for the start of the 4-quarter window.
    df['days_diff_ttm'] = (df['period_end'] - df.groupby('ticker')['period_end'].shift(3)).dt.days
    
    # Valid TTM condition: 3 quarters diff is roughly 270-280 days
    # (Q1 to Q4 is ~275 days, Q2 to Q1 next year is ~274 days, etc)
    valid_ttm = (df['days_diff_ttm'] >= 265) & (df['days_diff_ttm'] <= 285)
    
    for col in flow_columns:
        if col in df.columns:
            ttm_col = f"{col}_ttm"
            # Rolling sum of 4 quarters
            df[ttm_col] = df.groupby('ticker')[col].rolling(window=4, min_periods=4).sum().reset_index(level=0, drop=True)
            # Mask invalid gaps
            df.loc[~valid_ttm, ttm_col] = np.nan
            
    # Clean up temporary columns
    df = df.drop(columns=['prev_period_end_4', 'days_diff_ttm'])
    return df

def calculate_ratios(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate accounting ratios that do not require market price/shares.
    All divisions go through safe_div: denominator <= 0 or NaN -> NaN (no inf, no fillna(0)).
    Averages use the current quarter and the same quarter one year earlier, only when that
    earlier row is exactly 4 quarters back (otherwise NaN).
    """
    from fundamental.pit import safe_div

    df = df.copy().sort_values(["ticker", "period_end"])
    g = df.groupby("ticker")
    lag4_ok = ((df["period_end"] - g["period_end"].shift(4)).dt.days.between(360, 370))

    for col in ["total_equity", "total_assets"]:
        if col in df.columns:
            prev = g[col].shift(4).where(lag4_ok)
            df[f"{col}_avg"] = (df[col] + prev) / 2

    if "net_income_ttm" in df.columns:
        df["ROE_ttm"] = safe_div(df["net_income_ttm"], df["total_equity_avg"])
        df["ROA_ttm"] = safe_div(df["net_income_ttm"], df["total_assets_avg"])

    if "gross_profit_ttm" in df.columns and "net_revenue_ttm" in df.columns:
        df["gross_margin_ttm"] = safe_div(df["gross_profit_ttm"], df["net_revenue_ttm"])
    if "net_income_ttm" in df.columns and "net_revenue_ttm" in df.columns:
        df["net_margin_ttm"] = safe_div(df["net_income_ttm"], df["net_revenue_ttm"])

    # Liquidity & Leverage
    if "total_liabilities" in df.columns and "total_equity" in df.columns:
        df["debt_to_equity"] = safe_div(df["total_liabilities"], df["total_equity"])
    if "total_equity" in df.columns and "total_assets" in df.columns:
        df["equity_to_assets"] = safe_div(df["total_equity"], df["total_assets"])
    if "current_assets" in df.columns and "current_liabilities" in df.columns:
        df["current_ratio"] = safe_div(df["current_assets"], df["current_liabilities"])

    # Bank-specific
    if "customer_loans" in df.columns and "customer_deposits" in df.columns:
        df["loan_to_deposit"] = safe_div(df["customer_loans"], df["customer_deposits"])

    # Cash flow quality
    if "cfo_ttm" in df.columns and "net_income_ttm" in df.columns:
        df["cfo_to_net_income_ttm"] = safe_div(df["cfo_ttm"], df["net_income_ttm"])

    return df
