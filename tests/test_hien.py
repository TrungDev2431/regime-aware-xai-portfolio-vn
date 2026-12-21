"""Boundary and regression checks for the separate delivery."""

import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scripts.hien_data import (
    AUD,
    BASE,
    CFG,
    FIN,
    INDEXES,
    KEY,
    NEW,
    OUT,
    RAW,
    align,
    balances,
    check_index,
    extract,
    sha,
)
from scripts.hien_results import statistics


def bars():
    return pd.DataFrame(
        dict(
            datetime=pd.to_datetime(["2021-01-04", "2021-01-05", "2021-01-07"]),
            source="yahoo_finance:^HSI",
            downloaded_at="2026-10-15T13:03:23+00:00",
            open=100.0,
            high=150.0,
            low=90.0,
            close=[100.0, 110.0, 120.0],
        )
    )


def test_zip_rejects_traversal_and_changed_bytes(tmp_path):
    for name in ["../fake.parquet", "data/fake.parquet"]:
        with zipfile.ZipFile(tmp_path / "d.zip", "w") as z:
            z.writestr(name, b"bad")
        with pytest.raises(ValueError):
            extract(tmp_path / "d.zip", tmp_path / "r", {name: "wrong"})
        assert not (tmp_path / "r").exists()


def test_archive_contract(tmp_path):
    if not Path("data.zip").exists():
        pytest.skip("private delivery")
    expected = json.loads((AUD / "baseline.json").read_text())["members"]
    extract("data.zip", tmp_path, expected)
    extract("data.zip", tmp_path, expected)
    assert len(expected) == 16
    for name, h in expected.items():
        f = tmp_path / Path(name).name
        assert sha(f) == h and len(pd.read_parquet(f)) > 0


@pytest.mark.parametrize("problem", ["same", "conflict", "source", "bad_price", "missing"])
def test_duplicate_and_schema_gate(problem):
    d = bars()
    if problem in ("same", "conflict"):
        d = pd.concat([d, d.tail(1)], ignore_index=True)
        if problem == "conflict":
            d.loc[3, "close"] = 145.0
    elif problem == "source":
        d["source"] = "wrong"
    elif problem == "bad_price":
        d.loc[0, "high"] = 99.0
    else:
        d = d.drop(columns="close")
    with pytest.raises((ValueError, KeyError)):
        check_index(d, "hsi")


def test_return_is_native_lagged_and_expires():
    dates = pd.to_datetime(["2021-01-04", "2021-01-05", "2021-01-07", "2021-01-08", "2021-01-15"])
    a = align(bars(), dates, "hsi")
    np.testing.assert_allclose(a.hsi_r1, [np.nan, np.nan, 0.1, 120 / 110 - 1, np.nan])
    assert a.hsi_r5.isna().all()
    d = bars()
    d.loc[2, "close"] = 145.0
    pd.testing.assert_frame_equal(a.iloc[:3], align(d, dates, "hsi").iloc[:3])


def test_balance_units_and_release_boundary():
    x = pd.DataFrame(
        dict(
            ticker=["ABC"],
            total_assets=[1e9],
            total_liabilities=[2e8],
            total_equity=[8e8],
            log_assets=[np.log(1e9)],
            leverage=[0.2],
        )
    )
    for col, date in dict(
        period_end="2020-12-31",
        publication_date="2021-01-27",
        available_from="2021-01-28",
        date="2021-01-28",
    ).items():
        x[col] = pd.Timestamp(date)
    np.testing.assert_allclose(balances(x)[FIN], [[np.log(1e9), 0.2]])
    for wrong in [
        x.assign(date=x.publication_date),
        x.assign(total_assets=1e6),
        x.assign(date=pd.Timestamp("2021-08-01")),
    ]:
        with pytest.raises(ValueError):
            balances(wrong)


def test_net_annualization():
    r = pd.Series([0.10, -0.2, 0.01])
    x = pd.DataFrame(dict(return_net=r, turnover=0.2, cost=0.0004, pretrade=1))
    m = statistics(pd.Series([0.1, -0.1]), x)
    assert m["drawdown"] == pytest.approx(-0.2)
    assert m["sharpe"] == pytest.approx(np.sqrt(252) * r.mean() / np.std(r, ddof=1))
    assert m["annual_turnover"] == pytest.approx(0.2 * 252)
    assert m["cagr"] == pytest.approx((1.1 * 0.8 * 1.01) ** 84 - 1)


@pytest.mark.skipif(not (OUT / "panel.parquet").exists(), reason="private extension")
def test_frozen_columns_and_reconstruction():
    old = pd.read_parquet(BASE / "panel.parquet")
    d = pd.read_parquet(OUT / "panel.parquet")
    pd.testing.assert_frame_equal(d[old.columns], old, check_exact=True)
    assert not d.duplicated(KEY).any()
    calendar = pd.read_parquet(OUT / "asof.parquet")
    for k in INDEXES:
        source = pd.read_parquet(RAW / (k + "_clean.parquet"))
        a = align(source, calendar.date, k)
        pd.testing.assert_frame_equal(a, calendar[a.columns], check_exact=True)
        t = source.datetime.to_numpy()
        for h in CFG["horizons"]:
            idx = t.searchsorted(a.date.to_numpy(), side="left") - 1
            valid = (idx >= h) & ((a.date.to_numpy() - t[idx]) <= np.timedelta64(7, "D"))
            close = source.close.to_numpy()
            np.testing.assert_allclose(
                a[f"{k}_r{h}"], np.where(valid, close[idx] / close[idx - h] - 1, np.nan)
            )
    assert len(NEW) == 6 and len(d) == 87400


def test_public_evidence_and_claims():
    from scripts.hien_exhibits import verify_public
    from scripts.hien_data import CMP, RES

    estimates, pairs = verify_public()
    for name, ic, sr in [
        ("global", 0.0112, 0.397),
        ("soft", 0.0453, 0.462),
        ("momentum", 0.0428, 0.777),
        ("asia_global", 0.0597, 0.485),
        ("asia_soft", 0.0434, 0.127),
        ("F1_soft", 0.0678, 0.614),
        ("F4_soft", 0.0493, 0.612),
    ]:
        assert round(estimates.at[name, "rank_ic"], 4) == ic
        assert round(estimates.at[name, "sharpe"], 3) == sr
    assert ((pairs.low < 0) & (pairs.high > 0)).all()
    summary = pd.read_csv(CMP / "coverage_summary.csv").set_index("metric")
    assert summary.at["verified balance sheets", "updated"] == 86
    assert summary.at["scores with balances", "updated"] == 112
    x = pd.read_csv(RES / "attribution.csv").query("state=='all'")
    for name, group, num in [
        ("asia_global", "regional", 38),
        ("asia_soft", "regional", 26),
        ("F1_soft", "balances", 54),
        ("F4_soft", "missingness", 11),
    ]:
        assert x[(x.model == name) & (x.group == group)].splits.sum() == num
    region = x.query("model=='asia_global' and group=='regional'")
    assert round(region.mean_abs.mean() * 100, 3) == 0.020
    assert round(region.centered.mean() * 100, 3) == 0.001
    assert set(
        pd.read_csv(AUD / "new_data_inventory.csv").query("decision=='integrate'").filename
    ) == {k + "_clean.parquet" for k in INDEXES}
