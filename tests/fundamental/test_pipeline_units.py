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


# ---------- New Features & Valuation Tests ----------
def test_available_date_never_on_weekend():
    # Test Saturday (2023-04-15) and Sunday (2023-04-16)
    dates = pd.Series([pd.Timestamp("2023-04-15"), pd.Timestamp("2023-04-16"), pd.Timestamp("2023-04-17")])
    from fundamental.pit import next_trading_day
    snapped = next_trading_day(dates)
    assert (snapped.dt.dayofweek < 5).all()
    assert snapped.iloc[0] == pd.Timestamp("2023-04-17")  # Sat -> Mon (+2d)
    assert snapped.iloc[1] == pd.Timestamp("2023-04-17")  # Sun -> Mon (+1d)
    assert snapped.iloc[2] == pd.Timestamp("2023-04-17")  # Mon stays Mon


def test_growth_yoy_calculations():
    from fundamental.features import calculate_growth_yoy
    dates = [quarter_end(2022, q) for q in (1, 2, 3, 4)] + [quarter_end(2023, q) for q in (1, 2, 3, 4)]
    df = pd.DataFrame({
        "ticker": "AAA",
        "period_end": dates,
        "net_revenue": [100.0] * 4 + [120.0, 150.0, 80.0, 110.0],
        "net_income": [10.0, -5.0, 20.0, 30.0, 15.0, 10.0, 25.0, 40.0],
        "total_assets": [1000.0] * 8,
        "total_equity": [500.0] * 8,
    })
    out = calculate_growth_yoy(df)
    # Q1 2023 vs Q1 2022: rev 120 vs 100 -> +20%
    assert out["revenue_growth_yoy"].iloc[4] == pytest.approx(0.20)
    # Q1 2023 vs Q1 2022: ni 15 vs 10 -> +50%
    assert out["net_income_growth_yoy"].iloc[4] == pytest.approx(0.50)
    # Q2 2023 vs Q2 2022: past net_income was -5.0 (negative base) -> NaN (no sign flip)
    assert np.isnan(out["net_income_growth_yoy"].iloc[5])


def test_extended_ratios_operating_margin_and_coverage():
    from fundamental.features import calculate_ratios
    df = pd.DataFrame({
        "ticker": ["AAA", "VCB"],
        "period_end": [QE[3], QE[3]],
        "statement_type": ["corporate", "bank"],
        "net_revenue_ttm": [1000.0, np.nan],
        "operating_profit_ttm": [200.0, np.nan],
        "interest_expenses_ttm": [-50.0, np.nan],
        "net_income_ttm": [150.0, 500.0],
        "bank_total_income_ttm": [np.nan, 2000.0],
        "total_assets": [2000.0, 10000.0],
        "total_liabilities": [1200.0, 8000.0],
        "total_equity": [800.0, 2000.0],
        "shares_outstanding": [100.0, 500.0],
        "cfo_ttm": [180.0, np.nan],
        "cfi_ttm": [-80.0, np.nan],
    })
    out = calculate_ratios(df)
    # Corporate checks
    corp = out[out.ticker == "AAA"].iloc[0]
    assert corp["operating_margin_ttm"] == pytest.approx(0.20)
    assert corp["interest_coverage"] == pytest.approx(4.0)
    assert corp["debt_to_assets"] == pytest.approx(0.60)
    assert corp["eps_ttm"] == pytest.approx(1.50)
    assert corp["free_cash_flow_ttm"] == pytest.approx(100.0)  # 180 + (-80)
    assert corp["fcf_margin_ttm"] == pytest.approx(0.10)

    # Bank checks
    bank = out[out.ticker == "VCB"].iloc[0]
    assert bank["net_margin_ttm"] == pytest.approx(500.0 / 2000.0)  # Uses bank_total_income_ttm
    assert np.isnan(bank["free_cash_flow_ttm"])                      # Not applicable for banks


