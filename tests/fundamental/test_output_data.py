"""
Data tests on the REAL output (skipped if the pipeline has not been run).
These are the acceptance criteria of docs/01_development_plan.md section 1.2.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest

from fundamental.universe import UNIVERSE

ROOT = Path(__file__).resolve().parents[2]
PIT = ROOT / "data" / "processed" / "fundamental_pit.parquet"
VAL = ROOT / "data" / "processed" / "valuation_pit.parquet"
FEAT_DAILY = ROOT / "data" / "processed" / "fundamental_features.parquet"
CAL = ROOT / "data" / "external_inputs" / "trading_calendar.parquet"
KHOA_UNADJ = ROOT / "data" / "quant_research_data" / "01_stock_vn30_orig_unadjusted"

pytestmark = pytest.mark.skipif(not PIT.exists(), reason="run s02 + s03 first")


@pytest.fixture(scope="module")
def df():
    return pd.read_parquet(PIT)


def test_no_lookahead(df):
    assert (df["available_date"] > df["period_end"]).all()


def test_unique_key_and_fiscal_format(df):
    assert not df.duplicated(["ticker", "period_end"]).any()
    assert df["fiscal_period"].str.fullmatch(r"\d{4}Q[1-4]").all()


def test_all_universe_tickers_present(df):
    assert set(UNIVERSE) <= set(df["ticker"])


def test_quarter_coverage_at_least_90pct(df):
    w = df[df["period_end"] >= "2017-01-01"]
    assert len(w) / (len(UNIVERSE) * 32) >= 0.90


def test_no_inf(df):
    assert not np.isinf(df.select_dtypes("number")).any().any()


def test_accounting_identity_98pct(df):
    b = df.dropna(subset=["total_assets", "total_liabilities", "total_equity"])
    b = b[b["total_assets"] > 0]
    err = (b["total_assets"] - (b["total_liabilities"] + b["total_equity"])).abs() / b["total_assets"]
    assert (err < 0.01).mean() >= 0.98


def test_shares_positive_and_plausible(df):
    s = df["shares_outstanding"].dropna()
    assert (s > 0).all()
    assert s.max() < 2e10  # < 20 bn shares for any VN30 name


def test_statement_types_valid(df):
    assert set(df["statement_type"]) <= {"corporate", "bank", "securities", "insurance"}


def test_not_applicable_is_nan_not_zero(df):
    bank = df[df["statement_type"] == "bank"]
    assert bank["net_revenue"].isna().all()
    assert bank["current_ratio"].isna().all()


def test_ssi_has_revenue_and_ps(df):
    ssi = df[(df["ticker"] == "SSI") & (df["period_end"] >= "2017-01-01")]
    assert ssi["net_revenue"].notna().mean() >= 0.90
    if VAL.exists():
        v = pd.read_parquet(VAL, columns=["ticker", "PS"])
        ssi_v = v[v["ticker"] == "SSI"]
        assert ssi_v["PS"].notna().mean() >= 0.85


@pytest.mark.skipif(not VAL.exists(), reason="run s05_valuation_daily first")
def test_valuation_covers_all_49_khoa_vn30_tickers():
    if not KHOA_UNADJ.exists():
        pytest.skip("Khoa package not present")
    khoa_tickers = {p.stem.upper() for p in KHOA_UNADJ.glob("*.parquet")}
    v_tickers = set(pd.read_parquet(VAL, columns=["ticker"])["ticker"].unique())
    assert khoa_tickers <= v_tickers


@pytest.mark.skipif(not VAL.exists(), reason="run s05_valuation_daily first")
def test_valuation_no_lookahead_and_no_holidays():
    v = pd.read_parquet(VAL, columns=["date", "ticker", "available_date"])
    has_avail = v["available_date"].notna()
    assert (v.loc[has_avail, "available_date"] <= v.loc[has_avail, "date"]).all()
    if CAL.exists():
        cal_dates = set(pd.read_parquet(CAL, columns=["date"])["date"])
        assert v["date"].isin(cal_dates).all()


@pytest.mark.skipif(not VAL.exists(), reason="run s05_valuation_daily first")
def test_valuation_no_inf_and_sector_masks():
    v = pd.read_parquet(VAL)
    assert not np.isinf(v.select_dtypes("number")).any().any()
    bank = v[v["statement_type"] == "bank"]
    assert bank["PS"].isna().all()
    assert bank["EV_EBITDA"].isna().all()


@pytest.mark.skipif(not VAL.exists(), reason="run s05_valuation_daily first")
def test_valuation_no_double_dilution_anchor_tickers():
    v = pd.read_parquet(VAL, columns=["date", "ticker", "PE", "PB"])
    v2018 = v[v["date"].dt.year == 2018]
    fpt_pe = v2018.loc[v2018["ticker"] == "FPT", "PE"].median()
    hpg_pe = v2018.loc[v2018["ticker"] == "HPG", "PE"].median()
    vnm_pb = v2018.loc[v2018["ticker"] == "VNM", "PB"].median()
    assert 6.0 <= fpt_pe <= 18.0
    assert 4.5 <= hpg_pe <= 15.0
    assert 5.0 <= vnm_pb <= 15.0


@pytest.mark.skipif(not FEAT_DAILY.exists(), reason="run s05_valuation_daily first")
def test_daily_fundamental_features_grain_and_metadata():
    feat = pd.read_parquet(FEAT_DAILY, columns=["date", "ticker"])
    assert not feat.duplicated(["date", "ticker"]).any()
    for p in (PIT, VAL, FEAT_DAILY):
        meta = pq.read_schema(p).metadata or {}
        assert b"dataset_version" in meta and b"source" in meta

