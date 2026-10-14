from pathlib import Path

import yaml

# ROOT is the PROJECT directory, assuming this file is in src/fundamental/
ROOT = Path(__file__).resolve().parent.parent.parent

RAW_DIR = ROOT / "data" / "raw_external" / "fundamentals"
INTERIM_DIR = ROOT / "data" / "interim"
PROCESSED_DIR = ROOT / "data" / "processed"
QC_DIR = ROOT / "qc"

def load_config():
    config_path = ROOT / "config" / "fundamental.yaml"
    if not config_path.exists():
        return {}
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
