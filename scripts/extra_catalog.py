"""Follow up companies without a matched consolidated CafeF listing."""

import re
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from scripts.field_sources import STORE, activate, d, grab, members, saved

KDC = "https://kdc.vn/vi/nha-dau-tu/bao-cao-tai-chinh?nam="
NT2 = "https://www.pvpnt2.vn/quan-he-co-dong/bao-cao-tai-chinh?year="
ROS = "https://24hmoney.vn/report/16988/financialstatements"


def money(t):
    return "https://24hmoney.vn/stock/" + t.lower() + "/report"


def load():
    activate()

    def one(urls):
        for u in urls:
            if d.fetch(u).get("status") in [403, 429]:
                break

    with ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                one,
                [[url + str(y) for y in range(2017, 2026)] for url in [KDC, NT2]]
                + [[money(t) for t in members()]],
            )
        )


if __name__ == "__main__" and sys.argv[1] == "load":
    load()

from scripts.vintages import norm, period

KFILE = "https://www.kdc.vn/files/documents/KDC_BCTC%20hop%20nhat%20nam%202024%20da%20kiem%20toan.pdf"
JS = "https://kdc.vn/app/dscms/assets/public/theme.js?v=1699437047"


def nt():
    for y in range(2017, 2026):
        page = NT2 + str(y)
        for title, url, day in re.findall(
            r'title="([^"]+)" href="(https://www.pvpnt2.vn/SharedFiles/[^"]+)">[^<]+</a></td>\s*<td class="text-center">([^<]+)',
            saved(page),
        ):
            dt = pd.to_datetime(day, dayfirst=True)
            text = norm(title)
            fp, kind = period(text, dt)
            if "ban nien" in text or "6 thang" in text:
                fp, kind = str(y) + "Q2", "reviewed"
            if "2016Q4" <= fp <= "2024Q4" and "tieng anh" not in text:
                yield "NT2", fp, kind, page, url, dt, title


def ros():
    return re.search(r'href="(https://cdn24hmoney.24hstatic.com/[^"]+.pdf)"', saved(ROS))[1]


if __name__ == "__main__" and sys.argv[1] == "follow":
    activate()
    grab(JS)
    grab(ROS)
    grab(KFILE, True)
    grab(ros(), True)
    for _, fp, kind, p, u, dt, title in nt():
        if d.fetch(u, True).get("status") in [403, 429]:
            break
KY = KDC.split("?")[0] + "/"
if __name__ == "__main__" and sys.argv[1] == "kido":
    for y in range(2017, 2026):
        grab(KY + str(y))


def kido(fetch=False):
    activate()
    for year in range(2017, 2026):
        first = KY + str(year)
        nums = sorted(set(re.findall(re.escape(first) + r"\?page=(\d+)", saved(first))))
        for page in [first] + [first + "?page=" + n for n in nums if n != "1"]:
            if fetch:
                grab(page)
            for u, title, date in re.findall(
                r"""href='(/files/documents/[^']+)' target="_blank">([^<]+)</a>\s*</div>\s*</td>\s*<td[^>]+>\s*(\d\d-\d\d-\d{4})""",
                saved(page),
            ):
                text = norm(title).replace("q.", "q")
                if "hop nhat" not in text or "giai trinh" in text:
                    continue
                dt = pd.to_datetime(date, format="%d-%m-%Y")
                if dt >= pd.Timestamp("2025-04-01"):
                    continue
                fp, kind = period(text, dt)
                if "ban nien" in text or "6 thang" in text or "giua nien" in text:
                    fp, kind = str(year) + "Q2", "reviewed"
                if "9 thang" in text:
                    fp, kind = str(year) + "Q3", "nine months"
                url = "https://kdc.vn" + u
                if fetch:
                    d.fetch(url, True)
                yield "KDC", fp, kind, page, url, dt, title


if __name__ == "__main__" and sys.argv[1] == "pages":
    print(len(list(kido(True))))


def scan(kdc_only=False):
    from scripts import ocr_reports as o

    activate()
    o.CACHE = d.CACHE
    o.TEXT = STORE / "text"
    idx = d.index()
    jobs = [
        (idx[u]["sha"], n)
        for _, fp, k, p, u, dt, title in ([] if kdc_only else list(nt())) + list(kido())
        if u in idx
        for n in range(1, 14)
    ]
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(o.extract, dict.fromkeys(jobs)))


if __name__ == "__main__" and sys.argv[1] == "scan":
    scan("kido" in sys.argv)


