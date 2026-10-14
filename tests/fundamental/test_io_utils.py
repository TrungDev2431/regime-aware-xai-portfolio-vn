
import pandas as pd
import pytest

from src.fundamental.io_utils import (
    file_sha256,
    read_parquet,
    safe_write_raw,
    write_parquet,
)


def test_parquet_roundtrip_with_metadata(tmp_path):
    df = pd.DataFrame({"A": [1, 2], "B": ["x", "y"]})
    path = tmp_path / "test.parquet"
    meta = {"source": "test", "version": "1.0"}
    
    write_parquet(df, path, metadata=meta)
    
    df_read = read_parquet(path)
    pd.testing.assert_frame_equal(df, df_read)
    
    # Check if metadata exists (read via pyarrow)
    import pyarrow.parquet as pq
    schema = pq.read_schema(path)
    read_meta = {k.decode(): v.decode() for k, v in schema.metadata.items()}
    assert read_meta.get("source") == "test"
    assert read_meta.get("version") == "1.0"

def test_safe_write_raw(tmp_path):
    df = pd.DataFrame({"A": [1]})
    path = tmp_path / "raw.parquet"
    
    # First write should succeed
    safe_write_raw(df, path)
    assert path.exists()
    
    # Second write should fail
    with pytest.raises(FileExistsError):
        safe_write_raw(df, path)

def test_file_sha256(tmp_path):
    path = tmp_path / "test.txt"
    path.write_text("hello world")
    
    hash1 = file_sha256(path)
    hash2 = file_sha256(path)
    
    assert hash1 == hash2
    assert len(hash1) == 64
    
    path.write_text("hello world 2")
    hash3 = file_sha256(path)
    assert hash1 != hash3
