import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from scripts.sensitivity import EXT, MACRO, OUT, lagged, sha

S = Path("docs/audit/scope")


@pytest.mark.parametrize("days", [60, 90, 120, 180])
def test_lag_boundaries(days):
    end = pd.Timestamp("2020-12-31")
    dates = end + pd.to_timedelta(np.array([0, 1, 120, 121]) + days, unit="D")
    keys = pd.DataFrame(dict(ticker="ABC", date=dates))
    q = pd.DataFrame(
        dict(ticker="ABC", period_end=[end, end + pd.Timedelta(days=180)], log_assets=[1.0, 2.0])
    )
    for value in (2.0, 999.0):
        q.loc[1, "log_assets"] = value
        np.testing.assert_allclose(
            lagged(keys, q, days)[f"log_assets_{days}"], [np.nan, 1, 1, np.nan]
        )


def test_scope_integrity():
    for path, digest in json.loads(Path("report/publication.json").read_text())["files"].items():
        assert sha(Path(path)) == digest, path
    models = pd.read_csv(S / "MODEL_FEATURE_USAGE_MATRIX.csv").set_index("experiment_id")
    paths = pd.read_csv(S / "PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv").set_index("id")
    assert (
        len(models) == 53 and models.index.is_unique and len(paths) == 103 and paths.index.is_unique
    )
    for row in pd.read_csv(S / "contrasts.csv").itertuples():
        for field, key, table, suffix in [
            ("ic", "delta_ic", models, ""),
            ("sharpe", "delta_sr", paths, "-20"),
        ]:
            a, b = table.loc[[row.model + suffix, row.ref + suffix], field]
            np.testing.assert_allclose(
                [a, a - b], [getattr(row, field), getattr(row, key)], atol=1e-10
            )


def test_extended_dashboard():
    app = AppTest.from_file("../dashboard/app.py", default_timeout=50).run()
    app.radio[0].set_value("Extended comparisons").run()
    for i, n in enumerate((5, 12, 2)):
        app.selectbox[0].select_index(i).run()
        assert not app.exception and len(app.dataframe[0].value) == n


@pytest.mark.skipif(not (OUT / "hmm.joblib").exists(), reason="requires private sensitivity run")
def test_independent_filtered_prefixes():
    im, sc, base, order, cut = joblib.load(EXT / "expanded/regime_hmm3_2023.joblib")
    panel = (
        pd.read_parquet(EXT / "panel.parquet")
        .drop_duplicates("date")
        .iloc[80:]
        .query("date<'2024-01-01'")
    )
    x = sc.transform(im.transform(panel[MACRO]))
    n = (panel.date <= cut).sum()
    cont, alt = joblib.load(OUT / "hmm.joblib")

    def objective(model):
        return model.score(x[:n]) - 0.5 * model.covars_prior * np.sum(1 / model._covars_)

    assert objective(cont) >= objective(base)
    diag = pd.read_csv(S / "hmm.csv")
    for i, model in enumerate([base, cont, alt]):
        train = np.stack([model.predict_proba(x[:j])[-1] for j in range(1, n + 1)])
        idx = np.argsort(np.average(x[:n, 1, None] * train, axis=0) / train.mean(axis=0))
        prob = np.stack([model.predict_proba(x[:j])[-1, idx] for j in range(n + 1, len(x) + 1)])
        if not i:
            original = prob
        else:
            assert (prob.argmax(1) != original.argmax(1)).sum() == diag.flips[i]
            np.testing.assert_allclose(abs(prob - original).mean(), diag.mean_abs_change[i])
        if i == 2:
            stored = (
                pd.read_parquet(OUT / "design.parquet")
                .drop_duplicates("date")
                .query("date.dt.year==2023")
            )
            np.testing.assert_allclose(prob, stored[["alt_p0", "alt_p1", "alt_p2"]])


@pytest.mark.skipif(not (OUT / "ic.csv").exists(), reason="requires private sensitivity run")
def test_independent_intervals():
    from scripts.sensitivity import BASE

    def load(root):
        ic = pd.read_csv(root / "ic.csv", parse_dates=["date"]).pivot(
            index="date", columns="model", values="ic"
        )
        returns = (
            pd.read_parquet(root / "portfolio_returns.parquet")
            .query("bps==20")
            .pivot(index="date", columns="strategy", values="return_net")
        )
        return ic, returns

    results = [load(root) for root in (BASE, EXT, OUT)]

    def extract(name, k):
        return next(t[k][name].dropna() for t in results if name in t[k])

    def sample(n, size):
        starts = np.random.default_rng(42).integers(n, size=(2000, (n + size - 1) // size))
        return ((starts[:, :, None] + np.arange(size)) % n).reshape(2000, -1)[:, :n]

    def sr(r):
        return np.sqrt(252) * r.mean(axis=-1) / r.std(axis=-1, ddof=1)

    for row in pd.read_csv(S / "contrasts.csv").itertuples():
        a, b = [extract(name, 0) for name in (row.model, row.ref)]
        r, s = [extract(name, 1) for name in (row.model, row.ref)]
        assert len(a) == 47 and len(r) == 978 and a.index.equals(b.index) and r.index.equals(s.index)
        ix = sample(978, 63)
        np.testing.assert_allclose(
            np.percentile((a - b).values[sample(47, 3)].mean(axis=1), [2.5, 97.5]),
            [row.low_ic, row.high_ic],
            atol=1e-10,
        )
        np.testing.assert_allclose(
            np.percentile(sr(r.values[ix]) - sr(s.values[ix]), [2.5, 97.5]),
            [row.low_sr, row.high_sr],
            atol=1e-10,
        )
        mask = r.index.year != 2023
        np.testing.assert_allclose(
            [(a - b)[a.index.year != 2023].mean(), sr(r[mask].values) - sr(s[mask].values)],
            [row.omit23_ic, row.omit23_sr],
            atol=1e-10,
        )


def test_attribution_tables():
    from scipy.stats import spearmanr

    from scripts.sensitivity import STOCK

    annual = pd.read_csv(S / "importance.csv")
    for row in pd.read_csv(S / "stability.csv").itertuples():
        x = (
            annual.loc[annual.model == row.model]
            .pivot(index="feature", columns="year", values="within_date")
            .loc[STOCK]
        )
        np.testing.assert_allclose(spearmanr(x[2021], x[2024]).statistic, row.rank_persistence)
    occ = pd.read_csv(S / "overlap.csv")
    assert (occ.low + occ.middle + occ.high == occ.days).all() and occ.simplex_error.max() < 1e-10
