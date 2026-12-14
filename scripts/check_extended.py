"""Validate the supplement directly against dated inputs, ledger NAV and prediction ranks."""

from pathlib import Path
import json
import subprocess
import hashlib
import pandas as pd
import numpy as np

ROOT = Path("outputs/extended-v11")
DOC = Path("docs/audit")


def verify_code(code):
    """Check archived publishing and verification sources at their original commit after consolidation."""
    checkpoint = "101cba6aac3c7e04f0ef97c5ab828fd360e953d4"
    historical = {
        f"src/vnresearch/{name}.py"
        for name in ["__main__", "report", "figures", "manuscript", "verify"]
    }
    for name, expected in code.items():
        path = Path(name)
        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected:
            continue
        if name not in historical:
            raise ValueError(f"Experiment code mismatch: {name}")
        original = subprocess.check_output(["git", "show", f"{checkpoint}:{name}"])
        if hashlib.sha256(original).hexdigest() != expected:
            raise ValueError(f"Historical source mismatch: {name}")


def verify_features():
    meta = json.loads((ROOT / "manifest.json").read_text())
    verify_code(meta["code"])
    x = pd.read_parquet(ROOT / "panel.parquet").drop_duplicates("date").set_index("date")
    for series, file, col, lag in [
        ("vxx", "03_index_global/vxx", "close", 1),
        ("dji", "03_index_global/dji", "close", 1),
        ("gold", "04_commodity/xauusd", "close", 2),
        ("futures", "02_index_vn/vn30f1m_raw", "volume", 1),
    ]:
        z = pd.read_parquet("quant_research_data/" + file + ".parquet").set_index("datetime")[col]
        z = z[z.index.weekday < 5]
        t = x.index - pd.Timedelta(days=lag)
        w = z.reindex(t, method="ffill", tolerance=pd.Timedelta(days=6)).set_axis(x.index)
        if series == "futures":
            check = w.rolling(20).apply(lambda a: (a[-1] - np.mean(a)) / np.std(a, ddof=1), raw=True)
            name = "futures_volume_z"
        else:
            check = w / w.shift() - 1
            name = series + "_change"
        np.testing.assert_allclose(check, x[name], atol=1e-9)
        print(name, check.count(), "non-null values matched")
    f = pd.read_parquet("data/processed/foreign_flow.parquet").set_index("date")
    ratio = (f.KLMua - f.KLBan) / (f.KLMua + f.KLBan)
    observed = ratio.shift().where(x.index.to_series().diff().dt.days <= 5)
    np.testing.assert_allclose(x.net_volume_ratio, observed, atol=1e-12)
    print("net_volume_ratio", observed.count(), "non-null values matched")
    design = pd.read_parquet(ROOT / "design.parquet")
    for fam, t in pd.read_parquet(ROOT / "expanded/regimes.parquet").groupby("family"):
        for c in ["p0", "p1", "p2"]:
            np.testing.assert_allclose(
                design["expanded_" + fam + "_" + c], design.date.map(t.set_index("date")[c])
            )
    for c in meta["inputs"]:
        np.testing.assert_allclose(design[c], design.date.map(x[c]))
    print("All expanded controls and probabilities match design")


def bootstrap(series, block):
    n = len(series)
    windows = np.lib.stride_tricks.sliding_window_view(np.tile(np.arange(n), 2), block)[:n]
    draws = np.random.default_rng(42).choice(n, (2000, int(np.ceil(n / block))))
    y = series.to_numpy()[windows[draws].reshape(2000, -1)[:, :n]]
    if block == 3:
        return y.mean(axis=1)
    return np.sqrt(252) * y.mean(axis=1) / y.std(axis=1, ddof=1)


def verify_intervals():
    rows = pd.read_csv(DOC / "EXTENDED_CONTRASTS.csv")
    scores = {}
    sharpe = {}
    for folder in [ROOT, Path("outputs/replay-full")]:
        p = pd.read_parquet(folder / "predictions.parquet")
        paths = pd.read_parquet(folder / "portfolio_nav.parquet")
        for name, g in p[p.monthly & p.target_return.notna()].groupby("model"):
            if name not in set(rows.model) | set(rows.comparator):
                continue
            rho = g.groupby("date").apply(
                lambda z: z.score.rank().corr(z.target_return.rank()), include_groups=False
            )
            nav = paths[(paths.strategy == name) & (paths.bps == 20)].nav
            daily = nav / nav.shift(fill_value=1) - 1
            scores[name] = bootstrap(rho, 3)
            sharpe[name] = bootstrap(daily, 63)
    for r in rows.itertuples():
        for values, limits in [
            (scores, [r.low_ic, r.high_ic]),
            (sharpe, [r.low_sharpe, r.high_sharpe]),
        ]:
            np.testing.assert_allclose(
                np.percentile(values[r.model] - values[r.comparator], [2.5, 97.5]),
                limits,
                atol=1e-10,
                rtol=0,
            )
    print(len(rows), "paired comparisons independently reproduced from monthly ranks and daily NAV")


if __name__ == "__main__":
    verify_features()
    verify_intervals()
