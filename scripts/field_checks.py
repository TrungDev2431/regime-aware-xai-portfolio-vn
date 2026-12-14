"""Match fold matrices, track the actual versions carried into model rows, compare regimes."""

from scipy.stats import spearmanr

from scripts.adversarial import CORE, DOC, KEY, OUT, STOCK, P, bootstrap, models, np, pd
from scripts.field_sources import STORE
from scripts.pooled_controls import OUT as EXP


def checks():
    base = pd.read_parquet(CORE / "design.parquet")
    y = pd.read_parquet(CORE / "targets20.parquet")
    placebo = pd.read_parquet("outputs/placebo/design.parquet")
    cols = KEY + STOCK + P
    pd.testing.assert_frame_equal(base[cols], placebo[cols], check_exact=True)
    assert (placebo[["null_assets", "null_debt"]] == 0).all().all()
    data = pd.read_parquet(STORE / "daily.parquet")
    coverage = []
    rows = []
    for path, tag in [(OUT, "original"), (EXP, "expanded")]:
        a = pd.read_parquet(path / "design.parquet")
        p = pd.read_parquet(path / "predictions.parquet")
        ret = pd.read_parquet(path / "portfolio_returns.parquet")
        pd.testing.assert_frame_equal(base[cols], a[cols], check_exact=True)
        val = (
            ["A_log_assets", "A_leverage"]
            if path == OUT
            else ["pooled_log_assets", "pooled_leverage"]
        )
        rand = ["random1", "random2"]
        z = a.merge(
            data if path == EXP else data[data.ticker == "FPT"], on=KEY, how="left", validate="1:1"
        )
        np.testing.assert_array_equal(z[val], z[["log_assets", "leverage"]])
        np.testing.assert_array_equal(z[val].isna(), z[rand].isna())
        np.testing.assert_array_equal(z[val].isna(), z[["absent1", "absent2"]])
        seen = set()
        for _, g in z.dropna(subset=val).groupby("date"):
            values = sorted(map(tuple, g[val].values))
            control = sorted(map(tuple, g[rand].values))
            seen.update(values)
            if len(g) > 1:
                assert values == control
            else:
                assert control[0] in seen
        mat = z.merge(y, on=KEY, validate="1:1")
        soft = p.query("model=='F1_soft'").reset_index(drop=True)
        global_ = p.query("model=='F1_global'").reset_index(drop=True)
        pd.testing.assert_frame_equal(
            global_[KEY + ["target_return"]], soft[KEY + ["target_return"]], check_exact=True
        )
        for year, test in soft.groupby("year"):
            train = mat[models.split(mat, pd.Timestamp(year, 1, 1))]
            for sample, frame in [
                ("train", train),
                ("score", test[KEY + ["monthly"]].merge(z, on=KEY)),
                ("monthly", test[test.monthly][KEY].merge(z, on=KEY)),
            ]:
                assert len(frame) > 0
                for t in ["FPT", "HPG", "PNJ", "REE"]:
                    g = frame[frame.ticker == t]
                    coverage.append(
                        [
                            tag,
                            year,
                            sample,
                            t,
                            len(frame),
                            len(g),
                            g.document_hash.count(),
                            g.fiscal_period.nunique(),
                            g.document_hash.nunique(),
                            (g[val].values != g[rand].values)[g[val[0]].notna()].any(axis=1).sum(),
                        ]
                    )

        def measures(name, p=p, ret=ret):
            t = p.query("model==@name and monthly").dropna(subset="target_return")
            ic = t.groupby("date").apply(
                lambda block: spearmanr(block.score, block.target_return).statistic,
                include_groups=False,
            )
            daily = ret.query("strategy==@name and bps==20").set_index("date").return_net
            return ic, daily

        for c in ["F1", "F3", "F4"]:
            x, r = measures(c + "_soft")
            yic, s = measures(c + "_global")
            assert x.index.equals(yic.index) and r.index.equals(s.index)
            rows.append(
                [
                    tag,
                    c,
                    (x - yic).mean(),
                    *np.quantile(bootstrap(x - yic, 3), [0.025, 0.975]),
                    np.sqrt(252) * (r.mean() / r.std() - s.mean() / s.std()),
                    *np.quantile(bootstrap(r, 63) - bootstrap(s, 63), [0.025, 0.975]),
                ]
            )
    pd.DataFrame(
        coverage,
        columns=[
            "panel",
            "year",
            "sample",
            "ticker",
            "all_rows",
            "ticker_rows",
            "present",
            "periods",
            "versions",
            "changed_permutation",
        ],
    ).to_csv(DOC / "coverage.csv", index=False)
    tab = pd.DataFrame(
        rows,
        columns=[
            "panel",
            "control",
            "delta_ic",
            "low_ic",
            "high_ic",
            "delta_sr",
            "low_sr",
            "high_sr",
        ],
    )
    tab.to_csv(DOC / "regime.csv", index=False)
    print(tab)


if __name__ == "__main__":
    checks()
