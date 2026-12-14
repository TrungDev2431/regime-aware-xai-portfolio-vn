"""Date-only disclosure availability and capital reconciliation on the frozen calendar."""

from scripts.vintages import PROC, QC, Q, ROOT, nextday, pd, np
from scripts.disclosures import PILOT, records
from scripts.available import BASE, KEY, dump

BAL = ["total_assets", "total_liabilities", "total_equity"]


def build(v, tier, keys):
    s = v[v.verification_status.eq(tier) & v.available_from.notna()].copy()
    ids = [
        "ticker",
        "publication_date",
        "available_from",
        "document_id",
        "document_hash",
        "fiscal_period",
    ]
    a = (
        s.pivot(index=ids, columns="financial_field", values="normalized_value")
        .reset_index()
        .dropna(subset=BAL)
    )
    a["period_end"] = pd.PeriodIndex(a.fiscal_period, freq="Q").to_timestamp(how="end").normalize()
    a = a.sort_values(["available_from", "period_end"])
    # A late amendment to an older period cannot displace a more recent balance.
    a = a[a.period_end.eq(a.groupby("ticker").period_end.cummax())].drop_duplicates(
        ["ticker", "available_from"], keep="last"
    )
    z = pd.merge_asof(
        keys.sort_values("date"),
        a,
        left_on="date",
        right_on="available_from",
        by="ticker",
        direction="backward",
    )
    z = z[(z.date - z.period_end).dt.days.between(1, 185)].copy()
    assert z.publication_date.lt(z.date).all()
    z["log_assets"] = np.log(z.total_assets)
    z["leverage"] = z.total_liabilities / z.total_assets
    z["formula"] = "ln(270 VND), 300 / 270"
    z["tier"] = tier
    return z


def multiples(price, shares, earnings, book):
    cap = (price * shares).where(price.gt(0) & shares.gt(0))
    return pd.DataFrame(
        dict(
            market_cap=cap,
            PE=cap / earnings.where(earnings > 0),
            earnings_yield=earnings / cap,
            PB=cap / book.where(book > 0),
            book_to_market=book / cap,
        )
    )


def valuations(r, cal):
    # Manual transcription of bilingual notices, rows 02,03,04. Page 2 for correction source.
    rows = []
    for prefix, prev, delta, after, kind in [
        ("d700f4", 1104331622, 165637253, 1269968875, "stock dividend"),
        ("e5ed34", 1269968875, 190479191, 1460448066, "capital increase"),
        ("6363bd", 1460448066, 10621117, 1471069183, "ESOP"),
    ]:
        doc = r[r.document_hash.str.startswith(prefix, na=False)].iloc[0]
        assert prev + delta == after
        rows.append(
            dict(
                ticker="FPT",
                before=prev,
                issued=delta,
                shares_outstanding=after,
                treasury_shares=0,
                effective_from=pd.NaT,
                effective_until=pd.NaT,
                known_from=nextday(doc.publication_date, cal),
                announcement=doc.publication_date,
                event_type=kind,
                source_document=doc.original_document_url,
                document_hash=doc.document_hash,
                page="1–2",
                verification_status="verified voting shares at announcement only",
            )
        )
    s = pd.DataFrame(rows)
    s.to_parquet(PROC / "shares_outstanding_history.parquet", index=False)
    daily = pd.read_parquet(Q.parent / "valuation_pit.parquet")
    assert len(daily) == 87698 and daily.date_source.eq("regulatory_lag").all()
    # Recompute every arithmetic identity separately from the strict screen.
    b = multiples(
        daily.close_unadjusted, daily.shares_outstanding, daily.net_income_ttm, daily.total_equity
    )
    b["enterprise_value"] = (
        b.market_cap + daily.total_debt - daily.cash_and_equivalents.fillna(0)
    ).where(daily.statement_type == "corporate")
    b["EV_EBITDA"] = b.enterprise_value / daily.ebitda_ttm.where(daily.ebitda_ttm > 0)
    b["PS"] = b.market_cap / daily.net_revenue_ttm.where(daily.net_revenue_ttm > 0)
    b["sales_to_price"] = daily.net_revenue_ttm / b.market_cap
    b["FCF_yield"] = daily.free_cash_flow_ttm / b.market_cap
    audit = daily[KEY].copy()
    for k in b:
        audit[k] = np.select(
            [b[k].isna(), daily[k].isna(), np.isclose(b[k], daily[k], rtol=1e-10, atol=1e-10)],
            ["undefined", "vendor masked", "match"],
            "different",
        )
    audit["exclusion"] = (
        "D: constructed accounting dates, no independently verified effective share interval"
    )
    audit.to_parquet(ROOT / "daily_valuation_audit.parquet", index=False)
    audit["year"] = audit.date.dt.year
    stats = audit.groupby(["ticker", "year"]).size().to_frame("rows")
    for k in b:
        for label in ["match", "undefined", "vendor masked", "different"]:
            stats[k + "_" + label] = audit[k].eq(label).groupby([audit.ticker, audit.year]).sum()
    stats["reason"] = audit.exclusion.iloc[0]
    stats.to_csv(QC / "valuation_verification.csv")
    assert (audit.market_cap == "match").sum() == 86188
    b[KEY] = daily[KEY]
    b.iloc[:0].to_parquet(PROC / "valuation_pit_verified.parquet", index=False)
    s["lagged_vendor_shares_on_next_session"] = s.known_from.map(
        daily.query("ticker=='FPT'").set_index("date").shares_outstanding
    )
    s.to_csv(QC / "shares_outstanding_reconciliation.csv", index=False)
    return len(daily)


