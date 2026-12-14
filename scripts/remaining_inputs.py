"""Independent component reconstruction. Only provenance and QC leave local storage."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from scripts import restore_macro as macro
from scripts.field_sources import STORE, activate, d, flow_url, members
from scripts.vintages import PROC, QC, nextday
from src.vnresearch.audit import sha


def valuations():
    reg = pd.read_parquet(PROC / "financial_disclosure_registry.parquet")
    cal = pd.DatetimeIndex(pd.read_parquet(PROC / "market_features.parquet").date)

    def doc(h):
        r = reg[reg.document_hash.str.startswith(h, na=False)]
        assert len(r) == 1 and r.iloc[0].source == "FPT IR"
        row = r.iloc[0]
        assert sha(Path("data/recovery/v2/objects") / row.document_hash) == row.document_hash
        return row

    # Visual transcription of individual facts in public FPT consolidated reports.
    # FY (10,61), YTD (10,61), comparative YTD (10,61), minority interest (429).
    # The comparative is available only on the current report's posting date.
    sources = [
        (
            "3a7ed6",
            1097026572,
            "79760ff6",
            (35657262545027, 4337411879802),
            "4d83af19",
            (9730253844391, 1238879424986),
            (7586327669954, 906142681183),
            3775623015431,
        ),
        (
            "d700f4",
            1269968875,
            "d1a701a7",
            (44009527680911, 5310108591408),
            "315a9170",
            (11681378883303, 1493562580890),
            (9730253844391, 1238879424986),
            4472360423478,
        ),
        (
            "e5ed34",
            1460448066,
            "5efbe869",
            (52617900827385, 6465190432622),
            "f7f64df5",
            (14092928413699, 1798030863528),
            (11681378883303, 1493562580890),
            4892732884725,
        ),
        (
            "6363bd",
            1471069183,
            "5efbe869",
            (52617900827385, 6465190432622),
            "984f93f7",
            (29338154829719, 3673189632065),
            (24165743148205, 3002782112133),
            None,
        ),
    ]
    assert 914195914 + 182830658 == sources[0][1]
    history = pd.read_parquet(PROC / "shares_outstanding_history.parquet").set_index("document_hash")
    z = pd.read_parquet(d.Q.parents[1] / "raw/cafef_prices/FPT_prices.parquet").set_index("date")
    daily = pd.read_parquet(STORE / "daily.parquet").query("ticker=='FPT'").set_index("date")
    core = (
        pd.read_parquet(PROC / "stock_daily_core_clean.parquet")
        .query("ticker=='FPT'")
        .set_index("date")
    )
    rows = []
    for hint, count, annual, fy, interim, ytd, prior, nci in sources:
        vote, yr, now = map(doc, [hint, annual, interim])
        if hint != "3a7ed6":
            assert count == history.loc[vote.document_hash].shares_outstanding
        cut = nextday(vote.publication_date, cal)
        assert yr.publication_date < now.publication_date < cut and int(
            yr.fiscal_period[:4]
        ) + 1 == int(now.fiscal_period[:4])
        price = z.loc[cut, "close_unadjusted"]
        assert core.loc[cut, "close"] == price > 0
        cap = count * price
        sales, earn = np.array(fy) + np.array(ytd) - np.array(prior)
        bm = None
        if nci:
            assert daily.loc[cut, "document_hash"] == now.document_hash
            bm = (daily.loc[cut, "total_equity"] - nci) / cap
        rows.append(
            {
                "ticker": "FPT",
                "date": cut,
                "announcement": vote.publication_date,
                "voting_hash": vote.document_hash,
                "voting_pages": "1-2 rows 02-04",
                "annual": yr.fiscal_period,
                "annual_hash": yr.document_hash,
                "annual_page": 13,
                "annual_date": yr.publication_date,
                "interim": now.fiscal_period,
                "interim_hash": now.document_hash,
                "interim_page": 8 if nci else 13,
                "interim_date": now.publication_date,
                "flow_codes": "10 61",
                "book_page": 7 if nci else None,
                "book_codes": "400 less 429" if nci else None,
                "market_cap": cap,
                "earnings_yield": earn / cap,
                "sales_to_price": sales / cap,
                "book_to_market": bm,
                "strict": False,
            }
        )
    x = pd.DataFrame(rows)
    x.to_parquet(STORE / "indications.parquet", index=False)
    cols = ["market_cap", "earnings_yield", "sales_to_price", "book_to_market"]
    x[cols] = x[cols].notna()
    x.to_csv(QC / "valuation_points.csv", index=False)


def flows():
    activate()
    ix = d.index()
    a = []
    audit = []
    core = pd.read_parquet(PROC / "stock_daily_core_clean.parquet").set_index(["ticker", "date"])
    for t in members():
        r = ix[flow_url(t)]
        payload = json.loads(d.read(r))["Data"]
        x = pd.DataFrame(payload["Data"])
        x["date"] = pd.to_datetime(x.Ngay, format="%d/%m/%Y")
        assert (
            x.Symbol.eq(t).all()
            and x.date.is_unique
            and x.date.between("2024-12-01", "2024-12-31").all()
        )
        x["active"] = core.loc[t].tradable.reindex(x.date).values
        x["valid"] = x.active & (x.GtMua - x.GtBan == x.GTDGRong) & (x.KLMua - x.KLBan == x.KLGDRong)
        a.append(x)
        audit.append(
            [t, r["url"], r["sha"], len(x), x.valid.sum(), x.active.sum(), payload["TotalCount"]]
        )
    b = pd.concat(a, ignore_index=True)
    b.to_parquet(STORE / "stock_flows.parquet", index=False)
    print(
        "stock flows",
        len(b),
        b.valid.sum(),
        sorted(set(core.loc["MWG"].loc["2024-12"].index.day) - set(b.date.dt.day)),
    )
    pd.DataFrame(
        audit, columns=["ticker", "url", "sha256", "count", "valid", "active", "vendor_count"]
    ).to_csv(QC / "stock_flows.csv", index=False)


def check_macro():
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        root = Path(directory)
        macro.run(root, root)
        compare_macro(root)


def compare_macro(root):
    status = pd.read_csv(QC / "macro_recovery.csv").dropna(subset=["sha256"])
    assert len(status) == 12
    for r in status.itertuples():
        old = Path("data/recovery/v2/macro") / r.dataset
        assert sha(old) == r.sha256
        a = pd.read_parquet(old)
        pd.testing.assert_frame_equal(
            a, pd.read_parquet(root / "macro" / r.dataset), check_exact=True
        )
        key = a.date if "date" in a else a.datetime
        assert key.is_unique and key.is_monotonic_increasing and (key.dt.weekday < 5).all()
        print(r.dataset, len(a), "exact")


if __name__ == "__main__":
    valuations()
    flows()
    check_macro()
