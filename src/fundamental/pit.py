"""
Build the quarterly Point-in-Time fundamental table.

Pipeline (pure functions, unit-tested in tests/fundamental/test_pit.py):
    merge_statements      -> one row per (ticker, period_end) from the 3 detailed CafeF tables
    load_summary_wide     -> CafeF JSON summary pivoted to (ticker, period_end) x code (VND)
    apply_statement_type  -> bank/insurance: replace unreliable detailed rows by summary items
    fill_from_summary     -> corporate/securities: fill missing core items from summary (flagged)
    assign_available_date -> available_date = period_end + regulatory lag (recomputed, never ffill)
"""
import calendar
import glob
import os

import numpy as np
import pandas as pd

from fundamental.cafef_api import UNIT_MULTIPLIER
from fundamental.universe import detect_statement_type

ID_COLS = ["ticker", "period_end", "fiscal_period"]
DROP_COLS = ["available_date", "statement", "raw_period"]

# Detailed-template columns we keep for financial institutions (validated against summary)
FIN_KEEP_DETAILED = {"share_capital"}
# CafeF's detailed HTML page renders these in the corporate template with misaligned values
FIN_TYPES = ["bank", "insurance", "securities"]

# Core items that the summary API can provide, per statement_type: target -> expression
SUMMARY_MAP = {
    "corporate": {
        "net_revenue": "DTTBHCCDV",
        "total_assets": "TotalAsset",
        "total_liabilities": "TotalDebt",
        "total_equity": "TotalOwnerCapital",
        "current_assets": "ShortTermFloatingCapital",
        "current_liabilities": "TotalShortTermDebt",
        "profit_before_tax": "TotalProfit",
        "net_income": "LNSTTNDN",
        "net_income_parent": "NetIncome",
    },
    "bank": {
        "total_assets": "TotalAsset",
        "total_equity": "VonQui",
        "customer_loans": "TienChoVay",
        "customer_deposits": "TienGui",
        "investment_securities": "DauTuCK",
        "bank_total_income": "TotalIncome",
        "bank_total_expenses": "TongChiPhi",
        "profit_before_tax": "TotalProfit",
        "net_income": "NetIncome",
    },
    "insurance": {
        "total_assets": "TotalAsset",
        "total_liabilities": "TotalDebt",
        "total_equity": "TotalOwnerCapital",
        "current_assets": "ShortTermFloatingCapital",
        "current_liabilities": "TotalShortTermDebt",
        "insurance_premium": "ThuPhiBaoHiem",
        "insurance_profit": "LoiNhuanBaoHiem",
        "profit_before_tax": "TotalProfit",
        "net_income": "NetIncome",
    },
}
SUMMARY_MAP["securities"] = SUMMARY_MAP["corporate"]


def quarter_end(year: int, quarter: int) -> pd.Timestamp:
    month = int(quarter) * 3
    return pd.Timestamp(year=int(year), month=month, day=calendar.monthrange(int(year), month)[1])


def safe_div(a, b):
    """a / b, NaN when b <= 0 or NaN (never inf)."""
    a = pd.Series(a, dtype="float64") if not isinstance(a, pd.Series) else a.astype("float64")
    b = pd.Series(b, dtype="float64") if not isinstance(b, pd.Series) else b.astype("float64")
    out = a / b.where(b > 0)
    return out.replace([np.inf, -np.inf], np.nan)


