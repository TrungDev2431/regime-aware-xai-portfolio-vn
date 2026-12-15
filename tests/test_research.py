"""Financial fixtures, adversarial leakage checks and real-artifact acceptance."""

from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits
from src.vnresearch import data, features, models, regime, portfolio
from src.vnresearch.__main__ import run, verified_run
from src.vnresearch.audit import KEY, PROC, sha
from src.vnresearch.comparison import paired_sharpe
from src.vnresearch.verify import verify

OUT = Path("outputs/replay-full")


def cfg(mode):
    return json.loads(Path(f"config/{mode}.json").read_text())


def read(name):
    return pd.read_parquet(OUT / (name + ".parquet"))


@pytest.fixture(scope="module")
def panel():
    return pd.read_parquet(data.PANEL)


@pytest.fixture(scope="session", autouse=True)
def single_thread():
    with threadpool_limits(limits=1):
        yield


def test_freeze():
    assert data.check_gate() == json.loads((OUT / "run.json").read_text())["manifest"]


def test_immutability_and_schema(panel):
    assert not panel.duplicated(KEY).any()
    assert panel.ticker.str.fullmatch("[A-Z0-9]{3}").all()
    assert not data.bad_ohlc(panel.dropna(subset=data.OHLC)).any()
    assert not panel.loc[panel.invalid_range, ["adj_low", "adj_high"]].notna().any().any()
    u = pd.read_parquet(PROC / "universe_vn30_daily.parquet")
    assert len(panel.merge(u, on=KEY, validate="1:1")) == len(panel) == len(u)
    with pytest.raises(pd.errors.MergeError):
        panel.merge(pd.concat([u, u.head(1)]), on=KEY, validate="1:1")


def test_mwg_and_scale(panel):
    z = panel[panel.ticker.eq("MWG")].set_index("date")
    assert z.loc["2021-08-30", "ret"] == pytest.approx(110600 * 1.5 / (164500 - 500) - 1, abs=0.00025)
    assert z.loc[:"2021-08-27", "correction"].eq(1).all()
    assert np.allclose(z.adj_close, z.factor * z.close, equal_nan=True)


def test_history(panel):
    assert panel.groupby("date").index_member.sum().eq(30).all()
    assert (panel.index_member & panel.tradable)[panel.eligible].all()
    ros = panel[panel.ticker.eq("ROS")].set_index("date")
    assert ros.loc["2021-01-29", "index_member"] and not ros.loc["2021-02-01", "index_member"]
    tab = pd.read_csv("config/membership.csv", parse_dates=["effective_from"])
    with pytest.raises(ValueError):
        data.membership(panel.date.unique(), pd.concat([tab, tab]))
    d = panel.date.drop_duplicates().iloc[:400]
    a = data.membership(d, tab)
    tab.loc[14, "tickers"] = tab.tickers.iloc[0]
    pd.testing.assert_frame_equal(a, data.membership(d, tab))


@pytest.mark.parametrize(
    "release,by", [("announcement", "ticker"), ("macro", None), ("US_close", None)]
)
def test_pit(release, by):
    dates = pd.to_datetime(["2024-01-04", "2024-01-05", "2024-01-08", "2024-01-18"])
    left = pd.DataFrame(dict(date=dates, ticker="AAA"))
    right = pd.DataFrame({release: dates[1:2], "value": [22.0]})
    if by:
        right["ticker"] = "AAA"
    got = data.asof(left, right, release, by)
    np.testing.assert_allclose(got.value, [np.nan, np.nan, 22, np.nan])
    with pytest.raises(ValueError):
        data.asof(left, pd.concat([right, right]), release, by)


def test_calendar_and_availability(panel):
    for c in panel.filter(regex="_obs$"):
        assert (panel[c].isna() | (panel[c] < panel.date)).all()
    f = pd.read_parquet(PROC / "foreign_flow.parquet").dropna(subset=["net_value"])
    assert (f.GtMua - f.GtBan).eq(f.net_value).all()
    assert (f.KLMua - f.KLBan).eq(f.net_volume).all()


