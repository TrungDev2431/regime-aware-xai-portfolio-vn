from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from scripts.adversarial import DOC, VAL, scramble
from scripts.field_sources import STORE


def test_permutation_is_causal_and_paired():
    x = pd.DataFrame(
        {
            "date": [1, 1, 2, 2, 3, 3, 4, 4],
            "ticker": ["A", "B"] * 4,
            VAL[0]: [1, np.nan, 2, 3, 4, np.nan, 5, 6],
        }
    )
    x[VAL[1]] = x[VAL[0]] * 10
    z = scramble(x)
    pd.testing.assert_frame_equal(z.iloc[:6], scramble(x.iloc[:6]))
    pd.testing.assert_frame_equal(z.isna(), x[VAL].isna())
    assert z.iloc[2, 0] == 3 and z.iloc[3, 0] == 2
    assert z.iloc[0, 0] == 1 and z.iloc[4, 0] in [1, 2, 3, 4]
    np.testing.assert_array_equal(z[VAL[0]] * 10, z[VAL[1]])


def test_deduplicated_stock_inventory():
    x = pd.read_csv("qc/actual_alpha_inventory.csv")
    a = x[x.source.isin(["Alpha core", "Alpha mirror"])]
    assert a.tickers.nunique() == 49 and len(a) == 156
    assert a.sha256.value_counts().eq(2).all()
    assert set(a.tickers) == set(x[x.source == "Trung compiled same roster"].tickers.item().split())
    assert pd.read_csv("qc/selection_bias.csv").pre_score.sum() == 84


def test_issuer_gates():
    x = pd.read_csv("qc/issuer_fields.csv", parse_dates=["available_from", "publication_date"])
    ok = x[x.verification_status.isin(["A", "B"])]
    assert ok.unit_evidence.all()
    assert (
        ok.available_from.dropna()
        .gt(ok.publication_date)
        .reindex(ok.available_from.dropna().index)
        .all()
    )
    assert ok.query("ticker=='PNJ' and fiscal_period=='2023Q3'").empty
    assert ok.query("basis!='closing'").matches_reference.all()
    assert ok.query("basis=='closing'").groupby("document_hash").financial_field.nunique().eq(4).all()


def test_control_contrasts():
    for version in ["original", "expanded"]:
        a = pd.read_csv(DOC / f"{version}_controls.csv")
        assert len(a) == 12 and a.scores.eq(6882).all()
        for _, g in a.groupby("family"):
            z = g.set_index("control")
            pd.testing.assert_series_equal(z.loc["F0"], z.loc["F5"], check_names=False)
        u = pd.read_csv(DOC / f"{version}_usage.csv")
        s = u.query("family=='soft' and control=='F1'")
        assert len(s) == 8 and s.train_present.min() > 0
        if version == "original":
            assert s[["splits", "gain", "mean_abs_shap", "changed_min_max"]].eq(0).all().all()
            assert (
                a.query("family=='soft' and control in ['F2','F3','F4']").changed_scores.eq(0).all()
            )
            assert u.query(
                "family=='global' and control=='F1' and splits>0"
            ).year.unique().tolist() == [2023, 2024]
        else:
            assert (s.groupby("year").splits.sum() > 0).all()


@pytest.mark.skipif(not (STORE / "daily.parquet").exists(), reason="Licensed workspace")
def test_new_evidence_chain():
    x = pd.read_parquet(STORE / "daily.parquet")
    assert not x.duplicated(["date", "ticker"]).any()
    assert x.publication_date.lt(x.date).all()
    assert (x.date - x.period_end).dt.days.between(1, 185).all()
    assert x.total_assets.eq(x.total_liabilities + x.total_equity).all()
    for r in pd.read_csv("qc/issuer_archives.csv").itertuples():
        b = (STORE / "objects" / r.evidence_hash).read_bytes()
        assert sha256(b).hexdigest() == r.evidence_hash and r.url.encode() in b
        p = (STORE / "objects" / r.document_hash).read_bytes()
        assert sha256(p).hexdigest() == r.document_hash and b"%PDF" in p[:100]


def test_valuation_partial_and_flows():
    x = pd.read_csv("qc/valuation_points.csv")
    assert len(x) == 4 and not x.strict.any() and x.book_to_market.sum() == 3
    assert (x.annual_date < x.interim_date).all() and (x.interim_date < x.date).all()
    assert (x.date > x.announcement).all()
    f = pd.read_csv("qc/stock_flows.csv")
    assert f.ticker.nunique() == 50 and f.valid.sum() == 833


def test_controls_dashboard():
    app = AppTest.from_file(
        Path("dashboard/pages/2_Feature_audit.py").resolve(), default_timeout=40
    ).run()
    assert not app.exception
    assert app.metric[0].value == "54"
    app.radio[0].set_value("FPT only").run()
    assert not app.exception and app.metric[0].value == "0"


def test_all_roster_and_late_kido():
    status = pd.read_csv("qc/final_period_status.csv").query("roster")
    assert status.groupby("ticker").fiscal_period.nunique().eq(33).all()
    assert len(status) == 1650 and status.ticker.nunique() == 50
    assert status.balance.sum() == 86 and status.matched_pdf.sum() == 284
    fields = pd.read_csv("qc/all_verified_fields.csv")
    assert fields.versions.sum() == 392
    k = fields.query("ticker=='KDC' and financial_field=='total_assets'")
    assert len(k) == 3 and not k.model_input.any()
    coverage = pd.read_csv(DOC / "field_coverage.csv")
    assert coverage.query("ticker=='KDC' and sample=='test'").eligible_keys.sum() == 0
    assert (
        coverage.query("sample=='test' and field=='total_assets'").keys_in_pooled_model.sum() == 528
    )


def test_published_control_paths():
    scores = pd.read_csv(DOC / "MODEL_FEATURE_USAGE_MATRIX.csv")
    paths = pd.read_csv(DOC / "PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv")
    assert scores.experiment_id.is_unique and len(scores) == 91
    assert paths.id.is_unique and len(paths) == 274
    for tag, run in [("original", "adversarial"), ("expanded", "field-expanded")]:
        for row in pd.read_csv(DOC / f"{tag}_controls.csv").itertuples():
            if row.control not in ["F3", "F4"] and not (tag == "expanded" and row.control == "F1"):
                continue
            key = f"{run}/{row.control}_{row.family}"
            assert scores[scores.experiment_id == key].ic.item() == pytest.approx(row.ic)
            assert paths[paths.source_model == key].sharpe.item() == pytest.approx(row.sharpe)
