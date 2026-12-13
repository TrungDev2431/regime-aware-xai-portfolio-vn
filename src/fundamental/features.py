import numpy as np
import pandas as pd

from fundamental.pit import safe_div


def calculate_ttm(df: pd.DataFrame, flow_columns: list) -> pd.DataFrame:
    """
    Calculate Trailing Twelve Months (TTM) for specified flow columns.
    Assumes df is sorted by ticker and period_end, and contains quarterly data.
    Requires exactly 4 consecutive quarters to compute TTM safely (265 <= days_diff <= 285).
    """
    df = df.copy().sort_values(by=["ticker", "period_end"])

    # Calculate period differences to ensure they are consecutive quarters
    # Check distance to the quarter 3 periods ago (start of 4-quarter window)
    days_diff_ttm = (df["period_end"] - df.groupby("ticker")["period_end"].shift(3)).dt.days
    valid_ttm = (days_diff_ttm >= 265) & (days_diff_ttm <= 285)

    for col in flow_columns:
        if col in df.columns:
            ttm_col = f"{col}_ttm"
            df[ttm_col] = (
                df.groupby("ticker")[col]
                .rolling(window=4, min_periods=4)
                .sum()
                .reset_index(level=0, drop=True)
            )
            # Mask invalid gaps
            df.loc[~valid_ttm, ttm_col] = np.nan

    return df


