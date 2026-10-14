import numpy as np
import pandas as pd
import pytest

from fundamental.features import calculate_ratios, calculate_ttm
from fundamental.pit import (
    apply_statement_type,
    assign_available_date,
    clean_share_capital,
    mask_source_spikes,
    merge_statements,
    quarter_end,
    safe_div,
)
from fundamental.processing import (
    clean_numeric_value,
    parse_period_end,
    to_fiscal_period,
)
from fundamental.universe import detect_statement_type

QE = [quarter_end(2023, q) for q in (1, 2, 3, 4)] + [quarter_end(2024, 1)]


# ---------- processing ----------
def test_parse_period_end_quarter_and_year():
    assert parse_period_end("Quý 1- 2024") == (pd.Timestamp("2024-03-31"), True)
    assert parse_period_end("Quý 4 - 2023") == (pd.Timestamp("2023-12-31"), True)
    assert parse_period_end("Năm 2023") == (pd.Timestamp("2023-12-31"), False)
    assert pd.isna(parse_period_end("Tăng trưởng")[0])


def test_fiscal_period_contract():
    assert to_fiscal_period(pd.Timestamp("2024-06-30"), True) == "2024Q2"
    assert to_fiscal_period(pd.Timestamp("2023-12-31"), False) == "2023FY"


def test_clean_numeric_cafef_format():
    assert clean_numeric_value("14.093.297.397.476") == 14093297397476.0
    assert clean_numeric_value("-1.234,5") == -1234.5
    assert np.isnan(clean_numeric_value(""))
    assert np.isnan(clean_numeric_value(None))


# ---------- safe_div ----------
def test_safe_div_zero_negative_nan():
    out = safe_div(pd.Series([1.0, 1.0, 1.0, 4.0]), pd.Series([0.0, -2.0, np.nan, 2.0]))
    assert out.iloc[:3].isna().all()
    assert out.iloc[3] == 2.0
    assert not np.isinf(out).any()


# ---------- TTM ----------
def _q(vals, dates=QE, ticker="AAA"):
    return pd.DataFrame({"ticker": ticker, "period_end": dates[: len(vals)], "net_income": vals})


def test_ttm_basic():
    out = calculate_ttm(_q([1.0, 2.0, 3.0, 4.0, 5.0]), ["net_income"])
    assert out["net_income_ttm"].isna().sum() == 3
    assert out["net_income_ttm"].iloc[3] == 10
    assert out["net_income_ttm"].iloc[4] == 14


def test_ttm_gap_gives_nan():
    dates = [QE[0], QE[1], QE[3], QE[4], quarter_end(2024, 2)]  # 2023Q3 missing
    out = calculate_ttm(_q([1.0, 2.0, 3.0, 4.0, 5.0], dates), ["net_income"])
    assert out["net_income_ttm"].isna().all()


def test_ttm_does_not_mix_tickers():
    df = pd.concat([_q([1.0, 1.0]), _q([1.0, 1.0, 1.0, 1.0], ticker="BBB")])
    out = calculate_ttm(df, ["net_income"])
    assert out[out.ticker == "AAA"]["net_income_ttm"].isna().all()
    assert out[out.ticker == "BBB"]["net_income_ttm"].iloc[-1] == 4


# ---------- ratios ----------
def test_roe_uses_average_equity_and_nan_for_nonpositive():
    df = pd.DataFrame({
        "ticker": "AAA", "period_end": QE,
        "net_income_ttm": [np.nan] * 4 + [30.0],
        "total_equity": [100.0, 0, 0, 0, 200.0],
        "total_assets": [10.0, 0, 0, 0, -50.0],  # avg = -20 -> NaN
    })
    out = calculate_ratios(df)
    assert out["ROE_ttm"].iloc[4] == pytest.approx(30 / 150)
    assert np.isnan(out["ROA_ttm"].iloc[4])  # avg assets <= 0 -> NaN


# ---------- PIT ----------
def test_available_date_strictly_after_period_end():
    df = assign_available_date(pd.DataFrame({"period_end": QE}), 45)
    assert (df["available_date"] > df["period_end"]).all()
    assert df["available_date"].iloc[3] == pd.Timestamp("2024-02-14")
    assert (df["date_source"] == "regulatory_lag").all()


def test_merge_keeps_ticker_missing_one_statement():
    inc = pd.DataFrame({"ticker": ["AAA", "BVH"], "period_end": [QE[0]] * 2,
                        "fiscal_period": ["2023Q1"] * 2, "net_income": [1.0, 2.0],
                        "available_date": [QE[4]] * 2})
    bal = pd.DataFrame({"ticker": ["AAA", "BVH"], "period_end": [QE[0]] * 2,
                        "fiscal_period": ["2023Q1"] * 2, "total_assets": [10.0, 20.0]})
    cf = pd.DataFrame({"ticker": ["AAA"], "period_end": [QE[0]],
                       "fiscal_period": ["2023Q1"], "cfo": [5.0]})
    out = merge_statements([inc, bal, cf])
    assert set(out.ticker) == {"AAA", "BVH"}
    assert np.isnan(out.loc[out.ticker == "BVH", "cfo"].iloc[0])
    assert "available_date" not in out.columns  # recomputed later, never carried over


def test_bank_detailed_values_replaced_by_summary():
    det = pd.DataFrame({"ticker": ["VCB"], "period_end": [QE[3]], "fiscal_period": ["2023Q4"],
                        "net_revenue": [1.0], "total_equity": [999.0], "share_capital": [50.0]})
    summ = pd.DataFrame({"ticker": ["VCB"], "period_end": [QE[3]],
                         "sum_TotalAsset": [2000.0], "sum_VonQui": [200.0], "sum_NetIncome": [8.0]})
    out = apply_statement_type(det, summ, {"VCB": "bank"})
    r = out.iloc[0]
    assert np.isnan(r["net_revenue"])           # not applicable for banks -> NaN, not 0
    assert r["total_equity"] == 200.0           # from sector-specific summary
    assert r["total_liabilities"] == 1800.0
    assert r["share_capital"] == 50.0


def test_share_capital_validation_and_past_only_ffill():
    df = pd.DataFrame({
        "ticker": "AAA", "period_end": QE,
        "share_capital": [10.0, np.nan, 500.0, np.nan, 12.0],
        "total_equity": [100.0, 100.0, 100.0, 100.0, 100.0],
    })
    out = clean_share_capital(df, ffill_limit=4)
    assert list(out["share_capital"]) == [10.0, 10.0, 10.0, 10.0, 12.0]
    assert out["share_capital_invalid"].iloc[2]
    assert list(out["share_capital_source"]) == ["reported", "ffill", "ffill", "ffill", "reported"]


def test_spike_mask_does_not_mask_next_quarter():
    df = pd.DataFrame({"ticker": "VPB", "statement_type": "bank", "period_end": QE,
                       "customer_deposits": [150.0, 7.0, 160.0, 165.0, 170.0]})
    out = mask_source_spikes(df, ["customer_deposits"], ["bank"])
    assert np.isnan(out["customer_deposits"].iloc[1])
    assert out["customer_deposits"].iloc[2] == 160.0
    assert out["n_masked_spikes"].sum() == 1


def test_detect_statement_type():
    assert detect_statement_type("VCB", {"TotalAsset", "TienGui"}) == "bank"
    assert detect_statement_type("BVH", {"ThuPhiBaoHiem"}) == "insurance"
    assert detect_statement_type("SSI", {"TotalAsset"}) == "securities"
    assert detect_statement_type("FPT", {"TotalAsset"}) == "corporate"
