"""
Data tests on the REAL output (skipped if the pipeline has not been run).
These are the acceptance criteria of docs/01_development_plan.md section 1.2.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fundamental.universe import UNIVERSE

ROOT = Path(__file__).resolve().parents[2]
PIT = ROOT / "data" / "processed" / "fundamental_pit.parquet"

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
