"""Read-only checks against trusted private artifacts. Run from the repository root."""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import multivariate_normal
from xgboost import DMatrix

FINAL = Path("docs/audit/final")
BASE = Path("outputs/replay-full")
KEY = ["date", "ticker"]
PX = pd.read_parquet("data/processed/stock_daily_core_clean.parquet")
M = pd.read_parquet("data/processed/market_features.parquet").set_index("date")
C = PX.pivot(index="date", columns="ticker", values="adj_close")


def check(a, b, tol=1e-9):
    np.testing.assert_allclose(a, b, rtol=0, atol=tol)


def orders():
    # Solve the single post-fee wealth equation independently by bracketed root finding.
    t = pd.read_parquet(BASE / "trades.parquet")
    w = pd.read_parquet(BASE / "target_weights.parquet")
    q = t.merge(w, validate="1:1", on=["ticker", "execution_date", "signal_date", "strategy", "bps"])
    assert len(t) == len(q) and q.filled.all()
    paths = pd.read_parquet(BASE / "portfolio_returns.parquet").set_index(["strategy", "bps", "date"])
    p = pd.read_parquet(BASE / "predictions.parquet")
    ret = C.pct_change(fill_method=None)
    count = 0
    for (name, bps, date), g in q.groupby(["strategy", "bps", "execution_date"]):
        before = paths.loc[(name, bps, date), "pretrade"]
        held = g.pretrade_value.to_numpy()
        target = g.target_weight.to_numpy()
        root = brentq(
            lambda v, bps=bps, target=target, held=held, before=before: (
                v + bps * abs(v * target - held).sum() / 10000 - before
            ),
            0,
            before,
        )
        check(root * target, g.posttrade_value)
        if bps != 20 or name not in [
            "soft",
            "soft_inverse",
            "soft_minvar",
            "soft_exposure",
            "soft_10",
            "soft_20pct",
            "soft_weekly",
            "universe",
        ]:
            continue
        day = g.signal_date.iloc[0]
        model = "global" if name == "universe" else "soft"
        a = p[(p.date == day) & (p.model == model)].sort_values("rank")
        assert (a.weekly if name.endswith("weekly") else a.monthly).all()
        k = {"soft_10": 10, "soft_20pct": int(np.ceil(0.2 * len(a))), "universe": len(a)}.get(name, 5)
        names = a.ticker.iloc[:k]
        weights = g.set_index("ticker").target_weight.reindex(names, fill_value=0).to_numpy()
        exposure = [0.4, 0.7, 1][int(a.state.iloc[0])] if name.endswith("exposure") else 1.0
        check(weights.sum(), exposure)
        hist = ret.loc[:day, names].tail(60).dropna()
        if name.endswith("inverse"):
            inv = 1 / hist.tail(20).std().clip(lower=0.0001)
            check(weights, inv / inv.sum())
        elif name.endswith("minvar"):
            assert min(weights) >= 0 and max(weights) <= 0.400001
            cov = np.cov(hist.T) * 10000
            cov = 0.9 * cov + np.diag(0.1 * cov.diagonal() + 0.001)
            # Upper bound on suboptimality for this convex quadratic via a linear oracle.
            gradient = 2 * cov @ weights
            best = gradient.argsort()[:3]
            gap = gradient @ weights - gradient[best] @ [0.4, 0.4, 0.2]
            assert gap < 0.01, gap
        else:
            check(weights, np.full(k, exposure / k))
        count += 1
    print("Post-cost targets", len(t), "trade rows, selection and weighting checks", count)


def register():
    models = pd.read_csv(FINAL / "MODEL_FEATURE_USAGE_MATRIX.csv")
    for source, rows in models.groupby("predictions"):
        scores = pd.read_parquet(source).query("monthly")
        for row in rows.itertuples():
            a = scores[scores.model == row.experiment_id.split("/")[-1]].copy()
            g = a.groupby("date")
            assert a["rank"].equals(g.score.rank(method="first", ascending=False))
            ranks = g[["score", "target_return"]].rank()
            ic = ranks.groupby(a.date).apply(lambda s: s.score.corr(s.target_return))
            valid = g.target_return.count()
            top = a["rank"] <= 5
            hit = g.target_return.rank(ascending=False) <= np.ceil(
                0.3 * g.target_return.transform("count")
            )
            check(
                [ic.mean(), ic.count(), valid.sum(), hit[top & a.target_return.notna()].mean()],
                [row.ic, row.dates, row.n, row.precision5],
            )
    print("Rank, IC, labels, precision", len(models))
    paths = pd.read_csv(FINAL / "PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv")
    for source, rows in paths.groupby("artifact"):
        daily = pd.read_parquet(source)
        trades = pd.read_parquet(Path(source).with_name("trades.parquet"))
        for row in rows.itertuples():
            d = daily[(daily.strategy == row.strategy) & (daily.bps == row.bps)].set_index("date")
            assert d.index.equals(C.index[-978:])
            if row.strategy in ("vn30", "vnindex"):
                index = M.loc[d.index, row.strategy]
                nav = index / index.iloc[0]
            else:
                t = trades[(trades.strategy == row.strategy) & (trades.bps == row.bps)]
                assert (
                    C.index.get_indexer(t.execution_date) - C.index.get_indexer(t.signal_date) == 1
                ).all()
                flow = (
                    t.pivot(index="execution_date", columns="ticker", values="traded")
                    .reindex(d.index)
                    .fillna(0)
                )
                marks = C.ffill().loc[d.index, flow.columns]
                fees = flow.abs().sum(axis=1) * row.bps / 10000
                shares = flow.div(marks).fillna(0).cumsum()
                cash = 1 - (flow.sum(axis=1) + fees).cumsum()
                nav = shares.mul(marks).sum(axis=1) + cash
                check(cash, d.cash)
                check(fees, d.cost)
                check(flow.abs().sum(axis=1) / (nav + fees), d.turnover)
            check(nav, d.nav)
            r = nav / nav.shift(fill_value=1) - 1
            check(r, d.return_net)
            check(
                [
                    nav.iloc[-1],
                    nav.iloc[-1] ** (252 / len(r)) - 1,
                    r.std() * np.sqrt(252),
                    r.mean() / r.std() * np.sqrt(252),
                    (nav / nav.cummax().clip(lower=1) - 1).min(),
                    252 * d.turnover.mean(),
                ],
                [row.terminal, row.cagr, row.vol, row.sharpe, row.drawdown, row.annual_turnover],
            )
    print("Independent share and cash ledgers or benchmark rebases", len(paths))


