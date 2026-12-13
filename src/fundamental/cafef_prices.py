"""
Client for CafeF's PriceHistory JSON endpoint (true unadjusted & adjusted daily close prices).

Verified on 2026-12-14:
    https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx
        ?Symbol={TICKER}&StartDate={MM/DD/YYYY}&EndDate={MM/DD/YYYY}&PageIndex={N}&PageSize=30
    Note:
        - StartDate / EndDate query params MUST be MM/dd/yyyy.
        - Response field `Ngay` is dd/MM/yyyy.
        - Server enforces PageSize <= 30, so we query year-by-year and paginate through TotalCount.
        - `GiaDongCua` is the TRUE unadjusted closing price in thousand VND -> multiply by 1000 for VND.
        - `GiaDieuChinh` is the adjusted closing price in thousand VND -> multiply by 1000 for VND.
"""
import math
import time

import pandas as pd
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

PRICE_API_URL = "https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Referer": "https://cafef.vn/",
}
UNIT_MULTIPLIER = 1_000.0
PAGE_SIZE = 30


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8), reraise=True)
def _fetch_page(
    session: requests.Session,
    ticker: str,
    start_date_mmddyyyy: str,
    end_date_mmddyyyy: str,
    page_index: int,
) -> dict:
    params = {
        "Symbol": ticker,
        "StartDate": start_date_mmddyyyy,
        "EndDate": end_date_mmddyyyy,
        "PageIndex": page_index,
        "PageSize": PAGE_SIZE,
    }
    resp = session.get(PRICE_API_URL, params=params, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    return resp.json()


def _parse_rows(ticker: str, items: list[dict]) -> list[dict]:
    records = []
    for item in items:
        ngay = item.get("Ngay")
        if not ngay:
            continue
        close_raw = item.get("GiaDongCua")
        adj_raw = item.get("GiaDieuChinh")
        open_raw = item.get("GiaMoCua")
        high_raw = item.get("GiaCaoNhat")
        low_raw = item.get("GiaThapNhat")
        vol = item.get("KhoiLuongKhopLenh")
        val = item.get("GiaTriKhopLenh")

        records.append({
            "date": ngay,
            "ticker": ticker,
            "close_unadjusted": float(close_raw) * UNIT_MULTIPLIER if close_raw is not None else float("nan"),
            "close_adjusted": float(adj_raw) * UNIT_MULTIPLIER if adj_raw is not None else float("nan"),
            "open_unadjusted": float(open_raw) * UNIT_MULTIPLIER if open_raw is not None else float("nan"),
            "high_unadjusted": float(high_raw) * UNIT_MULTIPLIER if high_raw is not None else float("nan"),
            "low_unadjusted": float(low_raw) * UNIT_MULTIPLIER if low_raw is not None else float("nan"),
            "volume": float(vol) if vol is not None else float("nan"),
            "value": float(val) if val is not None else float("nan"),
        })
    return records


def fetch_unadjusted_history(
    ticker: str,
    start_year: int = 2018,
    end_year: int = 2024,
    sleep_sec: float = 0.05,
) -> pd.DataFrame:
    """
    Fetch daily historical unadjusted & adjusted prices from CafeF for `ticker`
    from `start_year` through `end_year`.
    """
    ticker = ticker.upper().strip()
    session = requests.Session()
    all_rows: list[dict] = []

    for yr in range(start_year, end_year + 1):
        sd = f"01/01/{yr}"
        ed = f"12/31/{yr}"
        first_payload = _fetch_page(session, ticker, sd, ed, 1)
        data = first_payload.get("Data") or {}
        total_count = int(data.get("TotalCount") or 0)
        items = data.get("Data") or []
        if not items or total_count <= 0:
            continue

        all_rows.extend(_parse_rows(ticker, items))
        total_pages = math.ceil(total_count / PAGE_SIZE)
        for page_idx in range(2, total_pages + 1):
            if sleep_sec > 0:
                time.sleep(sleep_sec)
            payload = _fetch_page(session, ticker, sd, ed, page_idx)
            page_items = (payload.get("Data") or {}).get("Data") or []
            if not page_items:
                break
            all_rows.extend(_parse_rows(ticker, page_items))

    if not all_rows:
        return pd.DataFrame(
            columns=[
                "date", "ticker", "close_unadjusted", "close_adjusted",
                "open_unadjusted", "high_unadjusted", "low_unadjusted", "volume", "value",
            ]
        )

    df = pd.DataFrame(all_rows)
    df["date"] = pd.to_datetime(df["date"], format="%d/%m/%Y", errors="coerce")
    df = df.dropna(subset=["date", "close_unadjusted"])
    df = df[df["close_unadjusted"] > 0]
    df = df.drop_duplicates(subset=["date", "ticker"]).sort_values("date").reset_index(drop=True)
    return df
