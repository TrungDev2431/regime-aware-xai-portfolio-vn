"""Report filing verification separately from feature exposure in actual folds."""

import pandas as pd

from scripts.adversarial import CORE, DOC, KEY, models
from scripts.field_sources import STORE
from scripts.financial_panel import BAL
from scripts.vintages import PROC, QC


def run():
    base = pd.read_parquet(PROC / "financial_statement_vintages.parquet")
    reports = pd.concat(
        [
            base,
            pd.read_parquet(STORE / "issuer_fields.parquet"),
            pd.read_parquet(STORE / "extra_fields.parquet"),
        ],
        ignore_index=True,
    )
    ok = reports[
        reports.verification_status.isin(["A", "B"]) & reports.financial_field.ne("total_capital")
    ].copy()
    ok["model_input"] = ok.ticker.ne("KDC") & ok.financial_field.isin(BAL)
    keys = ["ticker", "fiscal_period", "verification_status", "financial_field", "model_input"]
    counts = (
        ok.groupby(keys)
        .agg(versions=("document_hash", "nunique"), first_available=("available_from", "min"))
        .reset_index()
    )
    counts.to_csv(QC / "all_verified_fields.csv", index=False)
    assert counts.query('financial_field=="total_assets"').shape[0] == 86
    a = pd.read_parquet(CORE / "design.parquet").merge(
        pd.read_parquet(CORE / "targets20.parquet"), on=KEY, validate="1:1"
    )
    p = pd.read_parquet(CORE / "predictions.parquet").query("model=='global'")
    led = []
    for year, group in p.groupby("year"):
        train = a[models.split(a, pd.Timestamp(year, 1, 1))]
        for k, g in ok.groupby(["ticker", "financial_field"]):
            issuer, field = k
            for phase, x in [("train", train), ("test", group)]:
                sample = x[x.ticker == issuer]
                dates = g.dropna(subset=["available_from"]).copy()
                dates["end"] = pd.PeriodIndex(
                    dates.fiscal_period, freq="Q"
                ).end_time.normalize() + pd.Timedelta(days=185)
                mask = pd.Series(False, index=sample.index)
                hashes = set()
                for r in dates.itertuples():
                    active = sample.date.between(r.available_from, r.end)
                    mask |= active
                    if active.any():
                        hashes.add(r.document_hash)
                led.append(
                    [
                        year,
                        phase,
                        issuer,
                        field,
                        len(sample),
                        len(hashes),
                        mask.sum(),
                        mask.sum() if g.model_input.all() else 0,
                    ]
                )
    x = pd.DataFrame(
        led,
        columns=[
            "year",
            "sample",
            "ticker",
            "field",
            "eligible_keys",
            "versions_overlapping",
            "keys_with_available_field",
            "keys_in_pooled_model",
        ],
    )
    x.to_csv(DOC / "field_coverage.csv", index=False)
    print(ok.groupby(["ticker", "financial_field"]).size().unstack())
    print("verified document fields", len(ok))


if __name__ == "__main__":
    run()
