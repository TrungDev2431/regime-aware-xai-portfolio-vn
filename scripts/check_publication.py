"""Audit the five published comparisons with an independent run and only NumPy/Pandas."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


def verify(out):
    root = Path("reports/full")
    record = json.loads((root / "publication.json").read_text())
    run = json.loads((out / "run.json").read_text())
    assert (
        run["manifest"]
        == record["data"]
        == hashlib.sha256(Path("qc/DATA_v1.0.json").read_bytes()).hexdigest()
    )
    for f, h in {**record["files"], **run["artifacts"]}.items():
        assert hashlib.sha256(Path(f).read_bytes()).hexdigest() == h, f
    print("Verified", len(record["files"]), "products against publication hashes")

    def table(name):
        return pd.read_csv(root / "tables" / (name + ".csv"))

    def load(name):
        return pd.read_parquet(out / (name + ".parquet"))

    names = ["global", "raw", "soft", "raw_soft", "momentum"]
    scores = load("predictions")
    monthly = scores[scores.monthly & scores.model.isin(names)].dropna(subset="target_return")
    # Average ranks retain all ties, including those in realized returns.
    groups = monthly.groupby(["model", "date"])
    rho = groups.apply(
        lambda d: d.score.rank().corr(d.target_return.rank()), include_groups=False
    ).unstack(0)
    path = load("portfolio_nav")
    nav = path[path.strategy.isin(names) & path.bps.eq(20)].pivot(
        index="date", columns="strategy", values="nav"
    )
    net = nav.pct_change(fill_method=None)
    net.iloc[0] = nav.iloc[0] - 1
    assert len(rho) == 47 and len(nav) == 978 and not net.isna().any().any()
    published = table("comparison").set_index("model")

    def check(a, b):
        np.testing.assert_allclose(a, b, atol=1e-10, rtol=0)

    for k, label in zip(names, ["M0", "M1", "M2", "M3", "Momentum"]):
        row = published.loc[label]
        check(rho[k], table("monthly_ic")[k])
        check(rho[k].mean(), row.ic)
        check(nav[k].iloc[-1] ** (252 / len(net)) - 1, row.cagr)
        check((nav[k] / nav[k].cummax().clip(lower=1) - 1).min(), row.drawdown)
        check(net[k].mean() * np.sqrt(252) / net[k].std(), row.sharpe)
        print(label, "Rank IC", row.ic, "Sharpe", row.sharpe)
    # Independent block construction via circular sliding windows of positions.
    for r in table("paired").itertuples():
        data = rho if r.metric == "ic" else net
        n = len(data)
        assert r.n == n
        seq = np.arange(n)
        windows = np.lib.stride_tricks.sliding_window_view(np.r_[seq, seq[: r.block - 1]], r.block)
        rng = np.random.default_rng(run["config"]["seed"])
        starts = rng.choice(n, (2000, int(np.ceil(n / r.block))))
        ix = windows[starts].reshape(2000, -1)[:, :n]

        def statistic(name, data=data, ix=ix, metric=r.metric):
            x = data[name].to_numpy()[ix]
            if metric == "ic":
                return x.mean(axis=1)
            return np.sqrt(252) * x.mean(axis=1) / x.std(axis=1, ddof=1)

        check(np.percentile(statistic(r.left) - statistic(r.right), [2.5, 97.5]), [r.low, r.high])
        rows = (
            table("comparison")
            .set_index("model")
            .rename(index=dict(zip(["M0", "M1", "M2", "M3", "Momentum"], names)))
        )
        check(rows.loc[r.left, r.metric] - rows.loc[r.right, r.metric], r.delta)
    print("PASS", len(table("paired")), "paired contrasts including both interval endpoints")
    ref = Path(record["source"])
    for name in [
        "folds.csv",
        "regime_diagnostics.csv",
        "performance_year.csv",
        "performance_state.csv",
        "importance_year.csv",
        "importance_state.csv",
    ]:

        def stable(folder, name=name):
            return pd.read_csv(folder / name).drop(columns=["seconds"], errors="ignore")

        pd.testing.assert_frame_equal(stable(ref), stable(out), check_exact=True)
        print(name, "EXACT excluding runtimes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path, nargs="?", default=Path("outputs/replay-full"))
    verify(parser.parse_args().run)
