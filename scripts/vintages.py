"""Reconcile reports at field and version level. Keep raw extracts outside Git."""

from scripts.disclosures import (
    ROOT,
    Q,
    index,
    archive,
    fpt,
    records,
    cafe,
    listings,
    digest,
    PILOT,
    CACHE,
)
from scripts.available import QC, PROC, BASE, KEY, sha, dump
import re, json, unicodedata
import numpy as np
import pandas as pd


def norm(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()


def period(title, date):
    text = norm(title)
    y = re.findall("20[12][0-9]", text)
    year = int(y[-1]) if y else date.year
    m = re.search(r"q(?:uy|uarter)?\s*([iv]+|[1-4])", text)
    if m:
        v = m.group(1)
        return str(year) + "Q" + str({"i": 1, "ii": 2, "iii": 3, "iv": 4}.get(v, v)), "quarterly"
    if re.search("interim|6 thang|sau thang|soat xet|nien o", text):
        return f"{year}Q2", "reviewed"
    return f"{year}Q4", "annual"


def registry():
    ix = index()
    rows = []

    def add(t, source, title, web, url, fp, kind, date=None):
        r = ix.get(url, {})
        h = r.get("sha")
        p = pd.Period(fp, freq="Q") if fp else None
        rows.append(
            dict(
                ticker=t,
                issuer_id="VN:" + t,
                company_name={"HPG": "Hoa Phat Group", "FPT": "FPT Corporation"}.get(t),
                exchange="HOSE" if t in ("HPG", "FPT") else None,
                fiscal_period=fp,
                fiscal_start=(p.start_time if kind == "quarterly" else pd.Timestamp(p.year, 1, 1))
                if p
                else None,
                fiscal_end=p.end_time.normalize() if p else None,
                report_type=kind,
                consolidation_type="consolidated" if fp else None,
                audit_status={
                    "quarterly": "unreviewed candidate",
                    "annual": "annual candidate",
                    "reviewed": "reviewed candidate",
                }.get(kind),
                document_type=title,
                document_id=digest((web + url + title).encode())[:22],
                original_document_url=url,
                disclosure_announcement_url=web,
                evidence_hash=ix[web]["sha"],
                source=source,
                publication_date=date,
                publication_timestamp=None,
                publication_timezone="Asia/Ho_Chi_Minh" if date else None,
                timestamp_precision="day" if date else None,
                report_signing_date=None,
                audit_signing_date=None,
                retrieved_at=r.get("retrieved_at"),
                document_hash=h,
                local_document_path=str(CACHE / h) if h else None,
                revision_number=None,
                supersedes_document_id=None,
                verification_status="C" if date else "E",
            )
        )

    for web, url, title, s in [*archive(), *fpt()]:
        t = "FPT" if "fpt.com" in web else "HPG"
        date = pd.to_datetime(s, format="%d/%m/%Y" if t == "HPG" else "%Y-%m-%d")
        if "2015" in title or "explanation" in title or title.startswith("Công văn"):
            continue
        fp, kind = (
            period(title, date)
            if "hợp nhất" in title.lower() or "consolidated" in title.lower()
            else (None, "capital")
        )
        if fp and fp > "2024Q4":
            continue
        add(t, t + " IR", title, web, url, fp, kind, date)
    for t in sorted(pd.read_parquet(Q).ticker.unique()):
        for x in listings(t):
            if not (
                2016 <= x["Year"] <= 2024
                and "hợp nhất" in x["Name"].lower()
                and x["Quarter"] in range(1, 6)
            ):
                continue
            k = x["Quarter"]
            add(
                t,
                "CafeF index",
                x["Name"],
                cafe(t),
                x["Link"],
                f"{x['Year']}Q{min(k, 4)}",
                "annual"
                if k == 5
                else "reviewed"
                if "soát xét" in x["Name"].lower()
                else "quarterly",
            )
    for url in ix:
        if "staticfile.hsx.vn" in url or "ended-31-december-2023" in url:
            t = "HAG" if "staticfile" in url else "HPG"
            add(
                t,
                "HOSE file" if t == "HAG" else "HPG English",
                "Consolidated audited 2023",
                url,
                url,
                "2023Q4",
                "annual",
            )
    df = pd.DataFrame(rows).drop_duplicates("document_id")
    df.loc[df.document_hash.str.startswith("2a32fbc", na=False), "consolidation_type"] = (
        "separate, IR title conflict"
    )
    first = df.loc[df.document_hash.str.startswith("748af3", na=False), "document_id"].iloc[0]
    df.loc[
        df.document_hash.str.startswith("4326d8", na=False),
        ["revision_number", "supersedes_document_id"],
    ] = [1, first]
    return df


BS = {
    100: "current_assets",
    110: "cash_and_equivalents",
    111: "cash",
    140: "inventories",
    270: "total_assets",
    300: "total_liabilities",
    320: "short_term_debt",
    338: "long_term_debt",
    400: "total_equity",
    411: "share_capital",
    440: "total_capital",
}
IS = {
    10: "net_revenue",
    20: "gross_profit",
    23: "interest_expenses",
    30: "operating_profit",
    50: "profit_before_tax",
    60: "net_income",
    61: "net_income_parent",
}
CF = {20: "cfo", 30: "cfi", 40: "cff", 21: "capex"}
NUM = r"(?<![\d.,])\(?\d{1,3}(?:[.,]\d{3}){2,}\)?(?!\d)"


def candidates(row):
    for f in sorted((ROOT / "text" / row.document_hash).glob("*")):
        s = f.read_text()
        for line in s.splitlines():
            nums = list(re.finditer(NUM, line))
            if not nums:
                continue
            left = line[: nums[0].start()]
            codes = re.findall(r"(?<![.,\d])([1-4]\d\d|[1-6]\d)(?![.,\d])", left)
            if not codes:
                continue
            key = int(codes[0])
            if key in BS:
                field = BS[key]
            elif re.search("tien|cash flow", norm(left)) and key in CF:
                field = CF[key]
            elif key in IS and re.search(
                "loi nhuan|profit|doanh thu|revenue|lai vay|interest|income|thue", norm(left)
            ):
                field = IS[key]
            else:
                continue
            for k in [0, 1] if key in BS and len(nums) == 2 else [0]:
                raw = nums[k].group()
                v = int(re.sub(r"\D", "", raw)) * (-1 if "(" in raw else 1)
                yield dict(
                    financial_field=field,
                    reported_value=raw,
                    normalized_value=v,
                    page=int(f.stem),
                    row_code=key,
                    extraction=f.suffix[1:],
                    line=line.strip(),
                    comparative=bool(k),
                    currency="VND",
                    unit="candidate VND",
                    confidence="review",
                )


def nextday(d, cal):
    i = cal.searchsorted(d, side="right")
    return cal[i] if i < len(cal) else pd.NaT


def reconcile(reg, q, cal):
    rows = []
    for r in reg.dropna(subset=["document_hash", "fiscal_period"]).itertuples():
        a = pd.DataFrame(candidates(r))
        if a.empty:
            continue
        present = a[~a.comparative].drop_duplicates(["financial_field", "normalized_value"])
        vals = (
            present[~present.financial_field.duplicated(False)]
            .set_index("financial_field")
            .normalized_value.to_dict()
        )
        total = vals.get("total_assets", 0)
        headers = " ".join(p.read_text() for p in (ROOT / "text" / r.document_hash).glob("*"))
        units = bool(re.search(r"VND|VNĐ|Vietnamese Dong|[Đđ]ồng Việt Nam", headers, re.I))
        asset_page = norm(
            " ".join(
                next((ROOT / "text" / r.document_hash).glob(f"{n}.*")).read_text()
                for n in present.loc[present.financial_field.eq("total_assets"), "page"]
            )
        )
        scope = (
            bool(re.search("hop nhat|consolidated|dn.?hn|hn/dn", asset_page))
            and r.fiscal_period[:4] in asset_page
            and r.consolidation_type == "consolidated"
        )
        balances = (
            scope
            and units
            and vals.get("total_capital") == total
            and total > 0
            and total == vals.get("total_liabilities", 0) + vals.get("total_equity", 0)
            and min(vals.get("total_liabilities", 0), vals.get("total_equity", 0)) > 0
        )
        for v in a.to_dict("records"):
            fp = str(r.fiscal_end.year - 1) + "Q4" if v["comparative"] else r.fiscal_period
            key = (r.ticker, fp)
            name = v["financial_field"]
            ref = q.loc[key, name] if key in q.index else np.nan
            same = v["normalized_value"] == ref
            dated = pd.notna(r.publication_date) and r.publication_date > r.fiscal_end
            # The reference confirms extraction, never supplies a missing cell.
            status = "C" if dated else "E"
            classification = "UNVERIFIABLE" if pd.isna(ref) else "EXTRACTION_UNCERTAIN"
            if same:
                classification = (
                    "MATCHES_LATER_VINTAGE"
                    if v["comparative"] or r.report_type in ["annual", "reviewed"]
                    else "EXACT_ORIGINAL_MATCH"
                    if dated
                    else "UNVERIFIABLE"
                )
            if name in IS.values() and r.report_type != "quarterly":
                classification = "PERIOD_MISMATCH"
            if r.consolidation_type != "consolidated":
                classification = "CONSOLIDATION_MISMATCH"
            if name in CF.values() and not v["comparative"]:
                ref = q.loc[key, name] if key in q.index else np.nan
            if (
                name in ("total_assets", "total_liabilities", "total_equity")
                and balances
                and not v["comparative"]
                and vals.get(name) == v["normalized_value"]
                and dated
                and r.ticker in ("FPT", "HPG")
                and key in q.index
            ):
                status = "A" if r.ticker == "FPT" else "B"
                v.update(confidence="two totals and exact balance", unit="VND")
                if not same:
                    classification = "UNVERIFIABLE"
            rows.append(
                dict(
                    **v,
                    ticker=r.ticker,
                    fiscal_period=fp,
                    report_type=r.report_type,
                    document_id=r.document_id,
                    document_hash=r.document_hash,
                    publication_timestamp=None,
                    publication_date=r.publication_date,
                    available_from=nextday(r.publication_date, cal)
                    if status in ["A", "B"]
                    else pd.NaT,
                    revision_number=None,
                    verification_status=status,
                    classification=classification,
                    reference=ref,
                    discrepancy=v["normalized_value"] - ref,
                )
            )
    v = pd.DataFrame(rows).drop_duplicates(
        ["document_id", "financial_field", "comparative", "normalized_value"]
    )
    v = v.sort_values("available_from")
    ok = v.verification_status.isin(["A", "B"])
    groups = ["ticker", "fiscal_period", "financial_field"]
    v["available_until"] = v[ok].groupby(groups).available_from.shift(-1)
    v["observed_order"] = v[ok].groupby(groups).cumcount() + 1
    v["supersedes_document_id"] = v[ok].groupby(groups).document_id.shift()
    v.loc[~ok & (v.classification == "MATCHES_LATER_VINTAGE") & ~v.comparative, "classification"] = (
        "EXTRACTION_UNCERTAIN"
    )
    v.loc[~ok & v.verification_status.eq("E"), "currency"] = None
    prior = v[ok].groupby(groups).normalized_value.shift()
    v.loc[prior[prior.notna() & prior.ne(v.loc[ok, "normalized_value"])].index, "classification"] = (
        "RESTATED_VALUE"
    )
    v.loc[~ok & (v.classification == "EXACT_ORIGINAL_MATCH"), "classification"] = (
        "EXTRACTION_UNCERTAIN"
    )
    return v


def main():
    reg = registry()
    q = pd.read_parquet(Q).set_index(["ticker", "fiscal_period"])
    cal = pd.DatetimeIndex(pd.read_parquet(PROC / "market_features.parquet").date)
    v = reconcile(reg, q, cal)
    # Record separately the share distribution correction (not outstanding capital).
    correction = []
    for h, count, rev in [("748af3", 118367232, 0), ("4326d8", 118354395, 1)]:
        row = reg[reg.document_hash.str.startswith(h, na=False)].iloc[0]
        correction.append(
            dict(
                document_id=row.document_id,
                publication_date=row.publication_date,
                available_from=nextday(row.publication_date, cal),
                revision_number=rev,
                supersedes_document_id=row.supersedes_document_id,
                distributed=count,
                document_hash=row.document_hash,
                source=row.original_document_url,
            )
        )
    pd.DataFrame(correction).to_csv(QC / "share_correction.csv", index=False)
    for tier in ["B", "A"]:
        reg.loc[
            reg.document_id.isin(v.loc[v.verification_status == tier, "document_id"]),
            "verification_status",
        ] = tier
    reg.to_parquet(PROC / "financial_disclosure_registry.parquet", index=False)
    v.to_parquet(PROC / "financial_statement_vintages.parquet", index=False)
    reg.dropna(subset=["publication_date"]).drop(columns="local_document_path").to_csv(
        QC / "publication_date_evidence.csv", index=False
    )
    print(reg.groupby(["source", "verification_status"]).size())
    print(
        v.query("verification_status in ['A','B']")
        .groupby(["ticker", "fiscal_period"])
        .size()
        .to_string()
    )


if __name__ == "__main__":
    main()
