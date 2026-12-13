"""
s04: Quality-control report for the fundamental PIT table.
Outputs: qc/fundamental_qc.csv (per ticker) + qc/fundamental_qc_summary.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
from fundamental.pit import load_summary_wide
from fundamental.universe import UNIVERSE

PIT = os.path.join("data", "processed", "fundamental_pit.parquet")
QC_DIR = "qc"
WINDOW_START = "2017-01-01"
N_QUARTERS = 32  # 2017Q1..2024Q4


def _read_custom_meta(path: str) -> dict[str, str]:
    if not os.path.exists(path):
        return {}
    meta = pq.read_schema(path).metadata or {}
    return {
        k.decode("utf-8", errors="ignore"): v.decode("utf-8", errors="ignore")
        for k, v in meta.items()
        if k != b"pandas"
    }


def balance_err(d: pd.DataFrame) -> pd.Series:
    ok = d["total_assets"] > 0
    return ((d["total_assets"] - (d["total_liabilities"] + d["total_equity"])).abs()
            / d["total_assets"]).where(ok)


def main():
    os.makedirs(QC_DIR, exist_ok=True)
    df = pd.read_parquet(PIT)
    w = df[df["period_end"] >= WINDOW_START].copy()
    w["bal_err"] = balance_err(w)
    w["qoq_ni"] = w.groupby("ticker")["net_income"].pct_change(fill_method=None)

    rows = []
    for t, g in w.groupby("ticker"):
        rows.append({
            "ticker": t,
            "statement_type": g["statement_type"].iloc[0],
            "n_quarters": len(g),
            "first_period": g["fiscal_period"].min(),
            "last_period": g["fiscal_period"].max(),
            "missing_quarters": N_QUARTERS - len(g),
            "pct_regulatory_lag": round((g["date_source"] == "regulatory_lag").mean() * 100, 1),
            "pit_violations": int((g["available_date"] <= g["period_end"]).sum()),
            "balance_check_fail": int((g["bal_err"] >= 0.01).sum()),
            "negative_equity_count": int((g["total_equity"] < 0).sum()),
            "extreme_ni_change_count": int((g["qoq_ni"].abs() > 3).sum()),
            "total_assets_missing_pct": round(g["total_assets"].isna().mean() * 100, 1),
            "net_income_missing_pct": round(g["net_income"].isna().mean() * 100, 1),
            "shares_missing_pct": round(g["shares_outstanding"].isna().mean() * 100, 1),
            "ROE_ttm_missing_pct": round(g["ROE_ttm"].isna().mean() * 100, 1),
            "cfo_missing_pct": round(g["cfo"].isna().mean() * 100, 1),
            "share_capital_ffill": int((g["share_capital_source"] == "ffill").sum()),
            "masked_spikes": int(g["n_masked_spikes"].sum()),
        })
    qc = pd.DataFrame(rows)
    qc.to_csv(os.path.join(QC_DIR, "fundamental_qc.csv"), index=False)

    # cross-source check (detailed HTML vs summary API) for corporate tickers
    s = load_summary_wide(os.path.join("data", "raw", "cafef_api"))
    bal = pd.read_parquet(os.path.join("data", "processed", "BalanceSheet_standardized.parquet"))
    inc = pd.read_parquet(os.path.join("data", "processed", "IncomeStatement_standardized.parquet"))
    x = bal[["ticker", "period_end", "total_assets", "total_equity"]].merge(
        inc[["ticker", "period_end", "net_income"]], on=["ticker", "period_end"], how="outer"
    ).merge(s, on=["ticker", "period_end"])
    corp = set(w.loc[w["statement_type"] == "corporate", "ticker"])
    x = x[x["ticker"].isin(corp) & (x["period_end"] >= WINDOW_START)]
    cross = {}
    for a, b in [("total_assets", "sum_TotalAsset"), ("total_equity", "sum_TotalOwnerCapital"),
                 ("net_income", "sum_LNSTTNDN")]:
        m = x.dropna(subset=[a, b])
        m = m[m[b].abs() > 0]
        rel = (m[a] - m[b]).abs() / m[b].abs()
        cross[a] = {"n_pairs": len(m), "pct_match_lt_0_5pct": round(float((rel < 0.005).mean() * 100), 2)}

    bal_rows = w["bal_err"].notna()
    summary = {
        "generated_from": PIT,
        "window": "2017Q1-2024Q4",
        "n_tickers": int(w["ticker"].nunique()),
        "universe_missing": sorted(set(UNIVERSE) - set(w["ticker"])),
        "statement_type_counts": w.drop_duplicates("ticker")["statement_type"].value_counts().to_dict(),
        "rows": len(w),
        "quarter_coverage_pct": round(len(w) / (len(UNIVERSE) * N_QUARTERS) * 100, 2),
        "pit_violations": int((w["available_date"] <= w["period_end"]).sum()),
        "weekend_available_dates": int((w["available_date"].dt.dayofweek >= 5).sum()),
        "pct_regulatory_lag": round(float((w["date_source"] == "regulatory_lag").mean() * 100), 1),
        "balance_check_rows": int(bal_rows.sum()),
        "balance_check_pass_pct": round(float((w.loc[bal_rows, "bal_err"] < 0.01).mean() * 100), 2),
        "inf_values": int(np.isinf(df.select_dtypes("number")).sum().sum()),
        "duplicate_keys": int(df.duplicated(["ticker", "period_end"]).sum()),
        "cross_source_check_corporate": cross,
        "core_non_null_pct": {
            c: round(float(w[c].notna().mean() * 100), 1)
            for c in [
                "total_assets", "total_equity", "net_income", "shares_outstanding",
                "net_income_ttm", "ROE_ttm", "operating_margin_ttm",
                "revenue_growth_yoy", "net_income_growth_yoy", "asset_growth_yoy",
                "debt_to_assets", "ocf_to_assets", "free_cash_flow_ttm",
            ]
            if c in w.columns
        },
        "tickers_to_watch": qc.loc[(qc["balance_check_fail"] > 0) | (qc["missing_quarters"] > 0)
                                   | (qc["shares_missing_pct"] > 25), "ticker"].tolist(),
    }

    # Verify Khoa VN30 coverage (49 tickers) & valuation table if generated
    khoa_dir = os.path.join("data", "quant_research_data", "01_stock_vn30_orig_unadjusted")
    khoa_tickers = sorted(
        os.path.splitext(fn)[0].upper()
        for fn in os.listdir(khoa_dir)
        if fn.endswith(".parquet")
    ) if os.path.exists(khoa_dir) else []

    if khoa_tickers:
        fpit_cov = sorted(set(khoa_tickers) & set(w["ticker"]))
        summary["khoa_vn30_coverage"] = {
            "khoa_total": len(khoa_tickers),
            "fundamental_pit_matched": len(fpit_cov),
            "fundamental_pit_missing": sorted(set(khoa_tickers) - set(w["ticker"])),
        }

    cal_path = os.path.join("data", "external_inputs", "trading_calendar.parquet")
    cal_dates = set(pd.to_datetime(pd.read_parquet(cal_path)["date"])) if os.path.exists(cal_path) else None

    val_path = os.path.join("data", "processed", "valuation_pit.parquet")
    feat_daily_path = os.path.join("data", "processed", "fundamental_features.parquet")
    if os.path.exists(val_path):
        v = pd.read_parquet(val_path)
        has_avail = v["available_date"].notna()
        val_pit_violations = int((v.loc[has_avail, "available_date"] > v.loc[has_avail, "date"]).sum())
        non_trading = int((~v["date"].isin(cal_dates)).sum()) if cal_dates is not None else 0

        if khoa_tickers and "khoa_vn30_coverage" in summary:
            val_cov = sorted(set(khoa_tickers) & set(v["ticker"]))
            summary["khoa_vn30_coverage"]["valuation_pit_matched"] = len(val_cov)
            summary["khoa_vn30_coverage"]["valuation_pit_missing"] = sorted(set(khoa_tickers) - set(v["ticker"]))

        summary["valuation_table"] = {
            "path": val_path,
            "rows": len(v),
            "tickers": int(v["ticker"].nunique()),
            "inf_values": int(np.isinf(v.select_dtypes("number")).sum().sum()),
            "pit_violations": val_pit_violations,
            "non_trading_dates": non_trading,
            "market_cap_non_null_pct": round(float(v["market_cap"].notna().mean() * 100), 1),
            "PE_non_null_pct": round(float(v["PE"].notna().mean() * 100), 1),
            "PB_non_null_pct": round(float(v["PB"].notna().mean() * 100), 1),
            "EV_EBITDA_non_null_pct": round(float(v["EV_EBITDA"].notna().mean() * 100), 1),
            "dividend_yield_non_null_pct": round(float(v["dividend_yield"].notna().mean() * 100), 1)
            if "dividend_yield" in v.columns else 0.0,
            "PE_median": round(float(v["PE"].median()), 2),
            "PB_median": round(float(v["PB"].median()), 2),
            "EV_EBITDA_median": round(float(v["EV_EBITDA"].median()), 2),
        }

        anchor = {}
        v_yr = v.assign(year=v["date"].dt.year)
        for tk in ("FPT", "HPG", "VCB", "VNM"):
            tk_info = {}
            for yr in (2018, 2024):
                sub = v_yr[(v_yr["ticker"] == tk) & (v_yr["year"] == yr)]
                if not sub.empty:
                    tk_info[str(yr)] = {
                        "close_unadjusted_med": round(float(sub["close_unadjusted"].median()), 0),
                        "PE_med": round(float(sub["PE"].median()), 2) if sub["PE"].notna().any() else None,
                        "PB_med": round(float(sub["PB"].median()), 2) if sub["PB"].notna().any() else None,
                    }
            anchor[tk] = tk_info
        summary["anchor_valuation_2018_vs_2024"] = anchor

    summary["parquet_metadata_present"] = {
        os.path.basename(p): bool(_read_custom_meta(p))
        for p in (PIT, val_path, feat_daily_path)
        if os.path.exists(p)
    }

    with open(os.path.join(QC_DIR, "fundamental_qc_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