def run():
    r = pd.read_parquet(PROC / "financial_disclosure_registry.parquet")
    v = pd.read_parquet(PROC / "financial_statement_vintages.parquet")
    cal = pd.DatetimeIndex(pd.read_parquet(PROC / "market_features.parquet").date)
    keys = pd.read_parquet(PROC / "stock_daily_core_clean.parquet", columns=KEY)
    n = valuations(r, cal)
    verified = build(v, "A", keys)
    conservative = build(v, "B", keys)
    verified.to_parquet(PROC / "fundamental_pit_verified.parquet", index=False)
    conservative.to_parquet(PROC / "fundamental_pit_conservative.parquet", index=False)
    verified[
        KEY
        + [
            "tier",
            "document_id",
            "document_hash",
            "fiscal_period",
            "publication_date",
            "available_from",
            "log_assets",
            "leverage",
            "formula",
        ]
    ].to_parquet(PROC / "fundamental_features_verified.parquet", index=False)
    d = pd.read_parquet(BASE / "design.parquet", columns=KEY + ["monthly"])
    d["year"] = d.date.dt.year
    for data, k in [(verified, "A"), (conservative, "B")]:
        d = d.merge(
            data[KEY + ["log_assets", "leverage"]].rename(
                columns={"log_assets": k + "_assets", "leverage": k + "_leverage"}
            ),
            how="left",
            validate="1:1",
        )
    d["rows"] = 1
    d["split"] = np.where(
        d.year < 2021, "initial train", np.where(d.monthly, "monthly score", "other")
    )
    for k in ["ticker", "year"]:
        d.groupby([k, "split"])[
            ["rows", "A_assets", "A_leverage", "B_assets", "B_leverage"]
        ].count().to_csv(QC / f"fundamental_coverage_by_{k}.csv")
    d.groupby(["ticker", "year", "split"])[
        ["rows", "A_assets", "A_leverage", "B_assets", "B_leverage"]
    ].count().to_csv(QC / "financial_fold_coverage.csv")
    q = pd.read_parquet(Q)
    info = q[["ticker", "fiscal_period", "period_end", "date_source"]].copy()
    info["original_tier"] = "D"
    idx = ["ticker", "fiscal_period"]
    for label, mask in [
        ("catalogued", r.source.eq("CafeF index")),
        ("downloads", r.document_hash.notna()),
        ("issuer_dates", r.publication_date.notna()),
        ("A", r.verification_status.eq("A")),
        ("B", r.verification_status.eq("B")),
    ]:
        info = info.join(r[mask].groupby(idx).size().rename(label), on=idx)
        info[label] = info[label].fillna(0).astype(int)
    info["attempted"] = "CafeF FileBCTC + contributor raw and summaries"
    info.loc[info.issuer_dates.gt(0), "attempted"] += " + issuer IR"
    info["required"] = (
        info.ticker
        + " "
        + info.fiscal_period
        + " consolidated quarterly filing + dated publication notice and any amendments"
    )
    info["decision"] = np.select(
        [
            info.A.gt(0),
            info.B.gt(0),
            info.issuer_dates.gt(0),
            info.downloads.gt(0),
            info.catalogued.gt(0),
        ],
        [
            "A balance only",
            "B balance only",
            "C date only, insufficient verified balance rows",
            "E copy lacks linked publication date",
            "E index lacks historical release date",
        ],
        "E no identified consolidated listing",
    )
    info.to_csv(QC / "disclosure_recovery_status.csv", index=False)
    r[
        [
            "ticker",
            "fiscal_period",
            "document_id",
            "report_type",
            "original_document_url",
            "source",
            "document_hash",
            "verification_status",
        ]
    ].to_csv(QC / "financial_vintage_reconciliation.csv", index=False)
    # Keep monetary extracts local, export discrepancies and source locators.
    v[
        [
            "ticker",
            "fiscal_period",
            "document_id",
            "page",
            "row_code",
            "financial_field",
            "comparative",
            "classification",
            "verification_status",
            "discrepancy",
            "confidence",
        ]
    ].to_csv(QC / "field_level_verification.csv", index=False)
    jobs = pd.DataFrame(records())
    jobs.drop(columns=["error"], errors="ignore").to_csv(
        QC / "financial_source_inventory.csv", index=False
    )
    pilot = info[info.ticker.isin(PILOT)]
    summary = dict(
        fiscal=len(info),
        daily=n,
        assumed=len(info),
        decisions=info.decision.value_counts().to_dict(),
        strict_days=len(verified),
        conservative_days=len(conservative),
        documents=r.verification_status.value_counts().to_dict(),
        pilot_periods=len(pilot),
        pilot_downloaded=int((pilot.downloads > 0).sum()),
        pilot_dated=int((pilot.issuer_dates > 0).sum()),
        pilot_balance=int(((pilot.A + pilot.B) > 0).sum()),
        retrieved_pdf_hashes=jobs[jobs.url.str.contains("pdf", case=False)].sha.nunique(),
        request_seconds=jobs.seconds.sum(),
    )
    dump(QC / "fundamental_pit_qc.json", summary)
    print(summary)


if __name__ == "__main__":
    run()