def timing():
    members = pd.read_csv("config/membership.csv", parse_dates=["effective_from"]).set_index(
        "effective_from"
    )
    roster = members.tickers.reindex(C.index, method="ffill")
    eligible = PX.pivot(index="date", columns="ticker", values="eligible")
    active = PX.pivot(index="date", columns="ticker", values="tradable")
    valid = active.rolling(60).min().eq(1) & C.pct_change(fill_method=None).abs().gt(0.1).rolling(
        252, min_periods=1
    ).max().eq(0)
    for name in C:
        mask = roster.str.split().map(lambda names, name=name: name in names)
        assert eligible[name].equals(mask & valid[name])
    for h in [5, 20]:
        y = pd.read_parquet(BASE / f"targets{h}.parquet").set_index(KEY)
        end = C.where(active).shift(-h - 1)
        expected = (end / C.where(active).shift(-1) - 1).stack(future_stack=True)
        check(expected.reindex(y.index), y.target_return)
        assert (
            y.feature_available_at.dt.hour.eq(17).all()
            and str(y.feature_available_at.dt.tz) == "Asia/Ho_Chi_Minh"
        )
    assert all((M[col].isna() | (M[col] < M.index)).all() for col in M.filter(regex="_obs$"))
    states = pd.read_parquet(BASE / "regimes.parquet")
    for fam in ["gmm3", "hmm3"]:
        for year in range(2019, 2025):
            im, sc, model, order, cut = joblib.load(BASE / f"regime_{fam}_{year}.joblib")
            prior = M.iloc[80:].loc[: str(year - 1), im.feature_names_in_]
            assert cut == prior.index[-1]
            check(im.statistics_, prior.median())
            check(sc.mean_, prior.fillna(prior.median()).mean())
            z = M.iloc[80:].loc[: str(year), im.feature_names_in_].fillna(prior.median())
            x = (z.to_numpy() - sc.mean_) / sc.scale_
            prob = np.array(
                [
                    multivariate_normal.pdf(x, mean=u, cov=v)
                    for u, v in zip(
                        model.means_, model.covars_ if fam == "hmm3" else model.covariances_
                    )
                ]
            ).T
            if fam == "hmm3":
                q = model.startprob_.copy()
                for p in prob:
                    p *= q
                    p /= p.sum()
                    q = p @ model.transmat_
            else:
                prob *= model.weights_
                prob /= prob.sum(axis=1)[:, None]
            obs = states[(states.family == fam) & (states.date.dt.year == year)]
            check(prob[len(prior) :, order], obs[["p0", "p1", "p2"]])
    print("Rolling eligibility, both targets, timestamps, 12 annual state filters verified")


