"""Reconstruct matched outcomes from held-out scores, trading records and wealth."""

import joblib
import numpy as np
import pandas as pd
from xgboost import DMatrix

from scripts.check_extended import bootstrap
from scripts.hien_data import BASE, CFG, FIN, KEY, NEW, RES, require
from scripts.hien_fit import ASIA, EXT, FROZEN, FULL, POOL
from src.vnresearch.models import split
from src.vnresearch.utilization import STATE, STOCK, P


def statistics(ic, d):
    returns = d.return_net
    wealth = (1 + returns).cumprod()
    return dict(
        months=len(ic),
        sessions=len(d),
        rank_ic=ic.mean(),
        ic_sd=ic.std(),
        positive_ic=(ic > 0).mean(),
        cumulative=wealth.iloc[-1] - 1,
        cagr=wealth.iloc[-1] ** (252 / len(returns)) - 1,
        volatility=returns.std() * np.sqrt(252),
        sharpe=returns.mean() / returns.std() * np.sqrt(252),
        drawdown=(wealth / wealth.cummax().clip(lower=1) - 1).min(),
        annual_turnover=252 * d.turnover.mean(),
        fees=d.cost.sum(),
        fee_fraction=(d.cost / d.pretrade).sum(),
    )


def paths(folder, model):
    pred = pd.read_parquet(
        folder / "predictions.parquet", filters=[("model", "=", model), ("monthly", "=", True)]
    ).sort_values(KEY)
    p = pred.dropna(subset=["target_return"])
    ic = p.groupby("date").apply(
        lambda g: g.score.rank().corr(g.target_return.rank()), include_groups=False
    )
    daily = (
        pd.read_parquet(
            folder / "portfolio_returns.parquet", filters=[("strategy", "=", model), ("bps", "=", 20)]
        )
        .set_index("date")
        .sort_index()
    )
    require(
        len(ic) == 47
        and len(pred) == 1431
        and len(p) == 1401
        and len(daily) == 978
        and daily.index.is_unique,
        "invalid denominators",
    )
    np.testing.assert_allclose(
        daily.nav / daily.nav.shift(fill_value=1) - 1, daily.return_net, atol=1e-12
    )
    np.testing.assert_allclose(daily.cost, daily.pretrade * daily.turnover * 0.002, atol=1e-12)
    metrics = statistics(ic, daily)
    check = pd.read_csv(folder / "performance.csv").query("strategy==@model and bps==20").iloc[0]
    for key in ["cagr", "annual_turnover", "drawdown", "sharpe"]:
        np.testing.assert_allclose(check[key], metrics[key], atol=1e-10)
    np.testing.assert_allclose(check.vol, metrics["volatility"])
    original = (
        pd.read_csv(folder / "ic.csv", parse_dates=["date"]).query("model==@model").set_index("date")
    )
    np.testing.assert_allclose(ic, original.loc[ic.index].ic, atol=1e-10)
    return pred, ic, daily, metrics


def describe(name):
    if name in NEW:
        return "regional"
    if name in FIN:
        return "balances"
    if name.startswith("absent"):
        return "missingness"
    if name in STOCK:
        return "stock"
    if name in P:
        return "state probabilities"
    if name in STATE:
        return "domestic market"
    return "other market"


def explain(folder, name):
    a = pd.read_parquet(folder / "design.parquet")
    p = (
        pd.read_parquet(folder / "predictions.parquet")
        .query("model==@name and monthly")
        .set_index(KEY)
    )
    z = a.merge(pd.read_parquet(folder / "targets20.parquet"), on=KEY, validate="1:1")
    parts = []
    for year in range(2021, 2025):
        cols, bundle = joblib.load(folder / f"{name}_{year}.joblib")
        pipe = bundle["global"]
        train = z[split(z, pd.Timestamp(year, 1, 1))]
        require(train.label_end_date.max() < pd.Timestamp(year, 1, 1), "purge failure")
        med = train[cols].median().fillna(0)
        np.testing.assert_allclose(med, pipe[0].statistics_, atol=1e-10)
        np.testing.assert_allclose(train[cols].fillna(med).mean(), pipe[1].mean_, atol=1e-10)
        test = a[a.date.dt.year.eq(year) & a.monthly].set_index(KEY)
        booster = pipe[-1].get_booster()
        arr = booster.predict(DMatrix(pipe[:-1].transform(test[cols])), pred_contribs=True)
        np.testing.assert_allclose(arr.sum(axis=1), p.loc[test.index].score, atol=1e-6)
        raw = pd.DataFrame(arr[:, :-1], index=test.index, columns=cols)
        centered = raw - raw.groupby(level="date").transform("mean")
        counts = booster.trees_to_dataframe().Feature.value_counts()
        for state in ["all", 0, 1, 2]:
            ix = test.index if state == "all" else test[test.state == state].index
            if ix.empty:
                continue
            for i, c in enumerate(cols):
                parts.append(
                    dict(
                        model=name,
                        year=year,
                        state=state,
                        feature=c,
                        group=describe(c),
                        n=len(ix),
                        splits=counts.get(f"f{i}", 0) if state == "all" else np.nan,
                        mean_abs=raw.loc[ix, c].abs().mean(),
                        centered=centered.loc[ix, c].abs().mean(),
                    )
                )
    return parts


