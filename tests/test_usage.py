from pathlib import Path
import json
import numpy as np
import pandas as pd

from src.vnresearch.utilization import augment, SPECS, MACRO
from src.vnresearch.audit import sha

DOC = Path("docs/audit")


def test_contributor_coverage():
    sources = pd.read_csv(DOC / "DATASET_UTILIZATION_MATRIX.csv")
    inv = json.loads(Path("qc/DATA_v1.0.json").read_text())
    files = sources[sources.imported]
    assert len(files) == len(inv["inputs"]) == 936
    assert dict(zip(files.local_path, files.sha256)) == inv["inputs"]
    assert sources.loc[~sources.training, "exclusion"].notna().all()
    assert not sources.loc[sources.branch.isin(["qc", "hien"]), "training"].any()
    tr = sources[sources.branch.eq("Trung") & sources.dataset.str.endswith("_prices")]
    assert (len(tr), tr.panel.sum(), tr.training.sum(), tr.oos.sum()) == (53, 50, 48, 38)
    assert not sources.loc[sources.status == "BLOCKED", ["training", "oos", "panel"]].any().any()


def test_protocol_and_families():
    meta = json.loads(Path("qc/DATA_v1.1.json").read_text())
    assert meta["parent"] == sha("qc/DATA_v1.0.json")
    assert meta["inputs"] == MACRO and meta["specs"] == SPECS
    models = pd.read_csv(DOC / "MODEL_FEATURE_USAGE_MATRIX.csv").set_index("experiment_id")
    paths = pd.read_csv(DOC / "PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv", keep_default_na=False)
    assert models.index.is_unique and len(models) == 43
    assert paths.id.is_unique and len(paths) == 93
    assert set(paths.source_model) - {"none"} == set(models.index)
    for name, cols in SPECS.items():
        assert models.loc[name, "features"].split() == cols
        assert models.loc[name, "securities"] == 38
        assert models.loc[name, "n"] == 1401
        assert models.loc[name, "train_windows"] == models.loc["global", "train_windows"]
        assert paths[paths.source_model == name].bps.tolist() == [20]


def test_new_proxy_clocks_and_causality(monkeypatch):
    import src.vnresearch.utilization as u

    m = pd.read_parquet("data/processed/market_features.parquet")
    cut = pd.Timestamp("2023-05-15")
    expected = augment(m)
    original = u.alpha

    def mutate(path):
        raw = original(path)
        raw.loc[raw.date >= cut, ["volume", "close"]] *= 10
        return raw

    monkeypatch.setattr(u, "alpha", mutate)
    changed = augment(m)
    pd.testing.assert_frame_equal(
        expected[expected.date <= cut], changed[changed.date <= cut], check_exact=True
    )
    assert not expected.vxx_input.equals(changed.vxx_input)
    assert (expected.date - expected.gold_obs).dropna().dt.days.min() >= 2
    assert (expected.date - expected.futures_obs).dropna().dt.days.min() >= 1


def test_contrast_effects():
    c = pd.read_csv(DOC / "EXTENDED_CONTRASTS.csv")
    m = pd.read_csv(DOC / "MODEL_FEATURE_USAGE_MATRIX.csv").set_index("experiment_id")
    paths = (
        pd.read_csv(DOC / "PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv")
        .query("bps==20")
        .set_index("strategy")
    )
    assert len(c) == 23
    for r in c.itertuples():
        assert (r.days, r.months) == (978, 47)
        np.testing.assert_allclose(r.delta_ic, m.ic[r.model] - m.ic[r.comparator], atol=1e-12)
        np.testing.assert_allclose(
            r.delta_sharpe, paths.sharpe[r.model] - paths.sharpe[r.comparator], atol=1e-12
        )
