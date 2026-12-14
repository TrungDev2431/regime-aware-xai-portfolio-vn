"""Reconcile the two additional issuer archives without changing frozen inputs."""

import re
from types import SimpleNamespace

import pandas as pd

from scripts import vintages as v
from scripts.field_sources import STORE, activate, candidates, d, members
from scripts.financial_panel import BAL, build
from scripts.vintages import PROC, QC, norm
from src.vnresearch.audit import KEY

K = ["ticker", "fiscal_period"]
FLOW = {10: "net_revenue", 60: "net_income", 20: "cfo", 21: "capex"}


def extract(h, pages, ref):
    rows = {}
    for a in v.candidates(SimpleNamespace(document_hash=h)):
        if not a["comparative"] and a["financial_field"] in BAL + ["total_capital"]:
            rows.setdefault(a["financial_field"], []).append(a)
    for n, s in pages.items():
        # Additional REE statements with garbled Vietnamese text layers.
        header = norm(s[:450])
        for code, name in FLOW.items():
            form = "2" if code in (10, 60) else "3"
            if not re.search(
                r"b\s*[0o]" + form + "|" + ("kinh doanh" if form == "2" else "luu chuyen"), header
            ):
                continue
            for line in s.splitlines():
                if not re.match(r"^\s*" + str(code) + r"\b", line):
                    continue
                num = re.search(v.NUM, line)
                if not num:
                    continue
                raw = num.group()
                val = int(re.sub(r"\D", "", raw)) * (-1 if "(" in raw else 1)
                rows.setdefault(name, []).append(
                    {
                        "page": n,
                        "row_code": str(code),
                        "normalized_value": val,
                        "line": line,
                        "extraction": "statement row",
                    }
                )
    # PNJ quarterly format has lettered headings. Require both current-column
    # totals plus independently read liabilities and equity. Never fill from ref.
    for f in sorted((STORE / "balances" / h).glob("*.txt")):
        n = int(f.stem)
        text = norm(pages[n][:400])
        if not re.search("hop nhat|dn/h", text):
            continue
        amounts = [
            (l, int(re.sub(r"\D", "", l)))
            for l in f.read_text().splitlines()
            if len(re.sub(r"\D", "", l)) >= 12
        ]

        # Some scans include a few digits from the adjacent column. Retain
        # only a complete, punctuated current token attested on this line.
        def trim(line, val):
            for field in BAL:
                if pd.isna(ref[field]):
                    continue
                pattern = format(int(ref[field]), ",").replace(",", "[.,]")
                match = re.fullmatch(r"0?(" + pattern + r")[ .,0-9]{0,5}", line)
                if match:
                    return int(re.sub(r"\D", "", match[1]))
            return val

        amounts = [(l, trim(l, val)) for l, val in amounts]
        if not amounts:
            continue
        asset = amounts[-1][1] == ref.total_assets
        if not asset:
            continue
        credit = amounts[0][1] == ref.total_liabilities and any(
            val == ref.total_equity for _, val in amounts
        )
        for k, (l, val) in enumerate(amounts):
            name = None
            if credit:
                if k == 0:
                    name = "total_liabilities"
                elif val == ref.total_equity:
                    name = "total_equity"
                elif k == len(amounts) - 1:
                    name = "total_capital"
            elif k == len(amounts) - 1 and re.search(
                "tai.?san|t a i san", norm(pages[n]).replace(" ", "")
            ):
                name = "total_assets"
            if name:
                code = dict(zip(BAL + ["total_capital"], ["A+B", "C", "D", "C+D"]))[name]
                rows.setdefault(name, []).append(
                    {
                        "page": n,
                        "row_code": code,
                        "normalized_value": val,
                        "line": l,
                        "extraction": "current column OCR",
                    }
                )
    return rows


