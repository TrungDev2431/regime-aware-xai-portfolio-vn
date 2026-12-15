from pathlib import Path
import json

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from scripts.financial_panel import build, multiples
from scripts.vintages import period
from scripts.available import eligibility, extreme_returns, sha


def test_date_order_and_expiry():
    cal = pd.bdate_range("2021-04-01", "2021-10-20")
    keys = pd.DataFrame({"date": cal, "ticker": "ABC"})
    v = pd.DataFrame(
        [
            dict(
                ticker="ABC",
                financial_field=k,
                normalized_value=y,
                document_id=str(i),
                document_hash=str(i),
                fiscal_period="2021Q1",
                verification_status="A",
                publication_date=pd.Timestamp(d),
                available_from=pd.Timestamp(f),
            )
            for i, (d, f, x) in enumerate(
                [("2021-04-09", "2021-04-12", 100), ("2021-05-10", "2021-05-11", 150)]
            )
            for k, y in [("total_assets", x), ("total_equity", 80), ("total_liabilities", x - 80)]
        ]
    )
    a = build(v, "A", keys).set_index("date")
    assert a.index.min() == pd.Timestamp("2021-04-12")
    assert a.loc["2021-05-10", "total_assets"] == 100 and a.loc["2021-05-11", "total_assets"] == 150
    assert (a.index.max() - pd.Timestamp("2021-03-31")).days <= 185
    v.loc[v.document_id == "1", "normalized_value"] *= 10
    b = build(v, "A", keys).set_index("date")
    pd.testing.assert_frame_equal(a.loc[:"2021-05-10"], b.loc[:"2021-05-10"])


def test_reporting_periods():
    assert period("Consolidated Financial Statements Q4.2021", pd.Timestamp("2022-01-25")) == (
        "2021Q4",
        "quarterly",
    )
    assert period(
        "Reviewed Consolidated Interim Financial Statements", pd.Timestamp("2024-08-20")
    ) == ("2024Q2", "reviewed")


def test_negative_and_unavailable_values():
    b = multiples(*map(pd.Series, [[10, 10, 100], [20, 20, np.nan], [-3, 4, 10], [0, 5, 2]]))
    assert b.PE.isna().tolist() == [True, False, True] and b.PB[1] == 40
    assert b.market_cap.isna().tolist() == [False, False, True]


def test_recovery_dashboard():
    a = AppTest.from_file("../dashboard/pages/1_Recovery.py", default_timeout=40).run()
    for page in a.radio[0].options:
        a.radio[0].set_value(page).run()
        assert not a.exception and not a.error and a.dataframe


def test_scope_conflict():
    x = pd.read_csv("qc/publication_date_evidence.csv")
    r = x[x.document_hash.str.startswith("2a32fbc", na=False)]
    assert len(r) == 1 and r.iloc[0].verification_status == "C"
    assert r.iloc[0].consolidation_type.startswith("separate")
    y = pd.read_csv("qc/share_correction.csv")
    assert y.supersedes_document_id.iloc[1] == y.document_id.iloc[0]
    assert y.available_from.iloc[0] < y.available_from.iloc[1]


def test_publication():
    for k, h in json.loads(Path("report/publication.json").read_text())["files"].items():
        assert sha(k) == h
    for name, count in [
        ("MODEL_FEATURE_USAGE_MATRIX", 81),
        ("PORTFOLIO_EXPERIMENT_USAGE_MATRIX", 264),
    ]:
        x = pd.read_csv("docs/audit/recovered/" + name + ".csv")
        assert len(x) == count and x.iloc[:, 0].is_unique


def test_return_screen_boundary():
    current = pd.Series([2420, 1980, 2420.001, 1979.999, 0.33, np.nan, 1.0])
    previous = pd.Series([2200] * 4 + [0.30, 1.0, np.nan])
    assert extreme_returns(current, previous).tolist() == [
        False,
        False,
        True,
        True,
        False,
        False,
        False,
    ]


@pytest.mark.parametrize("folder", ["available", "available-v2"])
def test_causal_universe(folder):
    path = Path("outputs") / folder / "panel.parquet"
    if not path.exists():
        pytest.skip("local run")
    d = pd.read_parquet(path)
    prior = d.date < "2022-01-01"
    d.loc[~prior, "trading_value"] = 0
    d.index_member = False
    assert eligibility(d, 5e9)[prior].equals(d.eligible[prior])


@pytest.mark.skipif(not Path("outputs/disclosure/predictions.parquet").exists(), reason="local run")
def test_placebo():
    a = pd.read_parquet("outputs/disclosure/predictions.parquet").query("model=='strict_soft'")
    b = pd.read_parquet("outputs/placebo/predictions.parquet").query("model=='soft'")
    cols = ["ticker", "date", "score", "rank"]
    pd.testing.assert_frame_equal(
        a[cols].reset_index(drop=True),
        b[cols].astype({"score": "float64"}).reset_index(drop=True),
        check_exact=True,
    )


def test_trailing_calendar_and_mutation():
    from scripts.trailing_audit import audit

    x = pd.DataFrame(
        dict(
            ticker="TEST",
            fiscal_period=["2019Q4", "2020Q1", "2020Q2", "2020Q3", "2020Q4", "2021Q2"],
            cfo=[20, 2, 7, 10, 12, 9],
            cfo_q=[None, 2, 5, 3, 2, 9],
            cfo_ttm=[None, None, None, None, 12, 13],
            net_income=[1] * 6,
            net_revenue=[2] * 6,
            net_income_ttm=[None, None, None, 4, 4, 4],
            net_revenue_ttm=[None, None, None, 8, 8, 8],
        )
    )
    out = audit(x)
    assert out.iloc[4].eq("match").all()
    assert out.iloc[5].eq("incomplete inputs").all()
    x.loc[5, "cfo"] = 100
    pd.testing.assert_frame_equal(out.iloc[:5], audit(x).iloc[:5])


@pytest.mark.skipif(not Path("outputs/available-v2/panel.parquet").exists(), reason="local run")
def test_return_screen_eligibility():
    dated = pd.read_parquet("data/processed/stock_daily_core_clean.parquet").sort_values(
        ["ticker", "date"]
    )
    prior = dated.groupby("ticker").adj_close.shift()
    exact = extreme_returns(dated.adj_close, prior)
    assert dated.loc[dated.extreme != exact, ["ticker", "date"]].values.tolist() == [
        ["SHB", pd.Timestamp("2018-05-29")]
    ]
    for flags, n, affected in [(dated.extreme, 35, 3130), (exact, 34, 2878)]:
        window = flags.groupby(dated.ticker).transform(lambda g: g.rolling(252, min_periods=1).max())
        assert flags.sum() == n and dated.loc[flags].ticker.nunique() == 6
        assert window.sum() == affected and not window[dated.index_member].any()
    history = dated.groupby("ticker").tradable.transform(lambda g: g.rolling(60).sum())
    assert (dated.index_member & history.eq(60)).equals(dated.eligible)
    assert dated.eligible.sum() == 50076

    for folder, floor, kept, excluded in [
        ("available-v2", 5e9, 62376, 995),
        ("available-v2/stress", 20e9, 55308, 637),
    ]:
        d = pd.read_parquet(Path("outputs") / folder / "panel.parquet")
        assert d.eligible.sum() == kept and eligibility(d, floor).equals(d.eligible)
        d["extreme"] = False
        d["action_reliable"] = d.adj_close.gt(0) & d.factor.gt(0) & d.ret.notna()
        loose = eligibility(d, floor)
        assert loose[d.eligible].all() and loose.sum() - kept == excluded
