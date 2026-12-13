"""
Daily valuation Point-in-Time module.

Provides:
    load_unadjusted_prices  -> Load and standardize raw unadjusted price panel
    asof_join_daily         -> Backward merge_asof joining quarterly PIT fundamental data onto daily trading dates
    compute_daily_valuation -> Compute Market Cap, EV, PE, PB, PS, EV/EBITDA, and Yields safely
"""
from pathlib import Path

import numpy as np
import pandas as pd

from fundamental.pit import safe_div

FINANCIAL_SECTORS = {"bank", "insurance"}


def load_unadjusted_prices(price_path: str | Path, tickers: list[str] | None = None) -> pd.DataFrame:
    """
    Load unadjusted daily prices and standardize to schema: (date, ticker, close_unadjusted).
    Ensures date is datetime64[ns], prices in VND > 0, and panel is sorted by (date, ticker).
    Supports single .parquet / .csv file or directory of per-ticker .parquet files.
    """
    p = Path(price_path)
    if not p.exists():
        raise FileNotFoundError(f"Price file not found: {price_path}")

    if p.is_dir():
        dfs = []
        for f in p.glob("*.parquet"):
            t_name = f.stem.upper().strip()
            if tickers and t_name not in set(tickers):
                continue
            df_t = pd.read_parquet(f)
            if "ticker" not in df_t.columns and "symbol" not in df_t.columns:
                df_t["ticker"] = t_name
            dfs.append(df_t)
        if not dfs:
            raise ValueError(f"No matching parquet files found in directory: {p}")
        df = pd.concat(dfs, ignore_index=True)
    elif p.suffix == ".parquet":
        df = pd.read_parquet(p)
    elif p.suffix in (".csv", ".txt"):
        df = pd.read_csv(p)
    else:
        raise ValueError(f"Unsupported file format: {p.suffix}")

    # Standardize column names
    col_map = {}
    for c in df.columns:
        clow = c.lower().strip()
        if clow in ("date", "tradingdate", "time", "datetime"):
            col_map[c] = "date"
        elif clow in ("ticker", "symbol", "code"):
            col_map[c] = "ticker"
        elif (
            clow in ("close_unadjusted", "close", "price", "closingprice")
            and "close_unadjusted" not in col_map.values()
        ):
            col_map[c] = "close_unadjusted"

    df = df.rename(columns=col_map)
    required = ["date", "ticker", "close_unadjusted"]
    for req in required:
        if req not in df.columns:
            raise KeyError(f"Missing required price column: {req} in {p}")

    df["date"] = pd.to_datetime(df["date"])
    df["ticker"] = df["ticker"].astype(str).str.upper().str.strip()
    df["close_unadjusted"] = pd.to_numeric(df["close_unadjusted"], errors="coerce")

    # If prices are quoted in 1,000 VND (e.g. typical VN market boards with median < 1,000 like 10.5 to 150.0),
    # scale to VND (đồng) so that market_cap = shares * price is in VND, matching financial statement items.
    valid_close = df["close_unadjusted"].dropna()
    if not valid_close.empty and valid_close.median() < 1000:
        df["close_unadjusted"] = df["close_unadjusted"] * 1000.0

    if tickers:
        valid_set = set(tickers)
        df = df[df["ticker"].isin(valid_set)]

    df = df[df["close_unadjusted"] > 0].dropna(subset=["date", "ticker"])
    return df[["date", "ticker", "close_unadjusted"]].sort_values(["date", "ticker"]).reset_index(drop=True)


def asof_join_daily(daily_prices: pd.DataFrame, fpit: pd.DataFrame) -> pd.DataFrame:
    """
    Join quarterly fundamental PIT table onto daily price grid using backward merge_asof.
    Rules:
        - Sorted strictly by date before merging.
        - Backward direction: at trading date t, only fundamental rows with available_date <= t are visible.
        - No forward fill across tickers.
        - If t < first available_date for a ticker, fundamental fields remain NaN.
        - Tracks staleness: stale_fundamental = True when date - available_date > 365 days.
    """
    prices = daily_prices.copy()
    funds = fpit.copy()

    prices["date"] = pd.to_datetime(prices["date"]).astype("datetime64[ns]")
    funds["available_date"] = pd.to_datetime(funds["available_date"]).astype("datetime64[ns]")

    prices = prices.sort_values("date").reset_index(drop=True)
    funds = funds.sort_values("available_date").reset_index(drop=True)

    # Perform PIT merge_asof
    merged = pd.merge_asof(
        prices,
        funds,
        left_on="date",
        right_on="available_date",
        by="ticker",
        direction="backward",
    )

    # Staleness flag (BCTC older than 365 days)
    has_date = merged["available_date"].notna()
    days_old = (merged["date"] - merged["available_date"]).dt.days
    merged["stale_fundamental"] = has_date & (days_old > 365)

    return merged.sort_values(["ticker", "date"]).reset_index(drop=True)


