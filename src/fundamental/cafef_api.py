"""
Client for CafeF's FinanceReport JSON endpoint (summary financial statements).

Verified manually on 2026-10-14:
    https://cafef.vn/du-lieu/Ajax/PageNew/FinanceReport.ashx
        ?Type={1|2}&Symbol={TICKER}&TotalRow={N}&EndDate={Q}-{YYYY}&ReportType=Q&Sort=DESC
    Type=1 -> income summary, Type=2 -> balance-sheet summary (Type 3-5 return no data).
    Values are in THOUSAND VND (FPT 2024Q4 TotalAsset = 72,013,238,236 -> 72,013 bn VND).

The endpoint uses a sector-specific template, so banks (TienChoVay, TienGui, VonQui...)
and insurers (ThuPhiBaoHiem...) come back with the correct items, unlike the HTML page.
"""
import time

import pandas as pd
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

API_URL = "https://cafef.vn/du-lieu/Ajax/PageNew/FinanceReport.ashx"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Referer": "https://cafef.vn/",
}
SUMMARY_TYPES = {1: "IncomeSummary", 2: "BalanceSummary"}
UNIT_MULTIPLIER = 1_000  # thousand VND -> VND


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10), reraise=True)
def _get_json(params: dict) -> dict:
    r = requests.get(API_URL, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.json()


def fetch_summary(ticker: str, type_id: int, end_quarter: int = 4, end_year: int = 2024,
                  total_rows: int = 40) -> pd.DataFrame:
    """
    Fetch summary statement as a LONG dataframe:
    ticker, time, year, quarter, code, name, value_raw (thousand VND as returned).
    Returns empty dataframe if the endpoint has no data.
    """
    params = {
        "Type": type_id, "Symbol": ticker, "TotalRow": total_rows,
        "EndDate": f"{end_quarter}-{end_year}", "ReportType": "Q", "Sort": "DESC",
    }
    payload = _get_json(params)
    data = payload.get("Data") or {}
    periods = data.get("Value") or []
    rows = []
    for p in periods:
        for item in p.get("Value") or []:
            rows.append({
                "ticker": ticker,
                "time": p.get("Time"),
                "year": p.get("Year"),
                "quarter": p.get("Quater"),
                "code": item.get("Code"),
                "name": item.get("Name"),
                "value_raw": item.get("Value"),
            })
    return pd.DataFrame(rows)


def fetch_all_summaries(ticker: str, sleep_sec: float = 0.5, **kwargs) -> dict[str, pd.DataFrame]:
    out = {}
    for type_id, name in SUMMARY_TYPES.items():
        out[name] = fetch_summary(ticker, type_id, **kwargs)
        time.sleep(sleep_sec)
    return out
