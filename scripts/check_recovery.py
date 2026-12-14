"""Independent eligibility, score, lineage and paired effect checks."""

from scripts.available import OUT, BASE, KEY, PROC, QC, data, sha, dump, Path, pd, np, json
from scripts.disclosures import ROOT, read, index, Q
from scripts.recovered_models import OUT as FIN, EXT
from scripts.check_extended import bootstrap
from scipy.stats import spearmanr
import joblib

S = Path("docs/audit/recovered")
S.mkdir(exist_ok=True)
OLD = S.parent / "scope"
RUNS = {
    "available": OUT,
    "liquid20": OUT / "stress",
    "disclosure": FIN,
    "placebo": Path("outputs/placebo"),
}


def check_broad(path, floor):
    x = pd.read_parquet(path / "panel.parquet").sort_values(KEY)
    y = pd.read_parquet(path / "targets20.parquet")
    p = pd.read_parquet(path / "predictions.parquet")
    w = pd.read_parquet(path / "target_weights.parquet")
    for t, g in x.groupby("ticker"):
        ok = (g.tradable & (g.alpha_volume > 0)).astype(int)
        expected = (
            (ok.rolling(252).sum() >= 240)
            & (ok.rolling(60).sum() == 60)
            & (g.trading_value.rolling(20).median() >= floor)
            & (g.ret.abs().rolling(252, min_periods=1).max() <= 0.10)
            & g.ret.notna()
            & ~g.invalid_range
        )
        assert np.array_equal(expected.values, g.eligible.values), t
        mark = g.vendor_adj * g.correction.cumprod()
        np.testing.assert_allclose(mark, g.adj_close)
        np.testing.assert_allclose(mark / mark.shift() - 1, g.ret, equal_nan=True, atol=1e-12)
    if path == OUT:
        d = pd.read_parquet(path / "design.parquet")
        train = d[KEY].merge(y.dropna(subset=["target_return"])).query("label_end_date<'2024-01-01'")
        stages = x.groupby("ticker").agg(
            sector=("sector", "first"),
            vendor_sessions=("tradable", "sum"),
            alpha_sessions=("alpha_close", "count"),
            eligible=("eligible", "sum"),
            median_trading_value=("trading_value", "median"),
            first_mark=("date", "min"),
            flagged=("basis_event", "sum"),
        )
        stages["first_mark"] = x[x.tradable].groupby("ticker").date.min()
        stages["last_mark"] = x[x.tradable].groupby("ticker").date.max()
        stages["training"] = train.groupby("ticker").size()
        stages["test"] = p[p.model == "global"].groupby("ticker").size()
        stages["selected"] = (
            w[w.target_weight.gt(0) & w.strategy.isin(["soft", "global", "momentum"]) & w.bps.eq(20)]
            .groupby("ticker")
            .size()
        )
        stages.fillna(0).to_csv(QC / "available_stages.csv")
        x["outside"] = x.eligible & ~x.index_member
        x.groupby("date")[["eligible", "outside"]].sum().to_csv(QC / "available_daily.csv")
        print(stages[["eligible", "training", "test", "selected"]].gt(0).sum())
        print(
            "unverified holdings", pd.read_parquet(path / "holdings.parquet").tradable.eq(False).sum()
        )


