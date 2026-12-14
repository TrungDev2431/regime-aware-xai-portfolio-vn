"""Dated VN30 with recovered fields. Run only after completing disclosure checks."""

from scripts.available import (
    BASE,
    KEY,
    PROC,
    Path,
    STOCK,
    P,
    pd,
    np,
    models,
    portfolio,
    evaluation,
    verify,
    json,
    shutil,
    data,
    dump,
    sha,
)
from scripts.disclosures import ROOT
from src.vnresearch.utilization import FULL, EXT as EXTERNAL
from xgboost import DMatrix
import joblib

OUT = Path("outputs/disclosure")
EXT = Path("outputs/extended-v11")


def run():
    gate = data.check_gate()
    cfg = json.loads((BASE / "run.json").read_text())["config"]
    design = pd.read_parquet(EXT / "design.parquet")
    m = pd.read_parquet(ROOT / "macro/external_market_features.parquet")
    addon = ["nasdaq_change", "oxy_change"]
    a = design.merge(m[["date"] + addon], on="date", validate="m:1", how="left")
    specs = {}
    for tier, suffix in [("A", "verified"), ("B", "conservative")]:
        x = pd.read_parquet(PROC / f"fundamental_pit_{suffix}.parquet")
        extra = [tier + "_log_assets", tier + "_leverage"]
        z = x[KEY + ["log_assets", "leverage"]].copy()
        z.columns = KEY + extra
        a = a.merge(z, how="left", on=KEY, validate="1:1")
        a[tier + "_coverage"] = a[extra[0]].notna().astype(int)
    pd.testing.assert_frame_equal(design.reset_index(drop=True), a[design.columns])
    for n, p in [("global", []), ("soft", P)]:
        for k, add in [
            ("mask", ["A_coverage"]),
            ("strict", ["A_log_assets", "A_leverage"]),
            ("bydate", ["B_log_assets", "B_leverage"]),
            ("both", ["A_log_assets", "A_leverage", "B_log_assets", "B_leverage"]),
            ("external2", addon),
            ("augmented", addon + ["A_log_assets", "A_leverage"]),
        ]:
            specs[k + "_" + n] = (FULL if k in ["external2", "augmented"] else STOCK) + p + add
    OUT.mkdir()
    a.to_parquet(OUT / "design.parquet", index=False)
    for f in ["targets20", "targets5", "regimes"]:
        shutil.copyfile(BASE / (f + ".parquet"), OUT / (f + ".parquet"))
    p = models.train(a, {20: pd.read_parquet(OUT / "targets20.parquet")}, cfg, OUT, specs)
    baseline = pd.read_parquet(BASE / "predictions.parquet").query("model in ['global','soft']")
    p = pd.concat([baseline, p], ignore_index=True)
    p.to_parquet(OUT / "predictions.parquet", index=False)
    evaluation.evaluate(p, OUT, cfg)
    portfolio.portfolios(
        p, pd.read_parquet(data.PANEL), pd.read_parquet(PROC / "market_features.parquet"), cfg, OUT
    )
    print(verify.verify(OUT))
    explain(a, p, specs, gate)


def explain(a, p, specs, gate):
    attrib = []
    for (n, y), g in p[p.monthly & p.model.isin(specs)].groupby(["model", "year"]):
        v = g.drop(columns="vol20").merge(a[KEY + specs[n]], on=KEY, validate="1:1")
        cols, b = joblib.load(OUT / f"{n}_{y}.joblib")
        pipe = b["global"]
        u = pipe[-1].get_booster().predict(DMatrix(pipe[:-1].transform(v[cols])), pred_contribs=True)
        np.testing.assert_allclose(u.sum(axis=1), v.score, atol=1e-6)
        for j, f in enumerate(cols):
            if f in STOCK + P:
                continue
            v["contrib"] = u[:, j]
            for k, z in v.groupby("state"):
                attrib.append(
                    [
                        n,
                        y,
                        k,
                        f,
                        len(z),
                        z[f].count(),
                        z.contrib.abs().mean(),
                        z.loc[z[f].notna(), "contrib"].abs().mean(),
                    ]
                )
    pd.DataFrame(
        attrib, columns="model year state feature rows present mean_abs covered_abs".split()
    ).to_csv("qc/recovered_shap.csv", index=False)
    dump(
        OUT / "manifest.json",
        dict(parent=gate, specs=specs, artifacts=data.digest_map(OUT.glob("*.*"))),
    )


if __name__ == "__main__":
    run()
