"""
s04: Quality-control report for the fundamental PIT table.
Outputs: qc/fundamental_qc.csv (per ticker) + qc/fundamental_qc_summary.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
from fundamental.pit import load_summary_wide
from fundamental.universe import UNIVERSE

PIT = os.path.join("data", "processed", "fundamental_pit.parquet")
QC_DIR = "qc"
WINDOW_START = "2017-01-01"
N_QUARTERS = 32  # 2017Q1..2024Q4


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

    # Verify valuation table if generated
    val_path = os.path.join("data", "processed", "valuation_pit.parquet")
    if os.path.exists(val_path):
        v = pd.read_parquet(val_path)
        summary["valuation_table"] = {
            "path": val_path,
            "rows": len(v),
            "tickers": int(v["ticker"].nunique()),
            "inf_values": int(np.isinf(v.select_dtypes("number")).sum().sum()),
            "market_cap_non_null_pct": round(float(v["market_cap"].notna().mean() * 100), 1),
            "PE_non_null_pct": round(float(v["PE"].notna().mean() * 100), 1),
            "PB_non_null_pct": round(float(v["PB"].notna().mean() * 100), 1),
            "EV_EBITDA_non_null_pct": round(float(v["EV_EBITDA"].notna().mean() * 100), 1),
        }

    with open(os.path.join(QC_DIR, "fundamental_qc_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