def checks():
    check_broad(OUT, 5e9)
    check_broad(OUT / "stress", 20e9)
    hashset = index()
    for r in hashset.values():
        read(r)
    reg = pd.read_parquet(PROC / "financial_disclosure_registry.parquet")
    v = pd.read_parquet(PROC / "financial_statement_vintages.parquet")
    for h, n, value in [
        ("d71a15", 3, 176294073727869),
        ("eb1639", 8, 176243321739441),
        ("5425d8", 5, 60325276051932),
        ("5efbe8", 10, 60282827532899),
        ("493396", 3, 62077583284800),
        ("978652", 8, 62078341932140),
    ]:
        assert (
            len(
                v[
                    v.document_hash.str.startswith(h)
                    & v.page.eq(n)
                    & v.normalized_value.eq(value)
                    & v.financial_field.eq("total_assets")
                ]
            )
            == 1
        )
    for tier, file, t in [("A", "verified", "FPT"), ("B", "conservative", "HPG")]:
        s = pd.read_parquet(PROC / f"fundamental_pit_{file}.parquet").set_index("date")
        g = v[v.verification_status.eq(tier)].merge(
            reg[["document_id", "fiscal_end"]], on="document_id"
        )
        assert (g.ticker == t).all()
        dates = pd.DatetimeIndex(pd.read_parquet(PROC / "market_features.parquet").date)
        seen = {}
        for d in dates:
            eligible = g[(g.publication_date < d) & (g.fiscal_end >= d - pd.Timedelta(days=185))]
            if eligible.empty:
                continue
            latest = eligible.sort_values(["fiscal_end", "publication_date"]).iloc[-1]
            seen[d] = latest.document_id
        assert s.document_id.to_dict() == seen
        assert (s.total_assets == s.total_liabilities + s.total_equity).all()
        np.testing.assert_allclose(np.exp(s.log_assets), s.total_assets)
        np.testing.assert_allclose(s.leverage, 1 - s.total_equity / s.total_assets)
    print("documents and as-of balances verified")
    old = pd.read_csv(OLD / "MODEL_FEATURE_USAGE_MATRIX.csv")
    paths = pd.read_csv(OLD / "PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv")
    new = []
    extra = []
    series = {}
    daily = {}
    for scope, path in {"core": BASE, "v11": EXT, **RUNS}.items():
        ic = pd.read_csv(path / "ic.csv", parse_dates=["date"])
        ret = pd.read_parquet(path / "portfolio_returns.parquet")
        for name, z in ic.groupby("model"):
            series[scope + "/" + name] = z.set_index("date").ic.dropna()
            daily[scope + "/" + name] = (
                ret[(ret.strategy == name) & (ret.bps == 20)].set_index("date").return_net
            )
        if scope not in RUNS:
            continue
        meta = json.loads((path / "manifest.json").read_text())
        assert all(sha(k) == v for k, v in meta["artifacts"].items())
        p = pd.read_parquet(path / "predictions.parquet")
        f = pd.read_csv(path / "folds.csv")
        a = pd.read_parquet(path / "design.parquet")
        b = pd.read_csv(path / "predictive.csv").set_index("model")
        universe = (
            "dated eligible VN30"
            if scope in ["disclosure", "placebo"]
            else "available Alpha " + ("5bn" if scope == "available" else "20bn")
        )
        for n, cols in meta["specs"].items():
            g = p[p.model == n]
            z = f[f.model == n]
            for year, u in g.groupby("year"):
                if n == "momentum":
                    labels = pd.read_parquet(path / "targets20.parquet")
                    history = a.merge(labels, on=KEY).dropna(subset=["target_return"])
                    median = history.loc[
                        history.label_end_date < pd.Timestamp(year, 1, 1), "momentum"
                    ].median()
                    np.testing.assert_allclose(u.score, u[KEY].merge(a).momentum.fillna(median))
                else:
                    features, bundle = joblib.load(path / f"{n}_{year}.joblib")
                    assert features == cols
                    np.testing.assert_allclose(
                        bundle["global"].predict(u[KEY].merge(a)[cols]), u.score, atol=1e-7
                    )
            rho = (
                g[g.monthly]
                .dropna(subset=["target_return"])
                .groupby("date")
                .apply(lambda q: spearmanr(q.score, q.target_return).statistic, include_groups=False)
            )
            np.testing.assert_allclose(rho, series[scope + "/" + n], atol=1e-10)
            assert len(rho) == 47
            if scope == "disclosure":
                ref = p[p.model == "global"]
                assert g[KEY].reset_index(drop=True).equals(ref[KEY].reset_index(drop=True))
            item = dict(
                experiment_id=scope + "/" + n,
                snapshot=scope,
                universe=universe,
                train_windows=" | ".join(z.train_start + ".." + z.train_end),
                test_windows=" | ".join(z.test_start + ".." + z.test_end),
                train_n_by_fold=" ".join(z.train_n.astype(str)),
                target="forward return",
                horizon=20,
                model_family="momentum" if n == "momentum" else "XGBRegressor",
                regime="GMM3" if "soft" in n else "none",
                features="unscaled r60" if n == "momentum" else " ".join(cols),
                groups=n,
                sources=str(path / "design.parquet"),
                observations=len(g),
                securities=g.ticker.nunique(),
                predictions=str(path / "predictions.parquet"),
                folds=str(path / "folds.csv"),
                **b.loc[n].to_dict(),
            )
            new.append(item)
        for row in pd.read_csv(path / "performance.csv").to_dict("records"):
            n = row["strategy"]
            if (
                (scope == "placebo" and n == "universe")
                or n in ["vn30", "vnindex"]
                or (scope == "disclosure" and n not in meta["specs"])
            ):
                continue
            orig = paths[paths.strategy.eq(n) & paths.bps.eq(row["bps"])]
            if orig.empty:
                orig = paths[paths.strategy.eq("global") & paths.bps.eq(20)]
            item = orig.iloc[0].to_dict()
            item.update(row)
            item.update(
                id=scope + "/" + n + "-" + str(row["bps"]),
                universe=universe,
                source_model=scope
                + "/"
                + (n if n in meta["specs"] else "soft" if n.startswith("soft") else "global"),
                groups=n,
                artifact=str(path / "portfolio_returns.parquet"),
                predictions=str(path / "predictions.parquet"),
            )
            extra.append(item)
    for tab, rows, name in [
        (old, new, "MODEL_FEATURE_USAGE_MATRIX"),
        (paths, extra, "PORTFOLIO_EXPERIMENT_USAGE_MATRIX"),
    ]:
        frame = pd.concat([tab, pd.DataFrame(rows)], ignore_index=True)
        assert frame.iloc[:, 0].is_unique
        frame.to_csv(S / (name + ".csv"), index=False)
        print(name, len(frame))
    pairs = [
        ("available/" + n, "core/" + n) for n in ["global", "soft", "momentum", "raw", "raw_soft"]
    ]
    pairs += [(s + "/soft", s + "/global") for s in ["available", "liquid20"]]
    pairs += [
        ("available/" + n + "_soft", "available/" + n) for n in ["raw", "price", "liquid", "risk"]
    ]
    for n in ["global", "soft"]:
        for k in ["strict", "mask", "bydate", "both", "external2", "augmented"]:
            pairs.append(
                (
                    "disclosure/" + k + "_" + n,
                    "v11/all_" + n
                    if k == "external2"
                    else "disclosure/external2_" + n
                    if k == "augmented"
                    else "core/" + n,
                )
            )
        pairs.append(("disclosure/strict_" + n, "disclosure/mask_" + n))
        pairs.append(("disclosure/strict_" + n, "placebo/" + n))
    rows = []
    for i, j in pairs:
        a, b = daily[i], daily[j]
        assert a.index.equals(b.index) and series[i].index.equals(series[j].index)
        d = series[i] - series[j]
        rows.append(
            [
                i,
                j,
                d.mean(),
                *np.quantile(bootstrap(d, 3), [0.025, 0.975]),
                np.sqrt(252) * (a.mean() / a.std() - b.mean() / b.std()),
                *np.quantile(bootstrap(a, 63) - bootstrap(b, 63), [0.025, 0.975]),
            ]
        )
    pd.DataFrame(
        rows, columns="model control delta_ic low_ic high_ic delta_sr low_sr high_sr".split()
    ).to_csv(S / "paired.csv", index=False)


if __name__ == "__main__":
    checks()
