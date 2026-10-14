import hashlib
import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


def file_sha256(path: Path | str) -> str:
    """Calculate SHA-256 hash of a file."""
    path = Path(path)
    if not path.exists():
        return ""
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hasher.update(chunk)
    return hasher.hexdigest()

def write_parquet(df: pd.DataFrame, path: Path | str, metadata: dict | None = None) -> None:
    """Write DataFrame to parquet with optional metadata."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    table = pa.Table.from_pandas(df)
    if metadata:
        # Convert dict to string dictionary for metadata
        str_meta = {k.encode(): str(v).encode() for k, v in metadata.items()}
        existing_meta = table.schema.metadata or {}
        existing_meta.update(str_meta)
        table = table.replace_schema_metadata(existing_meta)
        
    pq.write_table(table, path)

def read_parquet(path: Path | str) -> pd.DataFrame:
    """Read parquet file into DataFrame."""
    return pd.read_parquet(path)

def safe_write_raw(df: pd.DataFrame, path: Path | str) -> None:
    """Write raw data, raising an error if it already exists to maintain immutability."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"Raw file {path} already exists. Raw files are immutable.")
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)

def append_manifest(path: Path | str, record: dict) -> None:
    """Append a record to a JSON manifest file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            try:
                manifest = json.load(f)
            except json.JSONDecodeError:
                manifest = []
    else:
        manifest = []
        
    manifest.append(record)
    
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