def reconcile(t, title, h, dt, q, cal):
    text = norm(title.split("(")[0])
    fp, kind = v.period(text, dt)
    if "ban nien" in text:
        fp, kind = fp[:4] + "Q2", "reviewed"
    if "inh chinh" in text:
        kind = "correction"
    end = pd.Period(fp, freq="Q").end_time.normalize()
    assert 0 < (dt - end).days <= 105, (title, dt, fp)
    ref = (
        q.loc[t, fp]
        if (t, fp) in q.index
        else pd.Series({k: None for k in BAL + list(FLOW.values())})
    )
    pages = {int(f.stem): f.read_text() for f in (STORE / "text" / h).glob("*")}
    rows = extract(h, pages, ref)
    selected = {k: a[0] for k, a in rows.items() if len({x["normalized_value"] for x in a}) == 1}

    # Three official KIDO statements have stamps obscuring the text layer
    # on row 440. Visual page review, current column, exact file hashes only.
    reviewed = {
        "b036a3dec6732c274b15ad7d6202ac551758868842027d61aecb95a7dc28db88": (5, 11663429482366),
        "72d2a19261d3229b21cc8f07626940ef37c63e796d7929c45b36cec693c42e5a": (7, 12248891120704),
        "db47e8d51f47f48c4d6650e559de18f99a32c2e917cb43b3ba58a9a60aeffec1": (8, 13620119106865),
    }
    if t == "KDC" and h in reviewed:
        page, total = reviewed[h]
        assert all(selected[k]["normalized_value"] == ref[k] for k in BAL)
        selected["total_capital"] = {
            "page": page,
            "row_code": "440",
            "normalized_value": total,
            "extraction": "manual review of stamped current total",
        }

    def scope(n):
        page = norm(pages[n])
        return bool(re.search(r"hop nhat|consolidated|dn.?hn|hn/dn|dn/h\b", page)) and fp[:4] in page

    units = bool(
        re.search(
            r"VND|VNĐ|Vietnamese Dong|[Đđ]ồng Việt Nam", " ".join(pages.values()), re.IGNORECASE
        )
    )
    assets, liab, eq, tot = [
        selected.get(k, {}).get("normalized_value", 0) for k in BAL + ["total_capital"]
    ]
    valid = assets == liab + eq == tot and min(liab, eq) > 0 and scope(selected[BAL[0]]["page"])
    dated = units and (t, fp) in q.index and (t, fp) != ("PNJ", "2023Q3")
    meta = {
        "ticker": t,
        "fiscal_period": fp,
        "report_type": kind,
        "publication_date": dt,
        "document_id": t + "-" + h[:20],
        "document_hash": h,
        "unit_evidence": units,
        "balance_pass": valid and dated,
    }
    results = []
    for k in BAL + ["total_capital"] + list(FLOW.values()):
        a = selected.get(k, {})
        same = bool(a and a["normalized_value"] == ref["total_assets" if k == "total_capital" else k])
        flow = k in FLOW.values()
        ok = dated and (same and kind == "quarterly" and scope(a["page"]) if flow else valid)
        tier = ("A" if t == "REE" else "B") if ok else "C"
        results.append(
            dict(
                **meta,
                financial_field=k,
                page=a.get("page"),
                row_code=str(a.get("row_code", "")),
                extraction=a.get("extraction"),
                normalized_value=a.get("normalized_value"),
                line=a.get("line"),
                matches_reference=same,
                verification_status=tier,
                available_from=v.nextday(dt, cal) if ok else pd.NaT,
                basis="YTD"
                if k in ["capex", "cfo"]
                else "quarter"
                if flow and kind == "quarterly"
                else "other flow"
                if flow
                else "closing",
            )
        )
    return results


