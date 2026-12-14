"""Refit the matched extension into a fresh temporary directory, then compare every path."""

from pathlib import Path
from tempfile import TemporaryDirectory

from scripts import adversarial as a
from scripts.adversarial import pd
from scripts.field_sources import STORE
from scripts.pooled_controls import OUT


def replay():
    a.VAL = ["pooled_log_assets", "pooled_leverage"]
    bal = pd.read_parquet(STORE / "daily.parquet").rename(
        columns=dict(zip(["log_assets", "leverage"], a.VAL))
    )
    with TemporaryDirectory(dir="outputs") as tmp:
        path = Path(tmp).relative_to(Path.cwd()) / "clean"
        a.run(path, bal)
        for file in [
            "design",
            "predictions",
            "rankings",
            "target_weights",
            "executed_weights",
            "trades",
            "holdings",
            "portfolio_returns",
        ]:
            result = pd.read_parquet(path / (file + ".parquet"))
            pd.testing.assert_frame_equal(
                result, pd.read_parquet(OUT / (file + ".parquet")), check_exact=True
            )
            print(file, len(result), "EXACT")
        for file in ["predictive", "performance", "ic"]:
            result = pd.read_csv(path / (file + ".csv"))
            pd.testing.assert_frame_equal(
                result, pd.read_csv(OUT / (file + ".csv")), check_exact=True
            )
            print(file, len(result), "EXACT")


if __name__ == "__main__":
    replay()