def closeout():
    from scripts.field_values import BAL, PROC, QC, K, reconcile, v

    activate()
    idx = d.index()
    v.ROOT = STORE
    q = pd.read_parquet(d.Q).set_index(K)
    cal = pd.DatetimeIndex(pd.read_parquet(PROC / "market_features.parquet").date)
    docs = []
    fields = []
    listings = []
    for t in members():
        url = money(t)
        s = saved(url).replace(r"\u002F", "/")
        for rid, title, file, stamp in re.findall(
            r'id:(\d+),title:"([^"]+)",file_url:"([^"]+)",published_date:(\d+)', s
        ):
            date = pd.Timestamp(int(stamp), unit="s", tz="UTC").tz_convert("Asia/Ho_Chi_Minh").date()
            if str(date) > "2025-04-01":
                continue
            listings.append([t, url, idx[url]["sha"], rid, title, date, file])
    pd.DataFrame(
        listings,
        columns=["ticker", "source", "evidence_hash", "vendor_id", "title", "vendor_day", "link"],
    ).to_csv(QC / "secondary_catalog.csv", index=False)
    for t, fp, k, p, u, dt, title in list(nt()) + list(kido()):
        h = idx.get(u, {}).get("sha")
        valid = 0
        if h and 0 < (dt - pd.Period(fp).end_time.normalize()).days <= 105:
            assert d.read(idx[u])[:100].find(b"%PDF-") >= 0
            # Canonical title from archive row for parser (original preserved).
            row_title = (
                fp
                if k == "quarterly"
                else fp[:4]
                + (" ban nien" if k == "reviewed" else " Q3" if k == "nine months" else "")
            )
            items = reconcile(t, row_title, h, dt, q, cal)
            for row in items:
                assert row["fiscal_period"] == fp
                row["report_type"] = k
                if t == "NT2" or k == "nine months":
                    row.update(verification_status="C", available_from=pd.NaT, balance_pass=False)
                valid += row["verification_status"] == "B" and row["financial_field"] in BAL
            fields.extend(items)
        docs.append([t, fp, k, p, idx[p]["sha"], title, dt, u, h, valid])
    a = pd.DataFrame(
        docs,
        columns=[
            "ticker",
            "fiscal_period",
            "report_type",
            "archive",
            "evidence_hash",
            "title",
            "publication_date",
            "url",
            "document_hash",
            "balance_fields",
        ],
    )
    a.to_csv(QC / "additional_archives.csv", index=False)
    b = pd.DataFrame(fields)
    b.to_parquet(STORE / "extra_fields.parquet", index=False)
    b.drop(columns=["normalized_value", "line"]).to_csv(QC / "additional_fields.csv", index=False)
    print(
        a.groupby("ticker").agg(
            {"fiscal_period": "nunique", "document_hash": "nunique", "balance_fields": "sum"}
        )
    )
    from scripts.financial_panel import build

    keys = pd.read_parquet(PROC / "stock_daily_core_clean.parquet", columns=["date", "ticker"])
    extra = build(b[b.financial_field.isin(BAL)], "B", keys)
    extra.to_parquet(STORE / "additional_daily.parquet", index=False)
    matched = extra.merge(
        pd.read_parquet("outputs/final-core/design.parquet", columns=["date", "ticker"]),
        on=["date", "ticker"],
    )
    print(
        "additional daily",
        len(extra),
        "model keys",
        len(matched),
        "test",
        sum(matched.date.dt.year >= 2021),
    )
    print(b.groupby(["ticker", "verification_status"]).size())
    print("secondary", len(listings))
    jobs = pd.DataFrame(d.records())
    jobs[["url", "host", "retrieved_at", "status", "size", "sha", "attempt"]].to_csv(
        QC / "field_requests.csv", index=False
    )
    info = pd.read_csv(QC / "final_period_status.csv").set_index(K)
    info["followup_dates"] = a.groupby(K).url.nunique()
    info["followup_pdfs"] = a.groupby(K).document_hash.nunique()
    info["followup_balances"] = a[a.balance_fields == 3].groupby(K).document_hash.nunique()
    for c in ["followup_dates", "followup_pdfs", "followup_balances"]:
        info[c] = info[c].fillna(0).astype(int)
    info.loc[info.followup_dates > 0, "current"] = (
        "C issuer link, file unavailable or incomplete extraction"
    )
    info.loc[("NT2", slice(None)), "current"] = "C company accounts, consolidated scope unconfirmed"
    info.loc[("ROS", "2020Q4"), "current"] = "E 24hMoney link, host unresolved"
    info.loc[info.followup_balances > 0, "current"] = (
        "B additional accounts, separate from fixed controls"
    )
    info.loc[("KDC", "2022Q3"), "current"] = "C archive date precedes the stated fiscal end"
    info["roster_search"] = info.index.get_level_values(0).map(money)
    info["filing_search"] = info.index.get_level_values(0).map(d.cafe)
    info.loc[~info.roster, "roster_search"] = None
    info["matched_pdf"] = (
        info.downloads + info.new_vendor + info.new_issuer + info.followup_pdfs
    ) > 0
    info["dated_candidate"] = (info.issuer_dates + info.new_issuer + info.followup_dates) > 0
    info["balance"] = (info.usable_versions + info.followup_balances) > 0
    info.to_csv(QC / "final_period_status.csv")
    x = info.query("roster")
    summary = x.groupby("ticker").agg(
        keys=("current", "size"),
        links=("catalogued", "sum"),
        pdf_keys=("matched_pdf", "sum"),
        date_keys=("dated_candidate", "sum"),
        balance_keys=("balance", "sum"),
    )
    summary.to_csv(QC / "issuer_totals.csv")
    print(summary.sum(), (summary > 0).sum())
    print(b[b.verification_status.eq("B")].groupby("financial_field").size())
    print(a[a.balance_fields > 0].fiscal_period.tolist())
    print(info.query("roster").current.value_counts())
    for r in idx.values():
        d.read(r)
    h = {
        r["sha"]
        for r in idx.values()
        if (d.CACHE / r["sha"]).open("rb").read(100).find(b"%PDF-") >= 0
    }
    prev = pd.read_csv(QC / "financial_source_inventory.csv")
    old = set(prev[prev.url.str.contains("pdf", case=False)].sha.dropna())
    print("PDF hashes", len(h), "union", len(h | old))


if __name__ == "__main__" and sys.argv[1] == "closeout":
    closeout()

if __name__ == "__main__" and sys.argv[1] == "gap":
    registry = pd.read_parquet("data/processed/financial_disclosure_registry.parquet")
    for u in registry.query(
        "ticker=='DHG' and fiscal_period=='2017Q4' and source=='CafeF index'"
    ).original_document_url:
        grab(u, True)