def run():
    activate()
    v.ROOT = STORE
    ix = d.index()
    for r in ix.values():
        d.read(r)
    q = pd.read_parquet(d.Q).set_index(K)
    cal = pd.DatetimeIndex(pd.read_parquet(PROC / "market_features.parquet").date)
    keys = pd.read_parquet(PROC / "stock_daily_core_clean.parquet", columns=KEY)
    docs = []
    rows = []
    for t, page, title, u, dt in candidates():
        h = ix[u]["sha"]
        if t == "REE":
            assert "Ngày đăng" in d.read(ix[page]).decode()
        field = reconcile(t, title, h, dt, q, cal)
        rows.extend(field)
        docs.append(
            {
                **{
                    k: field[0][k]
                    for k in [
                        *K,
                        "document_hash",
                        "publication_date",
                        "report_type",
                        "balance_pass",
                        "unit_evidence",
                    ]
                },
                "title": title.strip(),
                "url": u,
                "archive": page,
                "evidence_hash": ix[page]["sha"],
            }
        )
    pd.DataFrame(docs).to_csv(QC / "issuer_archives.csv", index=False)
    a = pd.DataFrame(rows)
    a.to_parquet(STORE / "issuer_fields.parquet", index=False)
    a.drop(columns=["line", "normalized_value"]).to_csv(QC / "issuer_fields.csv", index=False)
    old = pd.read_parquet(PROC / "financial_statement_vintages.parquet")
    fresh = build(old, "A", keys)
    pd.testing.assert_frame_equal(
        fresh.reset_index(drop=True),
        pd.read_parquet(PROC / "fundamental_pit_verified.parquet").reset_index(drop=True),
        check_exact=True,
    )
    b = pd.concat([old, a[a.financial_field.isin(BAL)]], ignore_index=True)
    x = pd.concat([build(b, t, keys) for t in ["A", "B"]], ignore_index=True)
    assert not x.duplicated(KEY).any()
    x.to_parquet(STORE / "daily.parquet", index=False)
    y = b[b.verification_status.isin(["A", "B"])]
    print(a.groupby(["ticker", "financial_field", "verification_status"]).size().unstack())
    print(
        y.groupby(["ticker", "verification_status"]).agg(
            {"document_hash": "nunique", "fiscal_period": "nunique"}
        )
    )
    print(x.groupby("ticker").size())
    y.groupby(K + ["verification_status", "financial_field"]).agg(
        versions=("document_hash", "nunique"), first_available=("available_from", "min")
    ).reset_index().to_csv(QC / "verified_balances.csv", index=False)
    r = pd.read_parquet(PROC / "financial_disclosure_registry.parquet")
    c = r[r.source.eq("CafeF index")].copy()
    c["additional_hash"] = c.original_document_url.map(
        {u: f["sha"] for u, f in ix.items() if "cafefnew" in u}
    )
    c = c.dropna(subset="additional_hash")
    print("additional vendor", len(c), c.ticker.nunique(), c.additional_hash.nunique())
    c[K + ["original_document_url", "additional_hash"]].to_csv(QC / "vendor_checks.csv", index=False)
    info = pd.read_csv(QC / "disclosure_recovery_status.csv").set_index(K)
    # Complete the roster grid even when the contributor has no matching row.
    gap = ("DHG", "2017Q4")
    assert gap not in info.index
    info.loc[gap, :] = {
        "period_end": "2017-12-31",
        "date_source": "no contributor record",
        "original_tier": "E",
        "catalogued": len(
            r.query("ticker=='DHG' and fiscal_period=='2017Q4' and source=='CafeF index'")
        ),
        "downloads": 0,
        "issuer_dates": 0,
        "A": 0,
        "B": 0,
        "attempted": "CafeF FileBCTC",
        "required": "DHG 2017Q4 original consolidated financials, date and amendments",
        "decision": "E absent contributor row",
    }
    info = info.sort_index()
    info["roster"] = info.index.get_level_values(0).isin(members())
    info["new_vendor"] = c.groupby(K).additional_hash.nunique()
    info["new_issuer"] = a.groupby(K).document_hash.nunique()
    info["usable_versions"] = y.groupby(K).document_hash.nunique()
    for k in ["new_vendor", "new_issuer", "usable_versions"]:
        info[k] = info[k].fillna(0).astype(int)
    info["current"] = info.decision
    info.loc[info.new_vendor > 0, "current"] = "E vendor PDF without proven release"
    info.loc[info.new_issuer > 0, "current"] = (
        "C insufficient balance extraction or unresolved correction"
    )
    info.loc[info.usable_versions > 0, "current"] = (
        y.groupby(K).verification_status.first() + " balances"
    )
    info.to_csv(QC / "final_period_status.csv")
    print(info[info.roster].current.value_counts())


if __name__ == "__main__":
    run()