def evidence():
    keys = pd.read_parquet(BASE / "design.parquet").set_index(KEY)
    scores = pd.read_parquet(BASE / "predictions.parquet").query("monthly and model=='soft'")
    pairs = scores.dropna(subset="target_return").drop_duplicates("date").sort_values("date")
    assert (pairs.label_end_date > pairs.execution_date.shift(-1)).sum() == 8
    first = PX[PX.index_member].groupby("ticker").date.min()
    alt = pd.read_parquet("outputs/available-v2/predictions.parquet").query(
        "monthly and model=='soft'"
    )
    assert len(alt) == 2077 and (alt.date < alt.ticker.map(first)).sum() == 84
    kdc = pd.read_parquet("data/recovery/field/additional_daily.parquet").set_index(KEY)
    overlap = kdc.index.intersection(keys.index)
    assert len(overlap) == 23 and overlap.get_level_values("date").year.max() == 2019
    # Match published source pointers to the private calculations. Raw share counts and
    # statement cells stay private. Recheck capitalization and next-session timing.
    points = pd.read_parquet("data/recovery/field/indications.parquet")
    reg = pd.read_csv("qc/valuation_points.csv", parse_dates=["date"])
    shares = pd.read_parquet("data/processed/shares_outstanding_history.parquet").set_index(
        "document_hash"
    )
    price = PX[PX.ticker == "FPT"].set_index("date").close
    assert len(points) == 4 and not points.strict.any()
    for r in points.itertuples():
        assert M.index[M.index > r.announcement][0] == r.date > r.interim_date > r.annual_date
        entry = reg[reg.date == r.date].iloc[0]
        for col in ("annual_hash", "interim_hash", "voting_hash"):
            assert entry[col] == getattr(r, col)
        if r.voting_hash in shares.index:
            count = shares.loc[r.voting_hash, "shares_outstanding"]
            if pd.notna(count):
                check(r.market_cap, price[r.date] * count)
    print("Overlap, retrospective selection, KDC and four valuation dates checked")


def controls():
    fund = Path("data/recovery/field")
    for file in ["daily", "additional_daily"]:
        d = pd.read_parquet(fund / (file + ".parquet"))
        assert (d.publication_date < d.available_from).all() and (d.available_from <= d.date).all()
        assert (d.date - d.period_end).dt.days.max() <= 185
        check(np.log(d.total_assets), d.log_assets)
        check(d.total_liabilities / d.total_assets, d.leverage)
    for tag, path in [
        ("original", Path("outputs/adversarial")),
        ("expanded", Path("outputs/field-expanded")),
    ]:
        design = pd.read_parquet(path / "design.parquet").set_index(KEY)
        y = pd.read_parquet(path / "targets20.parquet").set_index(KEY)
        pred = pd.read_parquet(path / "predictions.parquet")
        used = pd.read_csv(FINAL / f"{tag}_usage.csv")
        pred = pred.set_index(KEY)
        scores = [pred[pred.model == "F" + n + "_soft"] for n in "134"]
        for s in scores[1:]:
            pd.testing.assert_frame_equal(
                scores[0][["year", "target_return", "monthly"]],
                s[["year", "target_return", "monthly"]],
            )
        splits = []
        for year, g in scores[0].groupby("year"):
            cols, b = joblib.load(path / f"F1_soft_{year}.joblib")
            flags, b4 = joblib.load(path / f"F4_soft_{year}.joblib")
            pipe = b["global"]
            assert cols[:-2] == flags[:-2] and pipe[-1].get_params()["random_state"] == 42
            assert pipe[-1].get_xgb_params() == b4["global"][-1].get_xgb_params()
            values = design[cols[-2:]]
            check(values.isna().astype(int), design[flags[-2:]])
            train = design.join(y[["label_end_date", "target_return"]]).query(
                "target_return==target_return and label_end_date.dt.year < @year"
            )[cols]
            med = train.median().fillna(0)
            check(pipe[0].statistics_, med)
            check(pipe[1].mean_, train.fillna(med).mean())
            x = (design.loc[g.index, cols].fillna(med) - pipe[1].mean_) / pipe[1].scale_
            booster = pipe[-1].get_booster()
            attr = booster.predict(DMatrix(x.to_numpy()), pred_contribs=True)
            check(attr.sum(axis=1), g.score, 1e-6)
            nodes = booster.trees_to_dataframe().Feature
            n = 0
            for j in [-2, -1]:
                u = used.query("family=='soft' and control=='F1' and year==@year")
                u = u[u.feature == cols[j]].iloc[0]
                count = (nodes == "f" + str(len(cols) + j)).sum()
                assert count == u.splits
                check(abs(attr[:, j - 1]).mean(), u.mean_abs_shap, 1e-7)
                n += count
            splits.append(int(n))
        print(tag, "annual M2 splits", splits)
    d = pd.read_parquet(path / "portfolio_returns.parquet")
    nav = d[d.bps.eq(20)].pivot(index="date", columns="strategy", values="nav")[
        ["F1_soft", "F4_soft"]
    ]
    r = (nav / nav.shift(fill_value=1) - 1).to_numpy()
    starts = np.random.default_rng(42).integers(978, size=(2000, 16))
    draw = r[((starts[:, :, None] + np.arange(63)) % 978).reshape(2000, -1)[:, :978]]
    sr = draw.mean(axis=1) / draw.std(axis=1, ddof=1) * np.sqrt(252)
    point = r.mean(axis=0) / r.std(axis=0, ddof=1) * np.sqrt(252)
    bounds = np.quantile(sr[:, 0] - sr[:, 1], [0.025, 0.975])
    ref = (
        pd.read_csv(FINAL / "expanded_effects.csv").query("family=='soft' and control=='F4'").iloc[0]
    )
    check([point[0] - point[1], *bounds], [ref.delta_sr, ref.low_sr, ref.high_sr])
    print("Values and flags SR", point, "delta", point[0] - point[1], "interval", bounds)


if __name__ == "__main__":
    timing()
    evidence()
    controls()
    register()
    orders()