def analyze():
    RES.mkdir(parents=True, exist_ok=True)
    sources = {
        FULL: ["global", "soft", "raw", "raw_soft", "momentum"],
        EXT: ["all_global", "all_soft", "all_gmm3", "all_hmm3"],
        ASIA: ["asia_global", "asia_soft", "F2_global", "F2_soft"],
        POOL: ["F1_global", "F1_soft", "F3_global", "F3_soft", "F4_global", "F4_soft"],
    }
    results = {}
    summary = []
    states = []
    explanations = []
    comparisons = []
    for folder, names in sources.items():
        for name in names:
            p, ic, d, m = results[name] = paths(folder, name)
            ref = results["global"]
            pd.testing.assert_frame_equal(
                p.set_index(KEY)[["target_return", "state"]],
                ref[0].set_index(KEY)[["target_return", "state"]],
                check_exact=True,
            )
            require(ic.index.equals(ref[1].index) and d.index.equals(ref[2].index), "unmatched dates")
            summary.append(dict(model=name, **m))
            for key in ["state", "year"]:
                signal = p.groupby("date")[key].first()
                for value, sub in d.groupby(key):
                    rho = ic[signal.loc[ic.index] == value]
                    states.append(dict(model=name, group=key, level=value, **statistics(rho, sub)))
            if name in [
                "global",
                "soft",
                "asia_global",
                "asia_soft",
                "F1_soft",
                "F4_soft",
                "F1_global",
                "F4_global",
            ]:
                explanations.extend(explain(folder, name))
            if folder in (FULL, EXT) or name.startswith("asia_"):
                previous = name.replace("asia_", "all_")
                before = paths(FROZEN if folder == FULL else BASE, previous)[3]
                for metric, after in m.items():
                    delta = after - before[metric]
                    if previous == name:
                        require(abs(delta) < 1e-10, "unexpected baseline change")
                    comparisons.append(
                        dict(
                            baseline_model=previous,
                            updated_model=name,
                            metric=metric,
                            baseline=before[metric],
                            updated=after,
                            difference=delta,
                            interpretation="same inputs, matched replay"
                            if previous == name
                            else "six additional regional returns, paired exploratory contrast",
                        )
                    )
    # Aggregate paths preserve pairing for a public statistical replay.
    pd.DataFrame({name: r[1] for name, r in results.items()}).to_csv(RES / "monthly_ic.csv")
    pd.DataFrame({name: r[2].nav for name, r in results.items()}).to_csv(RES / "wealth.csv")
    pairs = []
    draws = {}
    for left, right in CFG["comparisons"]:
        for metric, length in [("rank_ic", 3), ("sharpe", 63)]:
            for k in [left, right]:
                if (k, metric) not in draws:
                    draws[k, metric] = bootstrap(
                        results[k][1] if length == 3 else results[k][2].return_net, length
                    )
            lo, hi = np.quantile(draws[left, metric] - draws[right, metric], [0.025, 0.975])
            pairs.append(
                dict(
                    left=left,
                    right=right,
                    metric=metric,
                    delta=results[left][3][metric] - results[right][3][metric],
                    low=lo,
                    high=hi,
                    block=length,
                )
            )
    for name, df in [
        ("metrics", summary),
        ("conditional", states),
        ("matched_versions", comparisons),
        ("attribution", explanations),
        ("paired", pairs),
    ]:
        pd.DataFrame(df).to_csv(RES / (name + ".csv"), index=False)
    print(pd.DataFrame(summary)[["model", "rank_ic", "sharpe"]].to_string(index=False))
    print(pd.DataFrame(pairs).to_string(index=False))


if __name__ == "__main__":
    analyze()