def merge_statements(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Outer-merge detailed statements on (ticker, period_end, fiscal_period); keeps tickers
    that miss one statement (e.g. BVH without CashFlow). available_date is dropped here and
    recomputed later, so no value can leak between periods or tickers."""
    merged = None
    for f in frames:
        if f is None or f.empty:
            continue
        f = f.drop(columns=[c for c in DROP_COLS if c in f.columns])
        merged = f if merged is None else merged.merge(f, on=ID_COLS, how="outer")
    if merged is None:
        return pd.DataFrame(columns=ID_COLS)
    return merged.sort_values(["ticker", "period_end"]).reset_index(drop=True)


def load_summary_wide(api_dir: str) -> pd.DataFrame:
    """Pivot all data/raw/cafef_api/*.parquet to (ticker, period_end) x code, in VND."""
    files = glob.glob(os.path.join(api_dir, "*_*Summary.parquet"))
    if not files:
        return pd.DataFrame(columns=["ticker", "period_end"])
    long = pd.concat([pd.read_parquet(p) for p in files], ignore_index=True)
    long = long.dropna(subset=["year", "quarter", "code"])
    long["period_end"] = [quarter_end(y, q) for y, q in zip(long["year"], long["quarter"])]
    long["value"] = pd.to_numeric(long["value_raw"], errors="coerce") * UNIT_MULTIPLIER
    wide = long.pivot_table(index=["ticker", "period_end"], columns="code", values="value", aggfunc="first")
    wide.columns = [f"sum_{c}" for c in wide.columns]
    wide = wide.reset_index()

    # Core balance-sheet summary items returned as exact 0.0 when TotalAsset > 0 are API blanks (e.g. GAS 2024Q1)
    if "sum_TotalAsset" in wide.columns:
        has_assets = wide["sum_TotalAsset"].fillna(0) > 0
        for bs_col in ("sum_TotalDebt", "sum_TotalOwnerCapital", "sum_VonQui", "sum_TotalShortTermDebt"):
            if bs_col in wide.columns:
                mask_zero = has_assets & (wide[bs_col] == 0.0)
                wide.loc[mask_zero, bs_col] = np.nan

    return wide


def statement_types(summary_wide: pd.DataFrame, tickers) -> dict[str, str]:
    out = {}
    for t in tickers:
        sub = summary_wide[summary_wide["ticker"] == t]
        codes = {c[4:] for c in sub.columns if c.startswith("sum_") and sub[c].notna().any()}
        out[t] = detect_statement_type(t, codes)
    return out


def apply_statement_type(df: pd.DataFrame, summary_wide: pd.DataFrame, types: dict[str, str]) -> pd.DataFrame:
    """
    Attach summary items and statement_type.
    - bank / insurance / securities: CafeF's detailed HTML page renders them in the corporate
      template with misaligned values, so every detailed column except FIN_KEEP_DETAILED is set
      to NaN and the core items come from the sector-specific summary (for securities like SSI,
      DTTBHCCDV restores net_revenue cleanly).
    - corporate: detailed values are kept; missing core items are filled from the summary and
      counted in `n_filled_from_summary`.
    """
    df = df.merge(summary_wide, on=["ticker", "period_end"], how="outer")
    df["statement_type"] = df["ticker"].map(types)
    # rows only present in summary need a fiscal_period
    miss = df["fiscal_period"].isna()
    df.loc[miss, "fiscal_period"] = [
        f"{d.year}Q{(d.month - 1) // 3 + 1}" for d in df.loc[miss, "period_end"]
    ]

    detailed_cols = [c for c in df.columns
                     if c not in ID_COLS + ["statement_type"] and not c.startswith("sum_")]
    fin = df["statement_type"].isin(FIN_TYPES)
    blank = [c for c in detailed_cols if c not in FIN_KEEP_DETAILED]
    df.loc[fin, blank] = np.nan

    df["n_filled_from_summary"] = 0
    for stype, mapping in SUMMARY_MAP.items():
        rows = df["statement_type"] == stype
        for target, code in mapping.items():
            src = f"sum_{code}"
            if src not in df.columns:
                continue
            if target not in df.columns:
                df[target] = np.nan
            need = rows & df[target].isna() & df[src].notna()
            df.loc[need, target] = df.loc[need, src]
            if stype == "corporate":
                df.loc[need, "n_filled_from_summary"] += 1

    # bank liabilities = assets - equity (summary has no explicit total debt)
    bank = df["statement_type"] == "bank"
    df.loc[bank, "total_liabilities"] = df.loc[bank, "total_assets"] - df.loc[bank, "total_equity"]
    return df.sort_values(["ticker", "period_end"]).reset_index(drop=True)


def clean_share_capital(df: pd.DataFrame, ffill_limit: int = 4) -> pd.DataFrame:
    """
    Validate and forward-fill share_capital (charter capital) from past quarters only:
    Invalid rows (set to NaN before PIT-safe ffill):
      1. share_capital <= 0
      2. Source row copied total_equity into share_capital: abs(sc - eq) / eq < 0.001 (e.g. BVH 2024Q1)
      3. Implausibly high share_capital > 3.0 * total_equity WITHOUT evidence of accumulated losses
         (retained_earnings < 0 when present and non-null), catching misaligned source values while
         preserving legitimate loss-making firms (e.g. HAG, HNG).
    """
    df = df.sort_values(["ticker", "period_end"]).copy()
    sc = df["share_capital"]
    eq = df["total_equity"] if "total_equity" in df.columns else pd.Series(np.nan, index=df.index)
    pos_eq = sc.notna() & eq.notna() & (eq > 0)

    is_equity_copy = pos_eq & ((sc - eq).abs() / eq < 0.001)
    if "retained_earnings" in df.columns:
        has_acc_loss = df["retained_earnings"].notna() & (df["retained_earnings"] < 0)
    else:
        has_acc_loss = pd.Series(False, index=df.index)
    is_implausible_spike = pos_eq & (sc > 3.0 * eq) & (~has_acc_loss)

    bad = is_equity_copy | is_implausible_spike
    df["share_capital_invalid"] = bad
    df.loc[bad | (sc <= 0), "share_capital"] = np.nan
    df["share_capital_source"] = np.where(df["share_capital"].notna(), "reported", None)
    filled = df.groupby("ticker")["share_capital"].ffill(limit=ffill_limit)
    newly = df["share_capital"].isna() & filled.notna()
    df.loc[newly, "share_capital_source"] = "ffill"
    df["share_capital"] = filled
    return df


def mask_source_spikes(df: pd.DataFrame, cols: list[str], types: list[str],
                       low: float = 0.2, high: float = 5.0) -> pd.DataFrame:
    """
    For stock items of financial institutions (from the summary API) a quarter-on-quarter ratio
    outside [low, high] versus the PREVIOUS quarter is a source error (e.g. VPB 2017Q2 deposits
    6.8 trn vs ~150 trn). Such values are set to NaN; count stored in `n_masked_spikes`.
    Only past data is used for the check.
    """
    df = df.sort_values(["ticker", "period_end"]).copy()
    if "n_masked_spikes" not in df.columns:
        df["n_masked_spikes"] = 0
    rows = df["statement_type"].isin(types)
    for c in cols:
        if c not in df.columns:
            continue
        for idx in df[rows].groupby("ticker").groups.values():
            last_ok = np.nan
            for i in idx:
                v = df.at[i, c]
                if pd.isna(v):
                    continue
                if last_ok > 0 and not (low <= v / last_ok <= high):
                    df.at[i, c] = np.nan
                    df.at[i, "n_masked_spikes"] += 1
                    continue
                last_ok = v
    return df


def next_business_day(dates: pd.Series) -> pd.Series:
    """Push Saturday (+2d) and Sunday (+1d) to Monday."""
    dates = pd.to_datetime(dates).astype("datetime64[ns]")
    dow = dates.dt.dayofweek
    shift = pd.Series(0, index=dates.index, dtype="int64")
    shift = shift.mask(dow == 5, 2).mask(dow == 6, 1)
    return dates + pd.to_timedelta(shift, unit="D")


def next_trading_day(dates: pd.Series, calendar: pd.DatetimeIndex | None = None) -> pd.Series:
    """
    Push dates to next valid trading day (if calendar covers the date) or next business day
    (Saturday -> Monday +2d, Sunday -> Monday +1d).
    Ensures Point-in-Time available_date is strictly >= original date and never on a weekend.
    """
    dates = pd.to_datetime(dates).astype("datetime64[ns]")
    bday = next_business_day(dates)

    if calendar is None or len(calendar) == 0:
        return bday.astype("datetime64[ns]")

    cal = pd.Series(pd.to_datetime(calendar).astype("datetime64[ns]")).sort_values().drop_duplicates().reset_index(drop=True)
    cal_max = cal.iloc[-1]
    cal_min = cal.iloc[0]

    in_range = (dates >= cal_min) & (dates <= cal_max)
    out = bday.copy()

    if in_range.any():
        sub_dates = dates[in_range]
        idx = np.searchsorted(cal.values, sub_dates.values, side="left")
        valid_idx = idx < len(cal)
        snapped = pd.Series(cal.values[idx[valid_idx]], index=sub_dates.index[valid_idx])
        out.loc[snapped.index] = snapped

    return out.astype("datetime64[ns]")


def assign_available_date(df: pd.DataFrame, quarterly_lag_days: int = 45,
                          calendar: pd.DatetimeIndex | None = None,
                          q4_lag_days: int | None = None) -> pd.DataFrame:
    """
    available_date = period_end + regulatory lag, aligned to next business/trading day.
    When `q4_lag_days` is provided, Q4 rows (month == 12) use `q4_lag_days` (e.g. 90 days
    per Circular 96/2020/TT-BTC for annual audited statements), while Q1-Q3 use `quarterly_lag_days`.
    Recomputed per row (no forward fill across rows to prevent look-ahead bias).
    """
    df = df.copy()
    p_end = pd.to_datetime(df["period_end"])
    if q4_lag_days is not None:
        is_q4 = p_end.dt.month == 12
        lag_series = pd.Series(quarterly_lag_days, index=df.index, dtype="int64").mask(is_q4, int(q4_lag_days))
        base = p_end + pd.to_timedelta(lag_series, unit="D")
    else:
        base = p_end + pd.Timedelta(days=quarterly_lag_days)
    df["available_date"] = next_trading_day(base, calendar=calendar)
    df["date_source"] = "regulatory_lag"
    return df


def filter_window(df: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    return df[(df["period_end"] >= pd.Timestamp(start)) & (df["period_end"] <= pd.Timestamp(end))].copy()