def test_valuation_asof_zero_lookahead():
    from fundamental.valuation import asof_join_daily, compute_daily_valuation
    # Quarterly fundamental data: published on 2023-05-15 (Q1) and 2023-08-14 (Q2)
    fpit = pd.DataFrame({
        "ticker": ["AAA", "AAA"],
        "statement_type": ["corporate", "corporate"],
        "fiscal_period": ["2023Q1", "2023Q2"],
        "available_date": [pd.Timestamp("2023-05-15"), pd.Timestamp("2023-08-14")],
        "shares_outstanding": [100.0, 100.0],
        "net_income_ttm": [50.0, 60.0],
        "total_equity": [200.0, 220.0],
        "net_revenue_ttm": [500.0, 550.0],
        "operating_profit_ttm": [80.0, 90.0],
    })
    # Daily price points
    prices = pd.DataFrame({
        "ticker": ["AAA"] * 4,
        "date": [
            pd.Timestamp("2023-05-12"),  # before Q1 available_date
            pd.Timestamp("2023-05-15"),  # exact Q1 available_date
            pd.Timestamp("2023-08-11"),  # before Q2 available_date (still Q1)
            pd.Timestamp("2023-08-14"),  # exact Q2 available_date
        ],
        "close_unadjusted": [10.0, 12.0, 14.0, 15.0],
    })
    merged = asof_join_daily(prices, fpit)
    val = compute_daily_valuation(merged)

    # Day 0: Before first available_date -> NaNs (no lookahead, no backfill)
    assert pd.isna(val.loc[0, "fiscal_period"])
    assert np.isnan(val.loc[0, "PE"])

    # Day 1: Exactly on Q1 available_date -> Q1 data visible
    assert val.loc[1, "fiscal_period"] == "2023Q1"
    assert val.loc[1, "market_cap"] == 1200.0  # 100 * 12
    assert val.loc[1, "PE"] == pytest.approx(1200.0 / 50.0)

    # Day 2: Still Q1 data
    assert val.loc[2, "fiscal_period"] == "2023Q1"

    # Day 3: Q2 data visible
    assert val.loc[3, "fiscal_period"] == "2023Q2"
    assert val.loc[3, "PE"] == pytest.approx(1500.0 / 60.0)


def test_load_unadjusted_prices_dir_and_scaling(tmp_path):
    from fundamental.valuation import load_unadjusted_prices
    # Create mock per-ticker parquet files mimicking Khoa's Alpha files
    sub_dir = tmp_path / "prices_dir"
    sub_dir.mkdir()

    # acb: prices in thousands VND (median ~20.0)
    df_acb = pd.DataFrame({
        "datetime": [pd.Timestamp("2023-01-03"), pd.Timestamp("2023-01-04")],
        "open": [19.5, 20.0],
        "high": [20.2, 20.5],
        "low": [19.4, 19.9],
        "close": [20.0, 20.5],
        "volume": [1000.0, 2000.0],
        "value": [20000.0, 41000.0],
    })
    df_acb.to_parquet(sub_dir / "acb.parquet")

    # Load from directory
    loaded = load_unadjusted_prices(sub_dir)
    assert len(loaded) == 2
    assert "ticker" in loaded.columns
    assert (loaded["ticker"] == "ACB").all()
    assert "date" in loaded.columns
    # Auto-scale check: 20.0 * 1000 = 20,000.0 VND
    assert loaded["close_unadjusted"].iloc[0] == 20000.0
    assert loaded["close_unadjusted"].iloc[1] == 20500.0


def test_ttm_from_ytd_cashflow_and_missing_q2():
    from fundamental.features import calculate_ttm_from_ytd
    dates = [
        quarter_end(2022, 1), quarter_end(2022, 2), quarter_end(2022, 3), quarter_end(2022, 4),
        quarter_end(2023, 1), quarter_end(2023, 2), quarter_end(2023, 3), quarter_end(2023, 4),
        quarter_end(2024, 1), quarter_end(2024, 3), quarter_end(2024, 4),
    ]
    # True discrete quarterly CFO: [10, 20, 30, 40] in 2022; [15, 25, 35, 45] in 2023; [20, (missing Q2), Q3=30, Q4=50]
    ytd_cfo = [10.0, 30.0, 60.0, 100.0, 15.0, 40.0, 75.0, 120.0, 20.0, 70.0, 120.0]
    df = pd.DataFrame({"ticker": "FPT", "period_end": dates, "cfo": ytd_cfo})
    out = calculate_ttm_from_ytd(df, ["cfo"])

    # Discrete quarter checks
    assert out["cfo_q"].iloc[0] == pytest.approx(10.0)
    assert out["cfo_q"].iloc[2] == pytest.approx(30.0)
    assert np.isnan(out["cfo_q"].iloc[9])  # 2024Q3 cannot compute discrete Q3 when 2024Q2 is missing

    # TTM checks (never double-counts YTD!)
    assert out["cfo_ttm"].iloc[3] == pytest.approx(100.0)   # 2022Q4 = YTD(2022Q4)
    assert out["cfo_ttm"].iloc[4] == pytest.approx(105.0)   # 2023Q1 = 15 + 100 - 10
    assert out["cfo_ttm"].iloc[5] == pytest.approx(110.0)   # 2023Q2 = 40 + 100 - 30
    assert out["cfo_ttm"].iloc[6] == pytest.approx(115.0)   # 2023Q3 = 75 + 100 - 60
    assert out["cfo_ttm"].iloc[7] == pytest.approx(120.0)   # 2023Q4 = YTD(2023Q4)
    # 2024Q3 TTM STILL computes cleanly via YTD(2024Q3) + YTD(2023Q4) - YTD(2023Q3) = 70 + 120 - 75 = 115!
    assert out["cfo_ttm"].iloc[9] == pytest.approx(115.0)
    assert out["cfo_ttm"].iloc[10] == pytest.approx(120.0)


