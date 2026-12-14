"""Replicate the controls for the conservative union of tiers A and B."""

from pathlib import Path

from scripts import adversarial as a
from scripts.adversarial import pd
from scripts.field_sources import STORE

OUT = Path("outputs/field-expanded")


def main():
    a.VAL = ["pooled_log_assets", "pooled_leverage"]
    bal = pd.read_parquet(STORE / "daily.parquet").rename(
        columns=dict(zip(["log_assets", "leverage"], a.VAL))
    )
    a.run(OUT, bal)
    a.analyze(OUT, "expanded")


if __name__ == "__main__":
    main()