def compute_daily_valuation(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute daily valuation multiples and yields:
        - market_cap = shares_outstanding * close_unadjusted
        - log_market_cap = log(market_cap)
        - enterprise_value = market_cap + total_debt - cash_and_equivalents (corporate only;
          falls back to total_liabilities only when total_debt column is absent)
        - PE = market_cap / net_income_ttm (NaN if net_income_ttm <= 0)
        - PB = market_cap / total_equity (NaN if total_equity <= 0)
        - PS = market_cap / net_revenue_ttm (corporate & securities; Bank/Insurance = NaN)
        - EV_EBITDA = enterprise_value / ebitda_ttm (corporate only; falls back to operating_profit_ttm)
        - earnings_yield = net_income_ttm / market_cap
        - book_to_market = total_equity / market_cap
        - sales_to_price = net_revenue_ttm / market_cap (corporate & securities; Bank/Insurance = NaN)
        - FCF_yield = free_cash_flow_ttm / market_cap (corporate only)
        - dividend_yield = |dividends_paid_ttm| / market_cap (corporate only)
    """
    out = df.copy()

    # Market capitalization
    if "shares_outstanding" in out.columns and "close_unadjusted" in out.columns:
        out["market_cap"] = out["shares_outstanding"] * out["close_unadjusted"]
        out["log_market_cap"] = np.log(out["market_cap"].where(out["market_cap"] > 0))
    else:
        out["market_cap"] = np.nan
        out["log_market_cap"] = np.nan

    # Enterprise Value (corporate only) - prefer financial debt (`total_debt`) over `total_liabilities`
    cash_col = None
    for cand in ("cash_and_equivalents", "cash"):
        if cand in out.columns:
            cash_col = cand
            break

    cash_val = out[cash_col].fillna(0.0) if cash_col else 0.0
    if "total_debt" in out.columns:
        debt_val = out["total_debt"]
    elif "total_liabilities" in out.columns:
        debt_val = out["total_liabilities"].fillna(0.0)
    else:
        debt_val = 0.0

    ev = out["market_cap"] + debt_val - cash_val
    if "statement_type" in out.columns:
        ev = ev.where(out["statement_type"] == "corporate", np.nan)
    out["enterprise_value"] = ev

    # Valuation Multiples via safe_div
    if "net_income_ttm" in out.columns:
        out["PE"] = safe_div(out["market_cap"], out["net_income_ttm"])
        out["earnings_yield"] = safe_div(out["net_income_ttm"], out["market_cap"])

    if "total_equity" in out.columns:
        out["PB"] = safe_div(out["market_cap"], out["total_equity"])
        out["book_to_market"] = safe_div(out["total_equity"], out["market_cap"])

    if "net_revenue_ttm" in out.columns:
        out["PS"] = safe_div(out["market_cap"], out["net_revenue_ttm"])
        out["sales_to_price"] = safe_div(out["net_revenue_ttm"], out["market_cap"])

    # Prefer true EBITDA (operating_profit_ttm + |depreciation_ttm|) when available
    if "ebitda_ttm" in out.columns:
        out["EV_EBITDA"] = safe_div(out["enterprise_value"], out["ebitda_ttm"])
    elif "operating_profit_ttm" in out.columns:
        out["EV_EBITDA"] = safe_div(out["enterprise_value"], out["operating_profit_ttm"])

    if "free_cash_flow_ttm" in out.columns:
        out["FCF_yield"] = safe_div(out["free_cash_flow_ttm"], out["market_cap"])

    if "dividends_paid_ttm" in out.columns:
        out["dividend_yield"] = safe_div(out["dividends_paid_ttm"].abs(), out["market_cap"])

    # Enforce sector limitations:
    # - Bank & insurance have no meaningful PS, sales_to_price
    # - Non-corporate (bank, insurance, securities) have no meaningful EV_EBITDA, FCF_yield, dividend_yield
    if "statement_type" in out.columns:
        fin_no_rev = out["statement_type"].isin(FINANCIAL_SECTORS)
        rev_cols = [c for c in ["PS", "sales_to_price"] if c in out.columns]
        out.loc[fin_no_rev, rev_cols] = np.nan

        non_corp = out["statement_type"] != "corporate"
        corp_only_cols = [c for c in ["EV_EBITDA", "FCF_yield", "dividend_yield"] if c in out.columns]
        out.loc[non_corp, corp_only_cols] = np.nan

    return out
