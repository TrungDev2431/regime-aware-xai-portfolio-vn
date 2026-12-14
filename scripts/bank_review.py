"""Reconcile visually checked bank totals in millions without assigning dates."""

from scripts.vintages import pd, Q, ROOT, PROC, QC


def review():
    r = pd.read_parquet(PROC / "financial_disclosure_registry.parquet")
    q = pd.read_parquet(Q).set_index(["ticker", "fiscal_period"])
    rows = []
    for t, h, raw in [("VCB", "1ddc90", "1.839.613.198"), ("TCB", "2cebe7", "849.482.012")]:
        doc = r[(r.ticker == t) & r.document_hash.str.startswith(h, na=False)].iloc[0]
        text = (ROOT / "text" / doc.document_hash / "9.ocr").read_text()
        assert raw in text and "triệu" in text.lower()
        value = int(raw.replace(".", "")) * 1000000
        discrepancy = value - q.loc[(t, "2023Q4"), "total_assets"]
        rows.append(
            dict(
                ticker=t,
                fiscal_period="2023Q4",
                document_id=doc.document_id,
                document_hash=doc.document_hash,
                source=doc.original_document_url,
                page=9,
                financial_field="total_assets",
                unit="million VND",
                reported_value=raw,
                normalized_value=value,
                discrepancy=discrepancy,
                tier="E",
                reason="Audited copy, no verified dissemination date",
            )
        )
    a = pd.DataFrame(rows)
    a.to_parquet(ROOT / "bank_review.parquet", index=False)
    a.drop(columns=["reported_value", "normalized_value"]).to_csv(QC / "bank_review.csv", index=False)


if __name__ == "__main__":
    review()
