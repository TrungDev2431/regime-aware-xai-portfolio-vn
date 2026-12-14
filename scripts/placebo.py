"""Post-fit matched dimension check."""

from scripts.available import Path, pd, BASE, execute, STOCK, P, data

if __name__ == "__main__":
    out = Path("outputs/placebo")
    out.mkdir()
    a = pd.read_parquet(BASE / "design.parquet")
    a["null_assets"] = a["null_debt"] = 0.0
    execute(
        out,
        pd.read_parquet(data.PANEL),
        a,
        {n: STOCK + p + ["null_assets", "null_debt"] for n, p in [("global", []), ("soft", P)]},
    )
