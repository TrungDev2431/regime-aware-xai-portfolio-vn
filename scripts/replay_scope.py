"""Refit in an isolated workspace directory and check the complete numerical output."""

from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from scripts.sensitivity import BASE, OUT, run


def main():
    with TemporaryDirectory(dir=OUT.parent) as tmp:
        dest = Path(tmp) / "new"
        run(dest)
        for ext, read in (("csv", pd.read_csv), ("parquet", pd.read_parquet)):
            files = sorted(p.name for p in OUT.glob("*." + ext))
            assert files == sorted(p.name for p in dest.glob("*." + ext))
            for name in files:
                omit = ["seconds"] if name == "folds.csv" else []
                pd.testing.assert_frame_equal(
                    read(OUT / name).drop(columns=omit),
                    read(dest / name).drop(columns=omit),
                    check_exact=True,
                )
            print("Exact decoded matches", ext, len(files))
        keys = ["strategy", "bps", "date"]

        def nav(folder):
            return pd.read_parquet(folder / "portfolio_nav.parquet").set_index(keys).sort_index()

        new, base = nav(OUT), nav(BASE)
        keys = new.index.intersection(base.index)
        assert len(keys) == 47 * 978
        pd.testing.assert_frame_equal(new.loc[keys], base.loc[keys], check_exact=True)
        print("PASS repeated paths", len(keys) // 978)


if __name__ == "__main__":
    main()
