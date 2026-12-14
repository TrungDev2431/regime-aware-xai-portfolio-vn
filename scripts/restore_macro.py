"""Rebuild the supportable subset of Hien's processing from native Alpha inputs."""

import pandas as pd
import numpy as np
from scripts.available import ALPHA, PROC, QC, data, sha
from scripts.disclosures import ROOT


def run(root=ROOT, qc=QC):
    out = root / "macro"
    out.mkdir(exist_ok=True)
    ref = pd.read_csv("data/snapshots/hien/qc/macro_external_qc.csv")
    ext = pd.read_parquet(PROC / "market_features.parquet")[
        [
            "date",
            "flow_obs",
            "flow_z",
            "ratio",
            "on_change",
            "on_vol",
            "fx_change",
            "fx_vol",
            "sp_change",
            "dxy_change",
        ]
    ]
    for file in sorted(ALPHA.glob("0[345]*/*.parquet")):
        k = file.stem
        if k not in "sp500 dji dxy nasdaq vxx oxy fx_usdvnd rate_lsqd xauusd".split():
            continue
        d = pd.read_parquet(file)
        d.datetime = pd.to_datetime(d.datetime).dt.normalize()
        d = d[d.datetime.dt.weekday < 5].sort_values("datetime").drop_duplicates("datetime").copy()
        d["source"] = "alpha_v0:" + k
        if k == "dxy":
            d[["volume", "value"]] = np.nan
        if k == "rate_lsqd":
            for i in [1, 5]:
                d[f"rate_diff_{i}d"] = d.rate.diff(i)
            d["rate_bps_1d"] = 100 * d.rate_diff_1d
            d.to_parquet(out / "rates.parquet", index=False)
        d["clean_status"] = {
            "dxy": "verified_clean_no_volume",
            "nasdaq": "weekend_filtered_nq_futures",
            "oxy": "dividend_adjusted_stock",
            "fx_usdvnd": "weekend_filtered",
            "rate_lsqd": "absolute_diff_calculated",
            "xauusd": "weekend_filtered",
        }.get(k, "verified_clean")
        d.to_parquet(out / (("gold_" if k == "xauusd" else "") + k + "_clean.parquet"), index=False)
        if k in ["nasdaq", "oxy"]:
            obs = k + "_obs"
            assert d.close.gt(0).all()
            # Extra day for the uncertain session convention of the continuous contract.
            z = pd.DataFrame(
                {
                    obs: d.datetime,
                    k + "_cut": d.datetime + pd.Timedelta(days=1),
                    k + "_change": d.close.pct_change(fill_method=None),
                }
            )
            ext = data.asof(ext, z, k + "_cut")
            assert (ext[obs].isna() | (ext[obs] < ext.date)).all()
    f = pd.read_parquet(PROC / "foreign_flow.parquet")
    f.to_parquet(out / "foreign_flow.parquet", index=False)
    ext.to_parquet(out / "external_market_features.parquet", index=False)
    for i, r in ref.iterrows():
        path = out / r.dataset
        if not path.exists():
            ref.loc[i, "reconstruction"] = (
                "excluded, generated series"
                if r.dataset == "macro_pit.parquet"
                else "Yahoo HTTP 429, local Alpha differs"
            )
            continue
        x = pd.read_parquet(path)
        ref.loc[i, ["actual_rows", "actual_cols", "sha256", "reconstruction"]] = [
            len(x),
            len(x.columns),
            sha(path),
            "reconstructed" if r.folder == "external" else "partial observed fields",
        ]
    ref.rename(columns={"status": "historical_status"}).to_csv(qc / "macro_recovery.csv", index=False)


if __name__ == "__main__":
    run()