def calculate_ttm_from_ytd(df: pd.DataFrame, ytd_columns: list[str]) -> pd.DataFrame:
    """
    Convert Year-to-Date (YTD) cumulative Cash Flow items from CafeF into:
      1. `{col}_q`: discrete single-quarter flow (Q1 = YTD Q1; Q2-Q4 = YTD(y, q) - YTD(y, q-1))
      2. `{col}_ttm`: Trailing Twelve Months computed purely from past/current YTD reports:
         - Q4 -> YTD(y, 4)
         - Q1, Q2, Q3 -> YTD(y, q) + YTD(y - 1, 4) - YTD(y - 1, q) (only when all 3 are non-null)
    Strictly PIT-safe (never uses future rows) and isolated per ticker.
    """
    df = df.copy().sort_values(by=["ticker", "period_end"]).reset_index(drop=True)
    p_end = pd.to_datetime(df["period_end"])
    years = p_end.dt.year
    quarters = ((p_end.dt.month - 1) // 3 + 1)

    for col in ytd_columns:
        if col not in df.columns:
            continue
        q_vals = np.full(len(df), np.nan, dtype="float64")
        ttm_vals = np.full(len(df), np.nan, dtype="float64")

        for idx in df.groupby("ticker", sort=False).groups.values():
            # Map (year, quarter) -> ytd value seen so far for this ticker
            ytd_map: dict[tuple[int, int], float] = {}
            for i in idx:
                val = df.at[i, col]
                yr = int(years.iat[i])
                qt = int(quarters.iat[i])
                if pd.notna(val):
                    ytd_map[(yr, qt)] = float(val)

                if pd.isna(val):
                    continue

                # Discrete quarter
                if qt == 1:
                    q_vals[i] = float(val)
                else:
                    prev_q_same_yr = ytd_map.get((yr, qt - 1))
                    if prev_q_same_yr is not None:
                        q_vals[i] = float(val) - prev_q_same_yr

                # TTM from YTD
                if qt == 4:
                    ttm_vals[i] = float(val)
                else:
                    prev_y_q4 = ytd_map.get((yr - 1, 4))
                    prev_y_q = ytd_map.get((yr - 1, qt))
                    if prev_y_q4 is not None and prev_y_q is not None:
                        ttm_vals[i] = float(val) + prev_y_q4 - prev_y_q

        df[f"{col}_q"] = q_vals
        df[f"{col}_ttm"] = ttm_vals

    return df


def calculate_ratios(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate accounting ratios that do not require daily market price.
    All divisions go through safe_div: denominator <= 0 or NaN -> NaN (no inf, no fillna(0)).
    Averages use the current quarter and the same quarter one year earlier (lag 4).
    """
    df = df.copy().sort_values(["ticker", "period_end"])
    g = df.groupby("ticker")
    lag4_ok = (df["period_end"] - g["period_end"].shift(4)).dt.days.between(360, 370)

    # Balance sheet averages for profitability denominators
    for col in ["total_equity", "total_assets"]:
        if col in df.columns:
            prev = g[col].shift(4).where(lag4_ok)
            df[f"{col}_avg"] = (df[col] + prev) / 2

    # --- 1. Quality & Profitability ---
    if "net_income_ttm" in df.columns and "total_equity_avg" in df.columns:
        df["ROE_ttm"] = safe_div(df["net_income_ttm"], df["total_equity_avg"])
    if "net_income_ttm" in df.columns and "total_assets_avg" in df.columns:
        df["ROA_ttm"] = safe_div(df["net_income_ttm"], df["total_assets_avg"])

    if "gross_profit_ttm" in df.columns and "net_revenue_ttm" in df.columns:
        df["gross_margin_ttm"] = safe_div(df["gross_profit_ttm"], df["net_revenue_ttm"])

    if "operating_profit_ttm" in df.columns and "net_revenue_ttm" in df.columns:
        df["operating_margin_ttm"] = safe_div(df["operating_profit_ttm"], df["net_revenue_ttm"])

    if "net_income_ttm" in df.columns and "net_revenue_ttm" in df.columns:
        df["net_margin_ttm"] = safe_div(df["net_income_ttm"], df["net_revenue_ttm"])

    # Sector adaptation for net margin: banks use bank_total_income_ttm
    if "statement_type" in df.columns and "bank_total_income_ttm" in df.columns:
        bank_mask = df["statement_type"] == "bank"
        bank_net_margin = safe_div(df["net_income_ttm"], df["bank_total_income_ttm"])
        df.loc[bank_mask, "net_margin_ttm"] = bank_net_margin[bank_mask]

    # Per-share metrics (fundamental level)
    if "shares_outstanding" in df.columns:
        if "net_income_ttm" in df.columns:
            df["eps_ttm"] = safe_div(df["net_income_ttm"], df["shares_outstanding"])
        if "total_equity" in df.columns:
            df["book_value_per_share"] = safe_div(df["total_equity"], df["shares_outstanding"])

    # --- 2. Leverage & Liquidity ---
    if "short_term_debt" in df.columns or "long_term_debt" in df.columns:
        st_d = df["short_term_debt"] if "short_term_debt" in df.columns else pd.Series(np.nan, index=df.index)
        lt_d = df["long_term_debt"] if "long_term_debt" in df.columns else pd.Series(np.nan, index=df.index)
        has_any_debt = st_d.notna() | lt_d.notna()
        td = (st_d.fillna(0.0) + lt_d.fillna(0.0)).where(has_any_debt)
        if "statement_type" in df.columns:
            td = td.where(df["statement_type"] == "corporate", np.nan)
        df["total_debt"] = td
        if "total_equity" in df.columns:
            df["financial_debt_to_equity"] = safe_div(td, df["total_equity"])
        if "cash_and_equivalents" in df.columns:
            df["net_debt"] = td - df["cash_and_equivalents"].fillna(0.0)

    if "total_liabilities" in df.columns and "total_equity" in df.columns:
        df["debt_to_equity"] = safe_div(df["total_liabilities"], df["total_equity"])
    if "total_liabilities" in df.columns and "total_assets" in df.columns:
        df["debt_to_assets"] = safe_div(df["total_liabilities"], df["total_assets"])
    if "total_equity" in df.columns and "total_assets" in df.columns:
        df["equity_to_assets"] = safe_div(df["total_equity"], df["total_assets"])
    if "current_assets" in df.columns and "current_liabilities" in df.columns:
        df["current_ratio"] = safe_div(df["current_assets"], df["current_liabilities"])

    # Corporate interest coverage & true EBITDA
    if "operating_profit_ttm" in df.columns and "interest_expenses_ttm" in df.columns:
        df["interest_coverage"] = safe_div(df["operating_profit_ttm"], df["interest_expenses_ttm"].abs())
    if "operating_profit_ttm" in df.columns and "depreciation_ttm" in df.columns:
        ebitda = df["operating_profit_ttm"] + df["depreciation_ttm"].abs()
        if "statement_type" in df.columns:
            ebitda = ebitda.where(df["statement_type"] == "corporate", np.nan)
        df["ebitda_ttm"] = ebitda

    # Bank-specific loan to deposit
    if "customer_loans" in df.columns and "customer_deposits" in df.columns:
        df["loan_to_deposit"] = safe_div(df["customer_loans"], df["customer_deposits"])

    # --- 3. Cash Flow Metrics ---
    if "cfo_ttm" in df.columns and "net_income_ttm" in df.columns:
        df["cfo_to_net_income_ttm"] = safe_div(df["cfo_ttm"], df["net_income_ttm"])
    if "cfo_ttm" in df.columns and "total_assets_avg" in df.columns:
        df["ocf_to_assets"] = safe_div(df["cfo_ttm"], df["total_assets_avg"])

    # Free Cash Flow: prefer CFO - |CapEx| when capex_ttm is available; fallback to CFO + CFI
    if "cfo_ttm" in df.columns and ("capex_ttm" in df.columns or "cfi_ttm" in df.columns):
        if "capex_ttm" in df.columns and "cfi_ttm" in df.columns:
            fcf_capex = df["cfo_ttm"] - df["capex_ttm"].abs()
            fcf = fcf_capex.where(df["capex_ttm"].notna(), df["cfo_ttm"] + df["cfi_ttm"])
        elif "capex_ttm" in df.columns:
            fcf = df["cfo_ttm"] - df["capex_ttm"].abs()
        else:
            fcf = df["cfo_ttm"] + df["cfi_ttm"]
        # Inapplicable for financial institutions (banks, insurance, securities)
        if "statement_type" in df.columns:
            fcf = fcf.where(df["statement_type"] == "corporate", np.nan)
        df["free_cash_flow_ttm"] = fcf
        if "net_revenue_ttm" in df.columns:
            df["fcf_margin_ttm"] = safe_div(fcf, df["net_revenue_ttm"])

    # --- 4. Size (Quarterly Assets) ---
    if "total_assets" in df.columns:
        df["log_total_assets"] = np.log(df["total_assets"].where(df["total_assets"] > 0))

    return df


def calculate_growth_yoy(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate Year-over-Year (YoY) growth rates by comparing quarter t with quarter t-4.
    Strictly enforces 4-quarter lag window (360 <= days_diff <= 370).
    For net income and EPS, denominator must be > 0 to avoid distorted sign inversions.
    """
    df = df.copy().sort_values(["ticker", "period_end"])
    g = df.groupby("ticker")
    lag4_ok = (df["period_end"] - g["period_end"].shift(4)).dt.days.between(360, 370)

    # 1. Revenue Growth YoY (quarterly & TTM) with sector fallback
    rev = df["net_revenue"].copy() if "net_revenue" in df.columns else pd.Series(np.nan, index=df.index)
    rev_ttm = df["net_revenue_ttm"].copy() if "net_revenue_ttm" in df.columns else pd.Series(np.nan, index=df.index)

    if "statement_type" in df.columns:
        if "bank_total_income" in df.columns:
            bank_mask = df["statement_type"] == "bank"
            rev.loc[bank_mask] = df.loc[bank_mask, "bank_total_income"]
            if "bank_total_income_ttm" in df.columns:
                rev_ttm.loc[bank_mask] = df.loc[bank_mask, "bank_total_income_ttm"]
        if "insurance_premium" in df.columns:
            ins_mask = df["statement_type"] == "insurance"
            rev.loc[ins_mask] = df.loc[ins_mask, "insurance_premium"]
            if "insurance_premium_ttm" in df.columns:
                rev_ttm.loc[ins_mask] = df.loc[ins_mask, "insurance_premium_ttm"]

    temp = df[["ticker"]].copy()
    temp["rev"] = rev
    temp["rev_ttm"] = rev_ttm
    tg = temp.groupby("ticker")

    prev_rev = tg["rev"].shift(4).where(lag4_ok)
    df["revenue_growth_yoy"] = safe_div(rev - prev_rev, prev_rev)

    prev_rev_ttm = tg["rev_ttm"].shift(4).where(lag4_ok)
    df["revenue_ttm_growth_yoy"] = safe_div(rev_ttm - prev_rev_ttm, prev_rev_ttm)

    # 2. Net Income Growth YoY (quarterly & TTM)
    if "net_income" in df.columns:
        prev_ni = g["net_income"].shift(4).where(lag4_ok)
        # Only compute when past base was strictly positive to maintain economic meaning
        df["net_income_growth_yoy"] = safe_div(df["net_income"] - prev_ni, prev_ni)

    if "net_income_ttm" in df.columns:
        prev_ni_ttm = g["net_income_ttm"].shift(4).where(lag4_ok)
        df["net_income_ttm_growth_yoy"] = safe_div(df["net_income_ttm"] - prev_ni_ttm, prev_ni_ttm)

    # 3. EPS Growth YoY
    if "eps_ttm" in df.columns:
        prev_eps = g["eps_ttm"].shift(4).where(lag4_ok)
        df["eps_growth_yoy"] = safe_div(df["eps_ttm"] - prev_eps, prev_eps)

    # 4. Total Assets & Equity Growth YoY
    if "total_assets" in df.columns:
        prev_assets = g["total_assets"].shift(4).where(lag4_ok)
        df["asset_growth_yoy"] = safe_div(df["total_assets"] - prev_assets, prev_assets)

    if "total_equity" in df.columns:
        prev_equity = g["total_equity"].shift(4).where(lag4_ok)
        df["equity_growth_yoy"] = safe_div(df["total_equity"] - prev_equity, prev_equity)

    return df