def test_execution_aligned_label():
    d = pd.DataFrame(
        dict(
            ticker="ABC",
            date=pd.bdate_range("2022-01-03", periods=7),
            eligible=True,
            tradable=True,
            adj_close=[1.0, 10, 12, 15, 8, 9, 11],
        )
    )
    t = features.targets(d, 5)
    assert t.target_return[0] == pytest.approx(0.1)
    assert t.target_return.isna().sum() == 6 and t.label_end_date[0] == d.date[6]
    d.loc[6, "tradable"] = False
    assert features.targets(d, 5).target_return.isna().all()


def test_purge_strict(panel):
    y = features.targets(panel, 20)
    boundary = pd.Timestamp("2023-01-03")
    assert (y.label_end_date == boundary).any()
    keep = features.split(y, boundary)
    assert not keep[y.label_end_date >= boundary].any()
    assert y[features.split(y, boundary, True)].date.min() >= pd.Timestamp("2021-01-03")


def test_small_and_constant_cross_sections():
    a = pd.DataFrame({c: np.ones(6) for c in features.STOCK}).assign(date=1)
    assert features.normalize(a)[features.STOCK].isna().all().all()
    a["r1"] = range(6)
    assert features.normalize(a.iloc[:4]).r1.isna().all()


def test_future_mutation(panel, tmp_path):
    # Recompute the stock transforms, fit fresh states and regressions twice.
    # Future labels, quotes and market history all change after the cut.
    conf = cfg("smoke")
    cut = pd.Timestamp("2024-05-31")

    def replay(x, path):
        path.mkdir()
        m = x.drop_duplicates("date")
        t = regime.regime(m, conf, path)
        f = features.normalize(features.stock_features(x))
        a = models.assemble(f, m, t)
        y = features.targets(x, 20)
        pred = models.train(a, {20: y}, conf, path)
        o = portfolio.targets(
            pred[pred.model.eq("soft")],
            x.pivot(index="date", columns="ticker", values="ret"),
            5,
            "inverse",
            True,
            False,
        )
        return (
            f[f.date <= cut],
            t[t.date <= cut],
            pred[pred.date <= cut][KEY + ["score", "rank"]],
            np.array([w for dt, w, _ in o.values() if dt <= cut]),
        )

    x = panel.copy()
    mask = x.date > cut
    x.loc[mask, ["adj_close", "adj_high", "adj_low", "trading_value", "volume"]] *= 3
    x.loc[mask, features.STATE + ["ret"]] = 0.25
    a = replay(panel, tmp_path / "original")
    b = replay(x, tmp_path / "changed")
    for i in range(3):
        pd.testing.assert_frame_equal(a[i], b[i], check_exact=True)
    np.testing.assert_array_equal(a[3], b[3])


def test_hmm_filter_prefix():
    model = joblib.load(OUT / "regime_hmm3_2022.joblib")[2]
    x = np.random.default_rng(42).normal(size=(50, len(features.STATE)))
    p = regime.filtered(model, x)
    np.testing.assert_allclose(p[:16], regime.filtered(model, x[:16]), atol=1e-12)
    np.testing.assert_allclose(p.sum(1), 1.0)


def test_training_cutoffs_and_probabilities():
    t = read("regimes")
    assert (t.cutoff < t.date).all()
    assert np.allclose(t[["p0", "p1", "p2", "p3"]].sum(axis=1), 1)
    assert t.family.nunique() == 9
    for family in t.family.unique():
        assert (OUT / f"regime_{family}_2021.joblib").is_file()
    f = pd.read_csv(OUT / "folds.csv")
    assert (f.last_label < f.test_start).all() and (f.inner_last_label < f.val_start).all()
    assert not f.features.str.contains("target|label|future").any()


@pytest.mark.parametrize("name", ["global", "raw", "soft", "raw_soft"])
def test_fold_reconstruction(name):
    cols, bundle = joblib.load(OUT / f"{name}_2024.joblib")
    x = read("design").merge(read("targets20"), on=KEY, validate="1:1")
    tr = x[features.split(x, "2024-01-01")]
    pipe = bundle["global"]
    np.testing.assert_allclose(pipe[0].statistics_, tr[cols].median().to_numpy())
    np.testing.assert_allclose(
        pipe[1].mean_, tr[cols].fillna(tr[cols].median()).mean().to_numpy(), atol=1e-10
    )
    p = read("predictions")
    sel = p[p.model.eq(name) & p.year.eq(2024)]
    a = sel[KEY].merge(x, on=KEY, validate="1:1")
    np.testing.assert_array_equal(pipe.predict(a[cols]), sel.score)


