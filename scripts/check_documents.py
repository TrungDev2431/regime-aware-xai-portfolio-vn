"""Verify local source bytes and their URL provenance without network access."""

from pathlib import Path
import csv
import hashlib


def verify():
    documents = set()
    for store, inventory in [("v2", "financial_source_inventory"), ("field", "field_requests")]:
        with Path(f"qc/{inventory}.csv").open() as f:
            records = {row["sha"] for row in csv.DictReader(f) if row["url"] and row["sha"]}
        paths = list(Path(f"data/recovery/{store}/objects").iterdir())
        print(store, len(records), len(paths))
        assert {p.name for p in paths} == records
        for path in paths:
            with path.open("rb") as f:
                assert hashlib.file_digest(f, "sha256").hexdigest() == path.name, path
                f.seek(0)
                if b"%PDF-" in f.read(1024):
                    assert path.name in records, path
                    documents.add(path.name)
        print("Unique PDFs through", store, len(documents))
    assert len(documents) == 426


if __name__ == "__main__":
    verify()
