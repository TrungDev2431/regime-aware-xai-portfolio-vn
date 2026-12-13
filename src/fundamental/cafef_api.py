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

DETAIL_URLS = {
    "IncomeStatement": "https://apiweb.cafef.vn/api/v1/BCTC/GetReportDetail",
    "BalanceSheet": "https://apiweb.cafef.vn/api/v2/BCTC/GetReportCDKT",
    "CashFlow": "https://apiweb.cafef.vn/api/v1/BCTC/GetReportLCTT",
}
DETAIL_SUBTYPES = {
    "IncomeStatement": ["KQKD"],
    "BalanceSheet": ["TN", "NV"],
    "CashFlow": ["HDKD", "HDDT", "HDTC"],
}


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10), reraise=True)
def _get_json(params: dict, url: str = API_URL) -> dict:
    r = requests.get(url, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.json()


def _extract_detail_section(
    url: str,
    ticker: str,
    report_sub_type: str,
    start_year: int,
    end_year: int,
) -> tuple[list[tuple[str, str]], dict[str, dict[str, float]]]:
    """
    Fetch one sub-section (e.g. KQKD, TN, NV, HDKD, HDDT, HDTC) from apiweb.cafef.vn.
    Returns:
        template_items: ordered list of (code, stripped_name)
        period_values: mapping period_label ("Quý {q}- {y}") -> {code: float_vnd}
    """
    template_items: list[tuple[str, str]] = []
    seen_codes: set[str] = set()
    period_values: dict[str, dict[str, float]] = {}

    for page_idx in (1, 2):
        params = {
            "symbol": ticker,
            "pageIndex": page_idx,
            "pageSize": 40,
            "reportType": report_sub_type,
            "TypeTime": "QUY",
        }
        payload = _get_json(params, url=url)
        val = payload.get("value") or {}
        tmpl = val.get("templace") or []
        data = val.get("data") or []
        if not data:
            break

        # Flat format (IncomeStatement KQKD) vs nested format (BalanceSheet TN/NV, CashFlow HDKD/HDDT/HDTC)
        if tmpl and "data" in tmpl[0]:
            flat_tmpl = tmpl[0].get("data") or []
        else:
            flat_tmpl = tmpl

        if data and "data" in data[0] and isinstance(data[0].get("data"), list) and data[0]["data"] and "symbol" in data[0]["data"][0]:
            periods = data[0]["data"]
        else:
            periods = data

        for item in flat_tmpl:
            code = str(item.get("code") or "").strip()
            name = str(item.get("name") or "").strip()
            if code and name and code not in seen_codes:
                seen_codes.add(code)
                template_items.append((code, name))

        min_year_seen = None
        for p in periods:
            yr = p.get("year")
            qt = p.get("quater")
            if yr is None or qt is None:
                continue
            yr_int = int(yr)
            qt_int = int(qt)
            min_year_seen = yr_int if min_year_seen is None else min(min_year_seen, yr_int)
            if not (start_year <= yr_int <= end_year):
                continue

            col_label = f"Quý {qt_int}- {yr_int}"
            items_list = p.get("data") or []
            vals: dict[str, float] = {}
            all_zero = True
            for it in items_list:
                c = str(it.get("code") or "").strip()
                raw_v = it.get("value")
                if not c or raw_v is None:
                    continue
                v_num = float(raw_v)
                if v_num != 0.0:
                    all_zero = False
                vals[c] = v_num
            # If every item in a period is 0, CafeF returns an empty placeholder quarter -> treat as NaN
            if all_zero and vals:
                vals = {c: float("nan") for c in vals}
            if vals:
                period_values.setdefault(col_label, {}).update(vals)

        if min_year_seen is None or min_year_seen <= start_year:
            break

    return template_items, period_values


def fetch_detailed_report_api(
    ticker: str,
    report_type: str,
    start_year: int = 2016,
    end_year: int = 2024,
    sleep_sec: float = 0.2,
) -> pd.DataFrame:
    """
    Fetch detailed quarterly statement (IncomeStatement, BalanceSheet, CashFlow)
    from CafeF's new JSON API (apiweb.cafef.vn) in wide format compatible with
    standardize_dataframe(): first column 'Chi_tieu', period columns 'Quý {q}- {year}'.
    Values returned by apiweb.cafef.vn are already in VND.
    """
    ticker = ticker.upper().strip()
    if report_type not in DETAIL_URLS:
        raise ValueError(f"Unsupported report_type: {report_type}")

    url = DETAIL_URLS[report_type]
    subtypes = DETAIL_SUBTYPES[report_type]

    all_rows: list[dict] = []
    all_periods: set[str] = set()
    section_data: list[tuple[list[tuple[str, str]], dict[str, dict[str, float]]]] = []

    for sub in subtypes:
        tmpl_items, p_vals = _extract_detail_section(url, ticker, sub, start_year, end_year)
        section_data.append((tmpl_items, p_vals))
        all_periods.update(p_vals.keys())
        if sleep_sec > 0:
            time.sleep(sleep_sec)

    if not all_periods:
        return pd.DataFrame()

    def _period_sort_key(lbl: str) -> tuple[int, int]:
        # 'Quý 1- 2024' -> (-2024, -1) descending like Playwright HTML
        parts = lbl.replace("-", " ").split()
        try:
            return (-int(parts[-1]), -int(parts[1]))
        except (ValueError, IndexError):
            return (0, 0)

    sorted_periods = sorted(all_periods, key=_period_sort_key)

    for tmpl_items, p_vals in section_data:
        for code, name in tmpl_items:
            row: dict = {"Chi_tieu": name}
            for col in sorted_periods:
                row[col] = p_vals.get(col, {}).get(code, float("nan"))
            all_rows.append(row)

    if not all_rows:
        return pd.DataFrame()

    df = pd.DataFrame(all_rows)
    return df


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