@pytest.mark.parametrize("rule", ["equal", "inverse", "minvar"])
def test_weight_constraints(rule):
    w, _ = portfolio.weights(pd.DataFrame(np.random.default_rng(0).normal(size=(60, 5))), rule)
    assert w.min() >= 0 and w.sum() == pytest.approx(1)
    if rule == "minvar":
        assert w.max() <= 0.4000001
    if rule == "equal":
        np.testing.assert_allclose(w, 0.2)


def test_cost_and_cash():
    post, cash, fee = portfolio.rebalance(
        np.array([1.0, 0.0]), 0, np.array([0.0, 1.0]), np.array([True, True]), 100
    )
    assert post[1] == pytest.approx(0.99 / 1.01)
    assert fee.sum() == pytest.approx(0.01 * (1 + post[1]))
    assert cash == pytest.approx(0)
    post, cash, fee = portfolio.rebalance(
        np.zeros(2), 1.0, np.array([0.4, 0.0]), np.array([True, True]), 0
    )
    assert cash == pytest.approx(0.6)


def test_position_drift_and_missed_orders():
    d = pd.date_range("2020-01-01", periods=5)
    price = pd.DataFrame(
        {"A": [99.0, 10.0, 20.0, np.nan, 15.0], "B": [1.0, 1.0, 1.0, 1.0, 1.0]}, index=d
    )
    orders = {
        1: (d[0], np.array([0.5, 0.5]), "equal"),
        3: (d[2], np.array([0.0, 1.0]), "equal"),
        4: (d[3], np.array([0.0, 1.0]), "equal"),
    }
    daily, trades, _, hold = portfolio.simulate(price, price.notna(), orders, 1, 0)
    np.testing.assert_allclose(daily.nav, [1, 1.5, 1.5, 1.25])
    assert hold[(hold.date == d[2]) & hold.ticker.eq("A")].weight.iloc[0] == pytest.approx(2 / 3)
    assert daily.turnover.iloc[-1] == pytest.approx(1.5 / 1.25)
    assert daily.locked.sum() == 1 and trades.loc[~trades.filled, "traded"].eq(0).all()
    assert portfolio.stats(daily).drawdown == pytest.approx(1.25 / 1.5 - 1)
    with pytest.raises(ValueError):
        portfolio.simulate(price, price.notna(), {1: (d[1], np.zeros(2), "equal")}, 1, 0)


def test_shap():
    t = read("shap")
    g = t.groupby(["model"] + KEY)
    np.testing.assert_allclose(g.shap.sum() + g.base.first(), g.score.first(), atol=1e-6)
    assert g.size().min() == len(features.STOCK)


def test_paired_blocks():
    a = np.arange(200.0)
    np.testing.assert_allclose(paired_sharpe(a, a, 21, 42), [0, 0])


def test_all_ledgers():
    assert verify(OUT)["paths"] == 80


def test_smoke_replay_and_tamper(tmp_path, monkeypatch):
    # Use an isolated directory under the project so artifact paths remain portable.
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(dir="outputs") as temp:
        out = Path(temp)
        conf = cfg("smoke")
        run("run-robustness", conf, out, True)
        assert verified_run(out, conf)["status"] == "PASS"
        for name in ["predictions", "portfolio_nav", "shap"]:
            assert sha(out / (name + ".parquet")) == sha(
                Path("outputs/clean-smoke") / (name + ".parquet")
            )
        (out / "performance.csv").write_text("altered")
        with pytest.raises(ValueError, match="stale"):
            verified_run(out, conf)


def test_trading_units(panel):
    # CafeF turnover rounded to 0.01 billion. Allow one vendor reporting increment.
    a = panel[panel.eligible & panel.low.notna()]
    assert (a.trading_value >= a.low * a.volume - 1e7).all()
    assert (a.trading_value <= a.high * a.volume + 1e7).all()