def test_share_capital_allows_accumulated_losses_blocks_equity_copy():
    df = pd.DataFrame({
        "ticker": ["HAG", "HAG", "BVH", "BAD"],
        "period_end": [QE[0], QE[1], QE[0], QE[0]],
        # HAG has negative retained_earnings -> sc > eq is valid!
        # BVH has sc == total_equity -> source copy bug -> invalid!
        # BAD has sc = 500 vs eq = 100 and positive retained_earnings -> invalid!
        "share_capital": [90.0, 90.0, 200.0, 500.0],
        "total_equity": [50.0, 40.0, 200.0, 100.0],
        "retained_earnings": [-50.0, -60.0, 10.0, 10.0],
    })
    out = clean_share_capital(df)
    hag = out[out["ticker"] == "HAG"]
    assert not hag["share_capital_invalid"].any()
    assert hag["share_capital"].iloc[0] == 90.0
    assert out.loc[out["ticker"] == "BVH", "share_capital_invalid"].iloc[0]
    assert np.isnan(out.loc[out["ticker"] == "BVH", "share_capital"].iloc[0])
    assert out.loc[out["ticker"] == "BAD", "share_capital_invalid"].iloc[0]
    assert np.isnan(out.loc[out["ticker"] == "BAD", "share_capital"].iloc[0])


def test_available_date_q4_annual_lag_90_days():
    df = pd.DataFrame({"period_end": [quarter_end(2023, 3), quarter_end(2023, 4)]})
    out = assign_available_date(df, quarterly_lag_days=45, q4_lag_days=90)
    # 2023-09-30 + 45d = 2023-11-14 (Tue)
    assert out["available_date"].iloc[0] == pd.Timestamp("2023-11-14")
    # 2023-12-31 + 90d = 2024-03-30 (Sat) -> Mon 2024-04-01
    assert out["available_date"].iloc[1] == pd.Timestamp("2024-04-01")


def test_load_summary_wide_zero_balance_items_to_nan(tmp_path):
    from fundamental.pit import load_summary_wide
    rows = pd.DataFrame([
        {"ticker": "GAS", "year": 2024, "quarter": 1, "code": "TotalAsset", "value_raw": 90_000.0},
        {"ticker": "GAS", "year": 2024, "quarter": 1, "code": "TotalDebt", "value_raw": 0.0},
        {"ticker": "GAS", "year": 2024, "quarter": 1, "code": "TotalOwnerCapital", "value_raw": 0.0},
    ])
    rows.to_parquet(tmp_path / "GAS_BalanceSummary.parquet")
    wide = load_summary_wide(str(tmp_path))
    assert wide["sum_TotalAsset"].iloc[0] == 90_000_000.0
    assert np.isnan(wide["sum_TotalDebt"].iloc[0])
    assert np.isnan(wide["sum_TotalOwnerCapital"].iloc[0])


def test_valuation_true_ev_ebitda_and_dividend_yield():
    from fundamental.valuation import compute_daily_valuation
    df = pd.DataFrame({
        "ticker": ["FPT", "VCB", "SSI"],
        "statement_type": ["corporate", "bank", "securities"],
        "shares_outstanding": [100.0, 100.0, 100.0],
        "close_unadjusted": [50.0, 50.0, 50.0],  # market_cap = 5000
        "total_debt": [1000.0, np.nan, np.nan],
        "total_liabilities": [2500.0, 9000.0, 3000.0],
        "cash_and_equivalents": [400.0, np.nan, np.nan],
        "net_income_ttm": [500.0, 500.0, 200.0],
        "total_equity": [2000.0, 2000.0, 1000.0],
        "net_revenue_ttm": [4000.0, np.nan, 1000.0],
        "ebitda_ttm": [800.0, np.nan, np.nan],
        "operating_profit_ttm": [600.0, np.nan, np.nan],
        "free_cash_flow_ttm": [300.0, np.nan, np.nan],
        "dividends_paid_ttm": [-250.0, np.nan, np.nan],
    })
    val = compute_daily_valuation(df)
    # FPT: EV = 5000 + 1000 - 400 = 5600 (uses total_debt, not total_liabilities 2500!)
    assert val.loc[0, "enterprise_value"] == pytest.approx(5600.0)
    assert val.loc[0, "EV_EBITDA"] == pytest.approx(5600.0 / 800.0)  # uses ebitda_ttm = 800
    assert val.loc[0, "dividend_yield"] == pytest.approx(250.0 / 5000.0)
    # VCB (bank): PS, EV_EBITDA, dividend_yield are NaN
    assert np.isnan(val.loc[1, "PS"])
    assert np.isnan(val.loc[1, "EV_EBITDA"])
    assert np.isnan(val.loc[1, "dividend_yield"])
    # SSI (securities): PS is valid (5000 / 1000 = 5.0), EV_EBITDA is NaN
    assert val.loc[2, "PS"] == pytest.approx(5.0)
    assert np.isnan(val.loc[2, "EV_EBITDA"])