def test_information_sets():
    variants = models.variants(cfg("full"))
    assert variants["global"] == features.STOCK
    assert variants["raw"] == features.STOCK + features.STATE
    assert variants["soft"] == features.STOCK + [f"gmm3_p{i}" for i in range(3)]
    assert variants["raw_soft"] == variants["soft"] + features.STATE
    p = read("predictions")
    base = p[p.model.eq("global")][KEY + ["target_return", "label_end_date"]].reset_index(drop=True)
    for name in ["raw", "soft", "raw_soft", "momentum"]:
        pd.testing.assert_frame_equal(base, p[p.model.eq(name)][base.columns].reset_index(drop=True))


def test_execution_stress():
    trades = pd.read_parquet(OUT / "stress/momentum_trades.parquet")
    assert (trades.loc[~trades.filled, "traded"] == 0).all()
    assert trades.loc[~trades.filled, "ticker"].tolist() == ["ROS"]


def test_publication():
    root = Path("report")
    published = json.loads((root / "publication.json").read_text())
    assert all(sha(k) == v for k, v in published["files"].items())
    assert published["data"] == data.check_gate()
    table = pd.read_csv(root / "tables/comparison.csv").set_index("model")
    p = read("portfolio_returns")
    ic = pd.read_csv(OUT / "ic.csv")
    for label, name in zip(
        ["M0", "M1", "M2", "M3", "Momentum"], ["global", "raw", "soft", "raw_soft", "momentum"]
    ):
        r = p[p.strategy.eq(name) & p.bps.eq(20)].return_net
        assert table.loc[label, "sharpe"] == pytest.approx(np.sqrt(252) * r.mean() / r.std())
        assert table.loc[label, "ic"] == pytest.approx(ic.loc[ic.model.eq(name), "ic"].mean())
    assert {x.stem for x in (root / "figures").glob("*.pdf")} == {
        x.stem for x in (root / "figures").glob("*.png")
    }


def test_prior_regime_scaler():
    m = pd.read_parquet(PROC / "market_features.parquet").iloc[80:]
    for y in range(2019, 2025):
        imp, sc, _, _, limit = joblib.load(OUT / f"regime_gmm3_{y}.joblib")
        prior = m[m.date.dt.year < y]
        assert limit == prior.date.max()
        assert sc.n_samples_seen_ == len(prior)
        np.testing.assert_allclose(sc.mean_, imp.transform(prior[features.STATE]).mean(axis=0))


def test_extra_future_after_cutoff(panel):
    end = pd.Timestamp("2022-12-30")
    a = features.stock_features(panel[panel.date <= end])
    b = features.stock_features(panel)
    pd.testing.assert_frame_equal(a, b[b.date <= end], check_exact=True)


def test_canonical_publication():
    root = Path("report")
    files = json.loads((root / "publication.json").read_text())["files"]
    assert {
        "report/main.tex",
        "report/report.pdf",
        "report/references.bib",
        "slides/main.tex",
        "slides/presentation.pdf",
    } <= files.keys()
    for name in (
        "sample",
        "coverage",
        "states",
        "wealth",
        "shap",
        "intervals",
        "costs",
        "feature_sets",
    ):
        for ext in ("png", "pdf"):
            assert f"report/figures/{name}.{ext}" in files
        assert "{" + name + "}" in (root / "main.tex").read_text()
        assert "{" + name + "}" in Path("slides/main.tex").read_text()
    for name in ("scores", "states", "controls", "variants", "alternatives", "years", "feature_sets"):
        assert f"report/tables/{name}.tex" in files
    for name in ("report/report.pdf", "slides/presentation.pdf"):
        assert Path(name).read_bytes().startswith(b"%PDF-")


def test_archived_run_is_protected(tmp_path):

    for name in (
        "final-core",
        "replay-full",
        "field-expanded",
        "clean-smoke",
        "available",
        "available-v2",
    ):
        out = tmp_path / name
        out.mkdir()
        with pytest.raises(FileExistsError):
            run("run-robustness", {}, out, refit=True)
