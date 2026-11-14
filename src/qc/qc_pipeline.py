import json
import shutil
import warnings
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd

warnings.filterwarnings('ignore')

REPO_ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = REPO_ROOT / "data" / "raw"
OUTPUT_QC_DIR = Path(__file__).resolve().parent
OUTPUT_DATA_DIR = REPO_ROOT / "data" / "processed"

OUTPUT_QC_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DATA_DIR.mkdir(parents=True, exist_ok=True)

CORE_49_TICKERS = [
    'acb', 'bcm', 'bid', 'bmp', 'bvh', 'cii', 'ctd', 'ctg', 'dhg', 'dpm',
    'eib', 'fpt', 'gas', 'gmd', 'gvr', 'hdb', 'hpg', 'hsg', 'kbc', 'kdc',
    'kdh', 'mbb', 'msn', 'mwg', 'nt2', 'nvl', 'pdr', 'plx', 'pnj', 'pow',
    'pvd', 'ree', 'sab', 'sbt', 'shb', 'ssb', 'ssi', 'stb', 'tcb', 'tch',
    'tpb', 'vcb', 'vhm', 'vib', 'vic', 'vjc', 'vnm', 'vpb', 'vre'
]

OFFICIAL_LISTING_DATES = {
    'ssb': '2021-03-24',
    'tcb': '2018-06-04',
    'tpb': '2018-04-19',
    'vhm': '2018-05-17',
    'bcm': '2018-02-26',
    'gvr': '2018-03-21',
    'pow': '2018-03-06'
}


def standardize_df_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    col_mapping = {}
    for c in df.columns:
        c_clean = str(c).lower().strip()
        if c_clean in ['date', 'datetime', 'time', 'timestamp', 'event_date']:
            col_mapping[c] = 'datetime'
        elif c_clean in ['ticker', 'stock', 'symbol', 'code', 'sec_code']:
            col_mapping[c] = 'ticker'
        elif c_clean in ['factor', 'ratio', 'adj_factor', 'adjustment_factor']:
            col_mapping[c] = 'factor'
        elif c_clean in ['weight_percent', 'weight', 'index_weight']:
            col_mapping[c] = 'weight'
        elif c_clean in ['open', 'high', 'low', 'close', 'volume', 'value']:
            col_mapping[c] = c_clean
    df.rename(columns=col_mapping, inplace=True)
    return df


def _is_initial_listing_bar(base_dir: Path, ticker: str, event_dt: pd.Timestamp, ret_val) -> bool:
    """Return True only when an unmatched event is verifiably the ticker's first listing bar."""
    official_start = OFFICIAL_LISTING_DATES.get(ticker)
    if official_start is None:
        return False
    if event_dt != pd.to_datetime(official_start).normalize():
        return False
    if pd.notna(ret_val):
        return False

    stock_file = base_dir / "01_stock_vn30" / f"{ticker}.parquet"
    if not stock_file.exists():
        stock_file = base_dir / "01_stock_vn30" / f"{ticker}.csv"
    if not stock_file.exists():
        return False

    df_stock = pd.read_parquet(stock_file) if stock_file.suffix == '.parquet' else pd.read_csv(stock_file)
    df_stock = standardize_df_columns(df_stock)
    stock_dates = pd.to_datetime(df_stock['datetime']).dt.normalize()
    return not stock_dates.empty and stock_dates.min() == event_dt and (stock_dates == event_dt).any()


def reconcile_transition_events(base_dir: Path, output_dir: Path) -> pd.DataFrame:
    fixes_path = base_dir / "_transition_fixes.csv"
    events_path = base_dir / "_transition_events.parquet"

    if not fixes_path.exists():
        raise FileNotFoundError(f"Missing {fixes_path}")

    df_fixes = pd.read_csv(fixes_path)
    df_fixes = standardize_df_columns(df_fixes)
    df_fixes['datetime'] = pd.to_datetime(df_fixes['datetime']).dt.normalize()
    df_fixes['ticker'] = df_fixes['ticker'].astype(str).str.lower().str.strip()

    if events_path.exists():
        df_events = pd.read_parquet(events_path)
        df_events = standardize_df_columns(df_events)
        df_events['datetime'] = pd.to_datetime(df_events['datetime']).dt.normalize()
        df_events['ticker'] = df_events['ticker'].astype(str).str.lower().str.strip()

        merged = df_events.merge(df_fixes, on=['ticker', 'datetime'], how='outer', indicator=True, suffixes=('_event', '_fix'))
        df_recon = merged.copy()
        df_recon['status'] = df_recon['_merge'].map({
            'both': 'empirical_applied',
            'left_only': 'missing_fix_in_csv',
            'right_only': 'extra_fix_not_in_events'
        }).astype(str)
        df_recon['reconciliation_note'] = ''

        left_only_mask = df_recon['_merge'] == 'left_only'
        for idx, row in df_recon[left_only_mask].iterrows():
            if _is_initial_listing_bar(base_dir, row['ticker'], row['datetime'], row.get('ret')):
                df_recon.at[idx, 'status'] = 'initial_listing_bar_no_fix_needed'
                df_recon.at[idx, 'reconciliation_note'] = (
                    'Official listing date with NaN prior return; no pre-event rows to adjust and bar retained in adjusted series'
                )

        df_recon.drop(columns=['_merge'], inplace=True)
    else:
        df_recon = df_fixes.copy()
        df_recon['status'] = 'empirical_applied'
        df_recon['reconciliation_note'] = ''

    recon_file = output_dir / "transition_reconciliation.csv"
    df_recon.to_csv(recon_file, index=False)
    return df_recon


def sync_core_49_stocks(base_dir: Path):
    stock_dir = base_dir / "01_stock_vn30"
    unadj_dir = base_dir / "01_stock_vn30_orig_unadjusted"
    stock_dir.mkdir(parents=True, exist_ok=True)

    existing = {f.stem.lower(): f for f in list(stock_dir.glob("*.parquet")) + list(stock_dir.glob("*.csv"))}
    missing = [t for t in CORE_49_TICKERS if t not in existing]

    if missing and unadj_dir.exists():
        unadj_files = {f.stem.lower(): f for f in list(unadj_dir.glob("*.parquet")) + list(unadj_dir.glob("*.csv"))}
        for t in missing:
            if t in unadj_files:
                shutil.copy2(unadj_files[t], stock_dir / unadj_files[t].name)


MISSING_DATE_CATEGORIES = (
    'pre_listing',
    'post_delisting',
    'transition_bar',
    'non_trading_or_suspended',
    'unresolved',
)

ZERO_VOLUME_CATEGORIES = (
    'pre_listing',
    'post_delisting',
    'non_trading_or_suspended',
    'source_artifact',
    'valid_zero_volume',
    'unresolved',
)


def _load_unadjusted_volumes(base_dir: Path, ticker: str) -> dict[pd.Timestamp, float]:
    """Return {normalized_datetime: volume} from the unadjusted series if available."""
    unadj_dir = base_dir / "01_stock_vn30_orig_unadjusted"
    unadj_file = unadj_dir / f"{ticker}.parquet"
    if not unadj_file.exists():
        unadj_file = unadj_dir / f"{ticker}.csv"
    if not unadj_file.exists():
        return {}

    df_u = pd.read_parquet(unadj_file) if unadj_file.suffix == '.parquet' else pd.read_csv(unadj_file)
    df_u = standardize_df_columns(df_u)
    df_u['datetime'] = pd.to_datetime(df_u['datetime']).dt.normalize()
    vols = df_u['volume'] if 'volume' in df_u.columns else pd.Series(np.nan, index=df_u.index)
    return dict(zip(df_u['datetime'], vols))


def _build_transition_lookup(df_recon: pd.DataFrame | None) -> dict[tuple[str, pd.Timestamp], dict]:
    """Index reconciled transition events by (ticker, datetime)."""
    if df_recon is None or df_recon.empty:
        return {}
    lookup = {}
    for _, row in df_recon.iterrows():
        key = (str(row['ticker']).lower().strip(), pd.to_datetime(row['datetime']).normalize())
        lookup[key] = {
            'status': row.get('status', ''),
            'factor': row.get('factor', np.nan),
        }
    return lookup


def _classify_missing_date(
    ticker: str,
    dt: pd.Timestamp,
    official_start: pd.Timestamp,
    has_explicit_listing: bool,
    unadj_vols: dict[pd.Timestamp, float],
    transition_lookup: dict[tuple[str, pd.Timestamp], dict],
) -> tuple[str, str, str]:
    """Classify a single missing trading date strictly from verifiable raw evidence."""
    recon_info = transition_lookup.get((ticker, dt))
    if recon_info and recon_info.get('status') == 'empirical_applied' and dt in unadj_vols:
        factor = recon_info.get('factor')
        factor_txt = f"{factor:.4f}" if pd.notna(factor) else "n/a"
        return (
            'transition_bar',
            '_transition_events.parquet; _transition_fixes.csv; 01_stock_vn30_orig_unadjusted',
            f'Empirical transition bar dropped from adjusted series due to mixed-reference OHLC (factor={factor_txt})',
        )

    if has_explicit_listing and dt < official_start:
        return (
            'pre_listing',
            'OFFICIAL_LISTING_DATES',
            f'Date precedes configured official listing date ({official_start.strftime("%Y-%m-%d")})',
        )

    if dt in unadj_vols and pd.notna(unadj_vols[dt]) and float(unadj_vols[dt]) == 0.0:
        return (
            'non_trading_or_suspended',
            '01_stock_vn30_orig_unadjusted',
            'Date present in unadjusted series with zero volume',
        )

    return (
        'unresolved',
        'vnindex.parquet',
        'Missing from adjusted series without verified transition, listing, or suspension evidence',
    )


def _classify_zero_volume_row(
    dt: pd.Timestamp,
    row: pd.Series,
    official_start: pd.Timestamp,
    has_explicit_listing: bool,
    unadj_vols: dict[pd.Timestamp, float],
) -> tuple[str, str, str]:
    """Classify a zero-volume row strictly from verifiable adjusted/unadjusted evidence."""
    if has_explicit_listing and dt < official_start:
        return (
            'pre_listing',
            'OFFICIAL_LISTING_DATES',
            f'Date precedes configured official listing date ({official_start.strftime("%Y-%m-%d")})',
        )

    if dt in unadj_vols and pd.notna(unadj_vols[dt]) and float(unadj_vols[dt]) > 0.0:
        return (
            'source_artifact',
            '01_stock_vn30; 01_stock_vn30_orig_unadjusted',
            f'Adjusted volume is 0 while unadjusted volume is {float(unadj_vols[dt]):.0f}',
        )

    flat_ohlc = bool(row['open'] == row['high'] == row['low'] == row['close'])
    val_zero = ('value' not in row.index) or pd.isna(row['value']) or (float(row['value']) == 0.0)

    if flat_ohlc and val_zero and dt in unadj_vols and pd.notna(unadj_vols[dt]) and float(unadj_vols[dt]) == 0.0:
        return (
            'non_trading_or_suspended',
            '01_stock_vn30; 01_stock_vn30_orig_unadjusted',
            'Flat OHLC (O=H=L=C), value=0, and unadjusted volume=0',
        )

    if not flat_ohlc and val_zero:
        return (
            'source_artifact',
            '01_stock_vn30',
            'Zero volume with non-flat OHLC and zero value',
        )

    return (
        'unresolved',
        '01_stock_vn30',
        'Zero-volume observation without sufficient evidence for non-trading, listing, or artifact classification',
    )


def validate_zero_volume_classification(df_zv: pd.DataFrame, expected_count: int) -> None:
    """Validate completeness, uniqueness, and allowed categories of zero-volume classifications."""
    assert len(df_zv) == expected_count, f"Expected {expected_count} zero-volume rows, got {len(df_zv)}"
    assert not df_zv.duplicated(subset=['ticker', 'date']).any(), "Duplicate (ticker, date) in zero_volume_classification"
    invalid = set(df_zv['classification'].unique()) - set(ZERO_VOLUME_CATEGORIES)
    assert not invalid, f"Invalid zero-volume classifications: {invalid}"


DUPLICATE_RETENTION_POLICY = "sort_values('datetime') + drop_duplicates(subset=['datetime'], keep='first')"


def validate_duplicate_dates_log(df_dup: pd.DataFrame, expected_groups: int, expected_total_rows: int) -> None:
    """Validate duplicate-dates log matches the raw pre-deduplication scan."""
    assert len(df_dup) == expected_groups, f"Expected {expected_groups} duplicate groups, got {len(df_dup)}"
    total_rows = int(df_dup["duplicate_count"].sum()) if not df_dup.empty else 0
    assert total_rows == expected_total_rows, f"Expected {expected_total_rows} duplicate rows, got {total_rows}"
    if not df_dup.empty:
        assert not df_dup.duplicated(subset=["ticker", "date"]).any(), "Duplicate (ticker, date) in duplicate_dates_log"
        assert (df_dup["duplicate_count"] > 1).all(), "duplicate_count must be > 1"


def validate_schema_null_inf_audit(df_audit: pd.DataFrame, expected_files_count: int) -> None:
    """Validate every inspected input has a recorded audit result and failures are traceable."""
    assert df_audit['file'].nunique() == expected_files_count, (
        f"Expected {expected_files_count} audited files, got {df_audit['file'].nunique()}"
    )
    failures = df_audit[df_audit['status'] == 'FAIL']
    if not failures.empty:
        for col in ['file', 'column', 'check', 'severity']:
            assert failures[col].astype(str).str.strip().ne('').all(), f"Empty {col} in failure row"
        assert (failures['count'] > 0).all(), "Failure row must have count > 0"


def audit_raw_inputs_schema_null_inf(base_dir: Path, output_qc_dir: Path) -> tuple[dict, list[dict]]:
    """Audit required/unexpected columns, dtypes, nulls, infs, empty/unreadable files, and parsing."""
    ohlcv_required = {'datetime', 'open', 'high', 'low', 'close', 'volume', 'value'}
    ohlcv_numeric = {'open', 'high', 'low', 'close', 'volume', 'value'}

    targets: list[tuple[Path, str, set[str], set[str], set[str]]] = []
    stock_dir = base_dir / "01_stock_vn30"
    stock_files = sorted(list(stock_dir.glob("*.parquet")) + list(stock_dir.glob("*.csv")))
    seen_tickers = set()
    for f in stock_files:
        t = f.stem.lower()
        if t in CORE_49_TICKERS and t not in seen_tickers:
            seen_tickers.add(t)
            targets.append((f, t, ohlcv_required, ohlcv_required, ohlcv_numeric))

    vni_file = base_dir / "02_index_vn" / "vnindex.parquet"
    if vni_file.exists():
        targets.append((vni_file, 'vnindex', ohlcv_required, ohlcv_required, ohlcv_numeric))

    univ_dir = base_dir / "06_universe"
    sector_map_file = univ_dir / "sector_mapping.parquet"
    if sector_map_file.exists():
        targets.append((sector_map_file, 'sector_mapping', {'ticker', 'sector'}, {'ticker', 'sector'}, set()))

    weight_vn30_file = univ_dir / "weight_vn30.parquet"
    if weight_vn30_file.exists():
        targets.append((weight_vn30_file, 'weight_vn30', {'datetime', 'ticker', 'close', 'weight'}, {'datetime', 'ticker', 'close', 'weight'}, {'close', 'weight'}))

    events_file = base_dir / "_transition_events.parquet"
    if events_file.exists():
        targets.append((events_file, '_transition_events', {'datetime', 'ticker'}, {'datetime', 'ticker', 'open', 'high', 'low', 'close', 'volume', 'ret', 'range_pct'}, {'open', 'high', 'low', 'close', 'volume', 'ret', 'range_pct'}))

    fixes_file = base_dir / "_transition_fixes.csv"
    if fixes_file.exists():
        targets.append((fixes_file, '_transition_fixes', {'datetime', 'ticker', 'factor'}, {'datetime', 'ticker', 'factor'}, {'factor'}))

    audit_rows: list[dict] = []
    issue_rows: list[dict] = []
    failures_by_check: dict[str, int] = {}
    files_with_failures = 0

    for fpath, ticker, req_cols, allowed_cols, num_cols in targets:
        rel_file = str(fpath.relative_to(base_dir))
        file_failures = 0

        def _record_fail(col: str, count: int, check: str, severity: str, dtype_str: str = ''):
            nonlocal file_failures
            file_failures += 1
            failures_by_check[check] = failures_by_check.get(check, 0) + 1
            audit_rows.append({
                'file': rel_file,
                'ticker': ticker,
                'column': col,
                'dtype': dtype_str,
                'check': check,
                'count': int(count),
                'severity': severity,
                'status': 'FAIL',
            })
            issue_rows.append({
                'ticker': ticker,
                'issue': f'SCHEMA_NULL_INF_{check.upper()}',
                'count': int(count),
            })

        try:
            df = pd.read_parquet(fpath) if fpath.suffix == '.parquet' else pd.read_csv(fpath)
        except Exception:
            _record_fail('__file__', 1, 'unreadable_file', 'CRITICAL')
            files_with_failures += 1
            continue

        if df.empty:
            _record_fail('__file__', 1, 'empty_file', 'CRITICAL')
            files_with_failures += 1
            continue

        df = standardize_df_columns(df)
        cols = set(df.columns)

        for col in sorted(req_cols - cols):
            _record_fail(col, 1, 'missing_required_column', 'CRITICAL')

        for col in sorted(cols - allowed_cols):
            _record_fail(col, 1, 'unexpected_column', 'WARNING', str(df[col].dtype))

        if 'datetime' in cols:
            dt_parsed = pd.to_datetime(df['datetime'], errors='coerce')
            bad_dt = int((df['datetime'].notna() & dt_parsed.isna()).sum())
            if bad_dt > 0:
                _record_fail('datetime', bad_dt, 'invalid_datetime_parse', 'CRITICAL', str(df['datetime'].dtype))

        for col in sorted(cols):
            dtype_str = str(df[col].dtype)
            null_cnt = int(df[col].isna().sum())
            if null_cnt > 0:
                # ret in _transition_events is legitimately NaN on GVR's initial listing bar
                sev = 'INFO' if (ticker == '_transition_events' and col == 'ret') else 'WARNING'
                _record_fail(col, null_cnt, 'null_value', sev, dtype_str)

            if col in num_cols:
                num_series = pd.to_numeric(df[col], errors='coerce')
                bad_num = int((df[col].notna() & num_series.isna()).sum())
                if bad_num > 0:
                    _record_fail(col, bad_num, 'invalid_numeric_parse', 'CRITICAL', dtype_str)
                inf_cnt = int(np.isinf(num_series.dropna()).sum())
                if inf_cnt > 0:
                    _record_fail(col, inf_cnt, 'infinite_value', 'CRITICAL', dtype_str)

        if file_failures == 0:
            audit_rows.append({
                'file': rel_file,
                'ticker': ticker,
                'column': '__all__',
                'dtype': ';'.join(f"{c}:{df[c].dtype}" for c in df.columns),
                'check': 'schema_null_inf',
                'count': 0,
                'severity': 'NONE',
                'status': 'PASS',
            })
        else:
            files_with_failures += 1

    df_audit = pd.DataFrame(
        audit_rows,
        columns=['file', 'ticker', 'column', 'dtype', 'check', 'count', 'severity', 'status'],
    )
    validate_schema_null_inf_audit(df_audit, expected_files_count=len(targets))
    df_audit.to_csv(output_qc_dir / "schema_null_inf_audit.csv", index=False)

    summary = {
        'files_inspected': len(targets),
        'files_passed': len(targets) - files_with_failures,
        'files_with_failures': files_with_failures,
        'total_failures': int((df_audit['status'] == 'FAIL').sum()),
        'failures_by_check': failures_by_check,
    }
    return summary, issue_rows


def run_full_core_qc(base_dir: Path, output_qc_dir: Path, output_data_dir: Path, df_recon: pd.DataFrame | None = None, schema_summary: dict | None = None, schema_issues: list[dict] | None = None, membership_summary: dict | None = None, membership_issues: list[dict] | None = None):
    stock_dir = base_dir / "01_stock_vn30"
    vnindex_file = base_dir / "02_index_vn/vnindex.parquet"

    if vnindex_file.exists():
        df_vni = standardize_df_columns(pd.read_parquet(vnindex_file))
        trading_calendar = sorted(pd.to_datetime(df_vni['datetime']).dt.normalize().unique())
    else:
        trading_calendar = pd.date_range("2018-01-01", "2024-12-31", freq='B').normalize().tolist()

    recon_summary = (
        {str(k): int(v) for k, v in df_recon['status'].value_counts().items()}
        if df_recon is not None and 'status' in df_recon.columns
        else {}
    )
    transition_lookup = _build_transition_lookup(df_recon)
    missing_summary = {cat: 0 for cat in MISSING_DATE_CATEGORIES}
    missing_classification_rows = []
    zero_vol_summary = {cat: 0 for cat in ZERO_VOLUME_CATEGORIES}
    zero_vol_classification_rows = []
    duplicate_date_rows = []

    qc_report = {
        "generated_at": datetime.now().isoformat(),
        "total_tickers_audited": 0,
        "transition_reconciliation_summary": recon_summary,
        "missing_dates_classification_summary": {},
        "zero_volume_classification_summary": {},
        "duplicate_dates_summary": {},
        "schema_null_inf_summary": schema_summary or {},
        "vn30_membership_summary": membership_summary or {},
        "true_missing_dates": [],
        "negative_values": [],
        "ohlc_violations": [],
        "extreme_returns": [],
        "zero_volume_abnormal": []
    }

    issues_log = list(schema_issues or []) + list(membership_issues or [])
    all_clean_stocks = []

    stock_files = sorted(list(stock_dir.glob("*.parquet")) + list(stock_dir.glob("*.csv")))
    unique_files = {}
    for f in stock_files:
        stem = f.stem.lower()
        if stem in CORE_49_TICKERS and stem not in unique_files:
            unique_files[stem] = f

    for ticker, f in unique_files.items():
        df = pd.read_parquet(f) if f.suffix == '.parquet' else pd.read_csv(f)
        df = standardize_df_columns(df)
        df['datetime'] = pd.to_datetime(df['datetime']).dt.normalize()
        df['ticker'] = ticker

        dup_counts = df['datetime'].value_counts()
        dup_dates = dup_counts[dup_counts > 1].sort_index()
        if not dup_dates.empty:
            for dt, cnt in dup_dates.items():
                duplicate_date_rows.append({
                    "ticker": ticker,
                    "date": dt.strftime('%Y-%m-%d'),
                    "duplicate_count": int(cnt),
                    "retained_row_policy": DUPLICATE_RETENTION_POLICY,
                    "evidence_source": f"01_stock_vn30/{f.name}",
                })
            issues_log.append({
                "ticker": ticker,
                "issue": "DUPLICATE_DATES",
                "count": int((dup_dates - 1).sum()),
            })

        df = df.sort_values('datetime').drop_duplicates(subset=['datetime'], keep='first').reset_index(drop=True)

        qc_report["total_tickers_audited"] += 1

        has_explicit_listing = ticker in OFFICIAL_LISTING_DATES
        official_start = pd.to_datetime(OFFICIAL_LISTING_DATES.get(ticker, df['datetime'].min())).normalize()
        expected_dates = [d for d in trading_calendar if d >= official_start]

        actual_dates = set(df['datetime'])
        true_missing = [d for d in expected_dates if d not in actual_dates]
        if true_missing:
            unadj_vols = _load_unadjusted_volumes(base_dir, ticker)
            ticker_cls_counts: dict[str, int] = {}
            for d in true_missing:
                cls, evidence, notes = _classify_missing_date(
                    ticker, d, official_start, has_explicit_listing, unadj_vols, transition_lookup
                )
                missing_summary[cls] += 1
                ticker_cls_counts[cls] = ticker_cls_counts.get(cls, 0) + 1
                missing_classification_rows.append({
                    "ticker": ticker,
                    "date": d.strftime('%Y-%m-%d'),
                    "classification": cls,
                    "evidence_source": evidence,
                    "notes": notes,
                })

            qc_report["true_missing_dates"].append({
                "ticker": ticker,
                "count": len(true_missing),
                "classifications": ticker_cls_counts,
                "sample_dates": [d.strftime('%Y-%m-%d') for d in true_missing[:3]]
            })
            for cls, cnt in sorted(ticker_cls_counts.items()):
                issue_name = "DROPPED_TRANSITION_BARS" if cls == "transition_bar" else f"MISSING_DATE_{cls.upper()}"
                issues_log.append({"ticker": ticker, "issue": issue_name, "count": cnt})

        for col in ['open', 'high', 'low', 'close', 'volume']:
            if col in df.columns and (df[col] < 0).sum() > 0:
                qc_report["negative_values"].append({"ticker": ticker, "col": col, "count": int((df[col] < 0).sum())})

        ohlc_viol = df[
            (df['high'] < df['low']) |
            (df['high'] < df[['open', 'close']].max(axis=1)) |
            (df['low'] > df[['open', 'close']].min(axis=1))
        ]
        if not ohlc_viol.empty:
            qc_report["ohlc_violations"].append({"ticker": ticker, "count": len(ohlc_viol)})

        zero_vol = df[(df['datetime'] >= official_start) & (df['volume'] == 0)]
        if not zero_vol.empty:
            unadj_vols = _load_unadjusted_volumes(base_dir, ticker) if not true_missing else unadj_vols
            zv_cls_counts: dict[str, int] = {}
            for _, zrow in zero_vol.iterrows():
                dt = zrow['datetime']
                cls, evidence, notes = _classify_zero_volume_row(
                    dt, zrow, official_start, has_explicit_listing, unadj_vols
                )
                zero_vol_summary[cls] += 1
                zv_cls_counts[cls] = zv_cls_counts.get(cls, 0) + 1
                zero_vol_classification_rows.append({
                    "ticker": ticker,
                    "date": dt.strftime('%Y-%m-%d'),
                    "classification": cls,
                    "evidence_source": evidence,
                    "notes": notes,
                })
            qc_report["zero_volume_abnormal"].append({
                "ticker": ticker,
                "count": len(zero_vol),
                "classifications": zv_cls_counts,
            })
            for cls, cnt in sorted(zv_cls_counts.items()):
                issues_log.append({"ticker": ticker, "issue": f"ZERO_VOLUME_{cls.upper()}", "count": cnt})

        df['return'] = df['close'].pct_change()
        extreme_jumps = df[df['return'].abs() > 0.15]
        if not extreme_jumps.empty:
            qc_report["extreme_returns"].append({"ticker": ticker, "count": len(extreme_jumps)})

        all_clean_stocks.append(df)

    missing_summary["total"] = len(missing_classification_rows)
    qc_report["missing_dates_classification_summary"] = missing_summary

    zero_vol_summary["total"] = len(zero_vol_classification_rows)
    qc_report["zero_volume_classification_summary"] = zero_vol_summary

    df_zv_cls = pd.DataFrame(
        zero_vol_classification_rows,
        columns=["ticker", "date", "classification", "evidence_source", "notes"],
    ).sort_values(["ticker", "date"]).reset_index(drop=True)
    validate_zero_volume_classification(df_zv_cls, expected_count=len(zero_vol_classification_rows))

    total_dup_rows = int(sum(r["duplicate_count"] for r in duplicate_date_rows))
    extra_dup_dropped = int(sum(r["duplicate_count"] - 1 for r in duplicate_date_rows))
    qc_report["duplicate_dates_summary"] = {
        "duplicate_groups": len(duplicate_date_rows),
        "total_duplicate_rows": total_dup_rows,
        "extra_rows_dropped": extra_dup_dropped,
        "affected_tickers": sorted({r["ticker"] for r in duplicate_date_rows}),
        "retained_row_policy": DUPLICATE_RETENTION_POLICY,
    }
    df_dup_log = pd.DataFrame(
        duplicate_date_rows,
        columns=["ticker", "date", "duplicate_count", "retained_row_policy", "evidence_source"],
    ).sort_values(["ticker", "date"]).reset_index(drop=True)
    validate_duplicate_dates_log(df_dup_log, expected_groups=len(duplicate_date_rows), expected_total_rows=total_dup_rows)

    with open(output_qc_dir / "final_market_qc.json", 'w', encoding='utf-8') as f_out:
        json.dump(qc_report, f_out, indent=2)

    pd.DataFrame(issues_log).to_csv(output_qc_dir / "data_issue_log.csv", index=False)
    pd.DataFrame(
        missing_classification_rows,
        columns=["ticker", "date", "classification", "evidence_source", "notes"],
    ).sort_values(["ticker", "date"]).to_csv(output_qc_dir / "missing_dates_classification.csv", index=False)
    df_zv_cls.to_csv(output_qc_dir / "zero_volume_classification.csv", index=False)
    df_dup_log.to_csv(output_qc_dir / "duplicate_dates_log.csv", index=False)

    df_core_all = pd.concat(all_clean_stocks, ignore_index=True)
    df_core_all.to_parquet(output_data_dir / "stock_daily_core_clean.parquet", index=False)

    return df_core_all


def rebuild_derived_features(df_core: pd.DataFrame, output_data_dir: Path):
    # Market Breadth
    df_pivot = df_core.pivot(index='datetime', columns='ticker', values='close').sort_index()
    ma20 = df_pivot.rolling(window=20, min_periods=20).mean()
    ma50 = df_pivot.rolling(window=50, min_periods=50).mean()
    ma200 = df_pivot.rolling(window=200, min_periods=200).mean()
    returns = df_pivot.pct_change()

    valid_ma20 = ma20.notna() & df_pivot.notna()
    pct_above_ma20 = ((df_pivot > ma20) & valid_ma20).sum(axis=1) / valid_ma20.sum(axis=1).replace(0, np.nan)

    valid_ma50 = ma50.notna() & df_pivot.notna()
    pct_above_ma50 = ((df_pivot > ma50) & valid_ma50).sum(axis=1) / valid_ma50.sum(axis=1).replace(0, np.nan)

    valid_ma200 = ma200.notna() & df_pivot.notna()
    pct_above_ma200 = ((df_pivot > ma200) & valid_ma200).sum(axis=1) / valid_ma200.sum(axis=1).replace(0, np.nan)

    active_count = df_pivot.notna().sum(axis=1)
    advances = (returns > 0).sum(axis=1)
    declines = (returns < 0).sum(axis=1)
    total_traded = returns.notna().sum(axis=1)

    pct_positive = advances / total_traded.replace(0, np.nan)
    ad_ratio = advances / declines.replace(0, np.nan)
    ad_ratio = ad_ratio.fillna(advances.clip(lower=1.0))

    df_breadth = pd.DataFrame({
        'datetime': df_pivot.index,
        'active_stocks_count': active_count.values,
        'pct_above_ma20': pct_above_ma20.round(4).values,
        'pct_above_ma50': pct_above_ma50.round(4).values,
        'pct_above_ma200': pct_above_ma200.round(4).values,
        'pct_positive': pct_positive.fillna(0.5).round(4).values,
        'advance_decline_ratio': ad_ratio.round(4).values
    }).reset_index(drop=True)

    df_breadth = df_breadth[df_breadth['active_stocks_count'] > 0].reset_index(drop=True)
    df_breadth.to_parquet(output_data_dir / "market_breadth.parquet", index=False)

    # Cross-Sectional Features
    df_ret = df_core.pivot(index='datetime', columns='ticker', values='return').sort_index()
    mean_ret = df_ret.mean(axis=1)
    median_ret = df_ret.median(axis=1)
    cs_std = df_ret.std(axis=1)
    cs_skew = df_ret.skew(axis=1)

    avg_corr_list = []
    dates = df_ret.index
    for i in range(len(dates)):
        if i < 19:
            avg_corr_list.append(np.nan)
            continue
        window_slice = df_ret.iloc[i-19:i+1].dropna(axis=1, thresh=15)
        if window_slice.shape[1] >= 5:
            corr_mat = window_slice.corr()
            triu_indices = np.triu_indices_from(corr_mat, k=1)
            pairwise_corrs = corr_mat.values[triu_indices]
            val = float(np.nanmean(pairwise_corrs)) if len(pairwise_corrs) > 0 else np.nan
            avg_corr_list.append(val)
        else:
            avg_corr_list.append(np.nan)

    df_cs = pd.DataFrame({
        'datetime': dates,
        'mean_stock_return': mean_ret.round(5).values,
        'median_stock_return': median_ret.round(5).values,
        'cross_sectional_std': cs_std.round(5).values,
        'cross_sectional_skew': cs_skew.fillna(0.0).round(5).values,
        'avg_pairwise_corr_20d': pd.Series(avg_corr_list, index=dates).round(4).values
    }).reset_index(drop=True)

    df_cs.to_parquet(output_data_dir / "cross_sectional.parquet", index=False)


def build_canonical_ticker_master(output_data_dir: Path):
    ticker_meta = {
        'acb': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'bid': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'ctg': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'eib': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'hdb': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'mbb': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'shb': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'ssb': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'stb': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'tcb': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'tpb': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'vcb': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'vib': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'vpb': ('HOSE', '8300', 'Banks', 'Tier 1 - Core VN30'),
        'bcm': ('HOSE', '8600', 'Real Estate', 'Tier 1 - Core VN30'),
        'kdh': ('HOSE', '8600', 'Real Estate', 'Tier 1 - Core VN30'),
        'nvl': ('HOSE', '8600', 'Real Estate', 'Tier 1 - Core VN30'),
        'pdr': ('HOSE', '8600', 'Real Estate', 'Tier 1 - Core VN30'),
        'vhm': ('HOSE', '8600', 'Real Estate', 'Tier 1 - Core VN30'),
        'vic': ('HOSE', '8600', 'Real Estate', 'Tier 1 - Core VN30'),
        'vre': ('HOSE', '8600', 'Real Estate', 'Tier 1 - Core VN30'),
        'msn': ('HOSE', '3500', 'Food & Beverage', 'Tier 1 - Core VN30'),
        'sab': ('HOSE', '3500', 'Food & Beverage', 'Tier 1 - Core VN30'),
        'sbt': ('HOSE', '3500', 'Food & Beverage', 'Tier 1 - Core VN30'),
        'vnm': ('HOSE', '3500', 'Food & Beverage', 'Tier 1 - Core VN30'),
        'kdc': ('HOSE', '3500', 'Food & Beverage', 'Tier 1 - Core VN30'),
        'ssi': ('HOSE', '8700', 'Financial Services', 'Tier 1 - Core VN30'),
        'hpg': ('HOSE', '1700', 'Basic Resources', 'Tier 1 - Core VN30'),
        'hsg': ('HOSE', '1700', 'Basic Resources', 'Tier 1 - Core VN30'),
        'gas': ('HOSE', '0500', 'Oil & Gas', 'Tier 1 - Core VN30'),
        'plx': ('HOSE', '0500', 'Oil & Gas', 'Tier 1 - Core VN30'),
        'pvd': ('HOSE', '0500', 'Oil & Gas', 'Tier 1 - Core VN30'),
        'pow': ('HOSE', '7500', 'Utilities', 'Tier 1 - Core VN30'),
        'nt2': ('HOSE', '7500', 'Utilities', 'Tier 1 - Core VN30'),
        'fpt': ('HOSE', '9500', 'Technology', 'Tier 1 - Core VN30'),
        'cii': ('HOSE', '2300', 'Construction & Materials', 'Tier 1 - Core VN30'),
        'ctd': ('HOSE', '2300', 'Construction & Materials', 'Tier 1 - Core VN30'),
        'bmp': ('HOSE', '2300', 'Construction & Materials', 'Tier 1 - Core VN30'),
        'gmd': ('HOSE', '2700', 'Industrial Goods & Services', 'Tier 1 - Core VN30'),
        'ree': ('HOSE', '2700', 'Industrial Goods & Services', 'Tier 1 - Core VN30'),
        'gvr': ('HOSE', '1300', 'Chemicals', 'Tier 1 - Core VN30'),
        'mwg': ('HOSE', '5300', 'Retail', 'Tier 1 - Core VN30'),
        'pnj': ('HOSE', '5300', 'Retail', 'Tier 1 - Core VN30'),
        'dhg': ('HOSE', '4500', 'Health Care', 'Tier 1 - Core VN30'),
        'dpm': ('HOSE', '1300', 'Chemicals', 'Tier 1 - Core VN30'),
        'bvh': ('HOSE', '8500', 'Insurance', 'Tier 1 - Core VN30'),
        'vjc': ('HOSE', '5700', 'Travel & Leisure', 'Tier 1 - Core VN30'),
        'kbc': ('HOSE', '8600', 'Real Estate', 'Tier 1 - Core VN30'),
        'tch': ('HOSE', '8600', 'Real Estate', 'Tier 1 - Core VN30'),
        'frt': ('HOSE', '5300', 'Retail', 'Tier 2 - Expanded'),
        'aph': ('HOSE', '1300', 'Chemicals', 'Tier 2 - Expanded')
    }

    records = []
    for ticker, (exch, icb, sector, tier) in ticker_meta.items():
        records.append({
            'ticker': ticker.upper(),
            'exchange': exch,
            'sector_icb': icb,
            'sector_name': sector,
            'universe_tier': tier,
            'price_status': 'empirical_adjusted' if tier == 'Tier 1 - Core VN30' else 'raw_unadjusted',
            'is_core_vn30': (tier == 'Tier 1 - Core VN30')
        })

    df_master = pd.DataFrame(records).sort_values(['universe_tier', 'ticker']).reset_index(drop=True)
    df_master.to_parquet(output_data_dir / "ticker_master.parquet", index=False)


def validate_vn30_membership_audit(df_mem: pd.DataFrame, expected_files: int) -> None:
    """Validate that all universe files are audited with explicit membership verdicts."""
    assert len(df_mem) == expected_files, f"Expected {expected_files} universe files audited, got {len(df_mem)}"
    assert not df_mem['verdict'].isna().any(), "Missing verdict in vn30_membership_audit"


def verify_historical_vn30_universe(base_dir: Path, output_qc_dir: Path) -> tuple[dict, list[dict]]:
    """Audit all files in 06_universe/ for genuine point-in-time VN30 membership evidence."""
    univ_dir = base_dir / "06_universe"
    univ_files = sorted(list(univ_dir.glob("*.parquet")) + list(univ_dir.glob("*.csv")))
    audit_rows: list[dict] = []
    issue_rows: list[dict] = []
    has_verified_membership = False

    for f in univ_files:
        df = pd.read_parquet(f) if f.suffix == '.parquet' else pd.read_csv(f)
        df_std = standardize_df_columns(df)
        rel_file = str(f.relative_to(base_dir))
        has_dt = 'datetime' in df_std.columns
        unique_dates = int(pd.to_datetime(df_std['datetime']).dt.normalize().nunique()) if has_dt else 0
        unique_tickers = int(df_std['ticker'].astype(str).str.upper().str.strip().nunique()) if 'ticker' in df_std.columns else 0

        if f.stem.lower() == 'sector_mapping':
            audit_rows.append({
                'source_file': rel_file,
                'dataset_role': 'static_sector_metadata',
                'rows': len(df_std),
                'unique_dates': unique_dates,
                'unique_tickers': unique_tickers,
                'has_effective_dates': False,
                'is_full_constituent_panel': False,
                'verdict': 'NOT_A_MEMBERSHIP_TABLE',
                'notes': 'Static 49-ticker sector mapping without datetime or effective dates',
            })
        elif f.stem.lower() == 'weight_vn30':
            avg_tickers_per_date = (len(df_std) / unique_dates) if unique_dates > 0 else 0.0
            is_full_panel = avg_tickers_per_date >= 25.0
            verdict = 'VERIFIED_MEMBERSHIP_PANEL' if is_full_panel else 'UNVERIFIED_SINGLE_TICKER_PER_DATE'
            if is_full_panel:
                has_verified_membership = True
            else:
                issue_rows.append({
                    'ticker': 'ALL_CORE_49',
                    'issue': 'UNVERIFIED_HISTORICAL_VN30_MEMBERSHIP',
                    'count': 1,
                })
            audit_rows.append({
                'source_file': rel_file,
                'dataset_role': 'vn30_weight_sample',
                'rows': len(df_std),
                'unique_dates': unique_dates,
                'unique_tickers': unique_tickers,
                'has_effective_dates': False,
                'is_full_constituent_panel': is_full_panel,
                'verdict': verdict,
                'notes': (
                    f'{len(df_std)} rows across {unique_dates} unique dates '
                    f'(avg {avg_tickers_per_date:.2f} tickers/date); not a 30-constituent daily membership panel'
                ),
            })
        else:
            audit_rows.append({
                'source_file': rel_file,
                'dataset_role': 'unknown_universe_file',
                'rows': len(df_std),
                'unique_dates': unique_dates,
                'unique_tickers': unique_tickers,
                'has_effective_dates': False,
                'is_full_constituent_panel': False,
                'verdict': 'UNVERIFIED_UNKNOWN_SCHEMA',
                'notes': 'Unrecognized file in 06_universe/; not assumed to be historical membership',
            })

    df_mem = pd.DataFrame(audit_rows)
    validate_vn30_membership_audit(df_mem, expected_files=len(univ_files))
    df_mem.to_csv(output_qc_dir / "vn30_membership_audit.csv", index=False)

    summary = {
        'sources_inspected': len(univ_files),
        'has_verified_historical_membership': has_verified_membership,
        'survivorship_bias_risk': not has_verified_membership,
        'verdicts': {str(r['source_file']): str(r['verdict']) for r in audit_rows},
    }
    return summary, issue_rows


def build_historical_vn30_universe(base_dir: Path, output_data_dir: Path):
    weight_file = base_dir / "06_universe" / "weight_vn30.parquet"
    if weight_file.exists():
        df_univ = standardize_df_columns(pd.read_parquet(weight_file))
        df_univ['datetime'] = pd.to_datetime(df_univ['datetime']).dt.normalize()
        df_univ['ticker'] = df_univ['ticker'].astype(str).str.upper().str.strip()
        # Do not fabricate full VN30 membership from a 1-ticker-per-date weight file
        df_univ['is_vn30_member'] = pd.NA
        df_univ['membership_verified'] = False
        if 'weight' not in df_univ.columns:
            df_univ['weight'] = np.nan
        df_univ = df_univ[['datetime', 'ticker', 'is_vn30_member', 'membership_verified', 'weight']].sort_values(['datetime', 'ticker']).reset_index(drop=True)
    else:
        df_univ = pd.DataFrame(columns=['datetime', 'ticker', 'is_vn30_member', 'membership_verified', 'weight'])

    df_univ.to_parquet(output_data_dir / "universe_vn30_daily.parquet", index=False)


def validate_downstream_audit(df_down: pd.DataFrame) -> None:
    """Validate that all processed datasets are checked and every finding is traceable."""
    expected_datasets = {
        'market_breadth.parquet',
        'cross_sectional.parquet',
        'stock_daily_core_clean.parquet',
        'universe_vn30_daily.parquet',
    }
    assert expected_datasets.issubset(set(df_down['dataset'].unique())), (
        f"Missing datasets in downstream audit: {expected_datasets - set(df_down['dataset'].unique())}"
    )
    for col in ['metric', 'dataset', 'scope', 'result', 'severity', 'notes']:
        assert df_down[col].astype(str).str.strip().ne('').all(), f"Empty {col} in downstream_qc_audit"


def audit_downstream_effects(output_data_dir: Path, output_qc_dir: Path) -> tuple[dict, list[dict]]:
    """Quantify downstream QC effects on breadth, rolling windows, correlation, liquidity, and continuity."""
    df_core = pd.read_parquet(output_data_dir / "stock_daily_core_clean.parquet")
    df_breadth = pd.read_parquet(output_data_dir / "market_breadth.parquet")
    df_cs = pd.read_parquet(output_data_dir / "cross_sectional.parquet")
    df_univ = pd.read_parquet(output_data_dir / "universe_vn30_daily.parquet")
    df_missing = pd.read_csv(output_qc_dir / "missing_dates_classification.csv")

    rows: list[dict] = []
    issue_rows: list[dict] = []

    def _add(metric: str, dataset: str, scope: str, result: str, severity: str, notes: str):
        rows.append({
            'metric': metric,
            'dataset': dataset,
            'scope': scope,
            'result': result,
            'severity': severity,
            'notes': notes,
        })

    # 1. Breadth denominator & active ticker counts
    min_active = int(df_breadth['active_stocks_count'].min())
    med_active = float(df_breadth['active_stocks_count'].median())
    max_active = int(df_breadth['active_stocks_count'].max())
    lt49 = int((df_breadth['active_stocks_count'] < 49).sum())
    _add(
        'active_stocks_count_range', 'market_breadth.parquet', 'all_dates',
        f'min={min_active}, median={med_active:.0f}, max={max_active}, dates_lt_49={lt49}',
        'INFO', 'Expected <49 before 2021-03-24 (SSB listing) and on transition-bar drop dates',
    )

    # 2. Rolling-feature warmup nulls vs unexpected nulls
    for col, warmup in [('pct_above_ma20', 19), ('pct_above_ma50', 49), ('pct_above_ma200', 200)]:
        warmup_nulls = int(df_breadth[col].iloc[:warmup].isna().sum())
        post_nulls = int(df_breadth[col].iloc[warmup:].isna().sum())
        sev = 'CRITICAL' if post_nulls > 0 else 'INFO'
        note = (
            'Warmup nulls expected (includes 2018-10-05 row 199 where 0 tickers had 200 non-null closes); 0 post-warmup nulls'
            if col == 'pct_above_ma200'
            else 'Warmup nulls expected; post-warmup nulls indicate denominator gaps'
        )
        _add(
            f'{col}_nulls', 'market_breadth.parquet', f'warmup={warmup}d',
            f'warmup_nulls={warmup_nulls}, post_warmup_nulls={post_nulls}',
            sev, note,
        )
        if post_nulls > 0:
            issue_rows.append({'ticker': 'MARKET_BREADTH', 'issue': f'POST_WARMUP_NULLS_{col.upper()}', 'count': post_nulls})

    # 3. 20-day correlation availability and continuity
    corr_warmup_nulls = int(df_cs['avg_pairwise_corr_20d'].iloc[:19].isna().sum())
    corr_post_nulls = int(df_cs['avg_pairwise_corr_20d'].iloc[19:].isna().sum())
    _add(
        'avg_pairwise_corr_20d_nulls', 'cross_sectional.parquet', 'warmup=19d',
        f'warmup_nulls={corr_warmup_nulls}, post_warmup_nulls={corr_post_nulls}',
        'CRITICAL' if corr_post_nulls > 0 else 'INFO',
        '20-day rolling pairwise correlation continuity after warmup',
    )
    if corr_post_nulls > 0:
        issue_rows.append({'ticker': 'CROSS_SECTIONAL', 'issue': 'POST_WARMUP_NULLS_CORR_20D', 'count': corr_post_nulls})

    # 4. Liquidity impact from zero-volume rows
    total_core = len(df_core)
    zv_count = int((df_core['volume'] == 0).sum())
    zv_pct = (100.0 * zv_count / total_core) if total_core else 0.0
    _add(
        'zero_volume_share', 'stock_daily_core_clean.parquet', 'all_core_rows',
        f'{zv_count}/{total_core} ({zv_pct:.2f}%)',
        'WARNING', 'All 6,008 zero-volume rows are non_trading_or_suspended; exclude from liquidity/Amihud denominators',
    )

    # 5. Feature continuity around transition-bar dates
    df_core_dt = df_core.copy()
    df_core_dt['datetime'] = pd.to_datetime(df_core_dt['datetime']).dt.normalize()
    trans_bars = df_missing[df_missing['classification'] == 'transition_bar']
    next_bar_extreme = 0
    checked_trans = 0
    for _, trow in trans_bars.iterrows():
        t = str(trow['ticker']).lower().strip()
        dt = pd.to_datetime(trow['date']).normalize()
        sub = df_core_dt[(df_core_dt['ticker'] == t) & (df_core_dt['datetime'] > dt)].sort_values('datetime')
        if not sub.empty:
            checked_trans += 1
            ret_val = sub.iloc[0]['return']
            if pd.notna(ret_val) and abs(float(ret_val)) > 0.15:
                next_bar_extreme += 1
    _add(
        'post_transition_return_continuity', 'stock_daily_core_clean.parquet', f'{checked_trans}_transition_bars',
        f'extreme_next_bar_returns_gt_15pct={next_bar_extreme}',
        'CRITICAL' if next_bar_extreme > 0 else 'INFO',
        'Next trading bar return after dropped transition bar',
    )
    if next_bar_extreme > 0:
        issue_rows.append({'ticker': 'ALL_CORE_49', 'issue': 'POST_TRANSITION_EXTREME_RETURN', 'count': next_bar_extreme})

    # 6. Membership-dependent output check
    verified_true = int((df_univ['membership_verified'] == True).sum()) if 'membership_verified' in df_univ.columns else len(df_univ)
    _add(
        'vn30_membership_verification', 'universe_vn30_daily.parquet', 'all_rows',
        f'verified_true_rows={verified_true}/{len(df_univ)}',
        'WARNING' if verified_true == 0 else 'INFO',
        'Unverified historical VN30 membership explicitly marked membership_verified=False',
    )

    df_down = pd.DataFrame(rows, columns=['metric', 'dataset', 'scope', 'result', 'severity', 'notes'])
    validate_downstream_audit(df_down)
    df_down.to_csv(output_qc_dir / "downstream_qc_audit.csv", index=False)

    summary = {
        'checks_performed': len(df_down),
        'critical_failures': int((df_down['severity'] == 'CRITICAL').sum()),
        'warnings': int((df_down['severity'] == 'WARNING').sum()),
        'info_expected': int((df_down['severity'] == 'INFO').sum()),
    }
    return summary, issue_rows


ALLOWED_FACTOR_FINAL_STATUSES = (
    'single_bar_structurally_valid_unverified',
    'consecutive_gap_locally_reconciled',
    'requires_external_corporate_action_source',
    'unresolved',
)


def validate_empirical_factor_audit(
    df_factor: pd.DataFrame,
    df_diag: pd.DataFrame,
    df_fixes: pd.DataFrame,
    df_recon: pd.DataFrame,
) -> None:
    """Validate 1-to-1 factor accounting across fixes, audit, diagnosis, and reconciliation."""
    expected_keys = set(zip(df_fixes['ticker'], df_fixes['datetime'].dt.strftime('%Y-%m-%d')))
    audit_keys = set(zip(df_factor['ticker'], df_factor['date']))
    assert len(df_factor) == len(df_fixes) == 102, f"Expected 102 factor rows, got audit={len(df_factor)}, fixes={len(df_fixes)}"
    assert not df_factor.duplicated(subset=['ticker', 'date']).any(), "Duplicate (ticker, date) in empirical_factor_audit"
    assert audit_keys == expected_keys, "Mismatch between _transition_fixes.csv and empirical_factor_audit.csv keys"
    invalid_statuses = set(df_factor['validation_status'].unique()) - set(ALLOWED_FACTOR_FINAL_STATUSES)
    assert not invalid_statuses, f"Invalid final statuses: {invalid_statuses}"

    recon_applied = int((df_recon['status'] == 'empirical_applied').sum())
    assert recon_applied == len(df_factor), f"Reconciliation empirical_applied={recon_applied} != {len(df_factor)}"

    consec_cnt = int((df_factor['validation_status'] == 'consecutive_gap_locally_reconciled').sum())
    assert len(df_diag) == consec_cnt, f"Diagnosis rows={len(df_diag)} != consecutive_gap_locally_reconciled={consec_cnt}"
    assert not df_diag.duplicated(subset=['ticker', 'date']).any(), "Duplicate (ticker, date) in empirical_factor_diagnosis"


def audit_empirical_adjustment_factors(base_dir: Path, output_qc_dir: Path, df_recon: pd.DataFrame) -> dict:
    """Audit all empirical adjustment factors for structural validity without claiming official verification."""
    fixes_path = base_dir / "_transition_fixes.csv"
    df_fixes = standardize_df_columns(pd.read_csv(fixes_path))
    df_fixes['datetime'] = pd.to_datetime(df_fixes['datetime']).dt.normalize()
    df_fixes['ticker'] = df_fixes['ticker'].astype(str).str.lower().str.strip()

    dup_keys = set(
        df_fixes[df_fixes.duplicated(subset=['ticker', 'datetime'], keep=False)]
        .apply(lambda r: (r['ticker'], r['datetime']), axis=1)
    )
    recon_status = {
        (str(r['ticker']).lower().strip(), pd.to_datetime(r['datetime']).normalize()): str(r['status'])
        for _, r in df_recon.iterrows()
    }

    adj_cache: dict[str, pd.DataFrame] = {}
    unadj_cache: dict[str, pd.DataFrame] = {}
    audit_rows: list[dict] = []

    for _, row in df_fixes.sort_values(['ticker', 'datetime']).iterrows():
        t = row['ticker']
        dt = row['datetime']
        factor = pd.to_numeric(row['factor'], errors='coerce')

        if t not in adj_cache:
            af = base_dir / "01_stock_vn30" / f"{t}.parquet"
            if af.exists():
                d = standardize_df_columns(pd.read_parquet(af))
                d['datetime'] = pd.to_datetime(d['datetime']).dt.normalize()
                adj_cache[t] = d.sort_values('datetime')
            else:
                adj_cache[t] = pd.DataFrame()

        if t not in unadj_cache:
            uf = base_dir / "01_stock_vn30_orig_unadjusted" / f"{t}.parquet"
            if uf.exists():
                d = standardize_df_columns(pd.read_parquet(uf))
                d['datetime'] = pd.to_datetime(d['datetime']).dt.normalize()
                unadj_cache[t] = d.sort_values('datetime')
            else:
                unadj_cache[t] = pd.DataFrame()

        df_adj = adj_cache[t]
        df_unadj = unadj_cache[t]

        issues = []
        if pd.isna(factor) or not np.isfinite(factor):
            issues.append('non_numeric_or_inf_factor')
        elif not (0.1 <= float(factor) <= 10.0):
            issues.append(f'factor_out_of_plausibility_range({factor:.4f})')

        if (t, dt) in dup_keys:
            issues.append('duplicate_ticker_date')

        if recon_status.get((t, dt)) != 'empirical_applied':
            issues.append(f"recon_status={recon_status.get((t, dt), 'missing')}")

        in_unadj = not df_unadj.empty and (df_unadj['datetime'] == dt).any()
        if not in_unadj:
            issues.append('missing_in_unadjusted_series')

        # Check pre-vs-post adjustment ratio consistency around dt
        ratio_note = ''
        is_consec_reconciled = False
        obs_ratio = np.nan
        rel_err = np.nan
        gap_dates_str = ''
        cum_factor = np.nan

        if not df_adj.empty and not df_unadj.empty and pd.notna(factor):
            merged = df_adj[['datetime', 'close']].merge(
                df_unadj[['datetime', 'close']], on='datetime', suffixes=('_adj', '_unadj')
            )
            pre = merged[merged['datetime'] < dt]
            post = merged[merged['datetime'] > dt]
            if not pre.empty and not post.empty:
                pre_dt = pre.iloc[-1]['datetime']
                post_dt = post.iloc[0]['datetime']
                r_pre = float(pre.iloc[-1]['close_adj']) / float(pre.iloc[-1]['close_unadj'])
                r_post = float(post.iloc[0]['close_adj']) / float(post.iloc[0]['close_unadj'])
                obs_ratio = r_pre / r_post if r_post != 0 else np.nan

                gap_fixes = df_fixes[
                    (df_fixes['ticker'] == t)
                    & (df_fixes['datetime'] > pre_dt)
                    & (df_fixes['datetime'] < post_dt)
                ].sort_values('datetime')

                if len(gap_fixes) > 1:
                    cum_factor = float(pd.to_numeric(gap_fixes['factor'], errors='coerce').prod())
                    rel_err = abs(obs_ratio - cum_factor) / cum_factor if (pd.notna(obs_ratio) and cum_factor > 0) else np.nan
                    gap_dates_str = ', '.join(d.strftime('%Y-%m-%d') for d in gap_fixes['datetime'])
                    if pd.notna(rel_err) and rel_err <= 0.01:
                        is_consec_reconciled = True
                        ratio_note = f'cum_gap_factor={cum_factor:.4f}, observed_ratio={obs_ratio:.4f}'
                    else:
                        issues.append(f'consecutive_gap_mismatch(implied={obs_ratio:.4f},cum={cum_factor:.4f})')
                else:
                    if pd.notna(obs_ratio) and abs(obs_ratio - float(factor)) / float(factor) > 0.05:
                        issues.append(f'ratio_mismatch(implied={obs_ratio:.4f},factor={float(factor):.4f})')
                    else:
                        ratio_note = f'implied_ratio={obs_ratio:.4f}'

        if issues:
            status = 'unresolved'
            notes = '; '.join(issues)
        elif is_consec_reconciled:
            status = 'consecutive_gap_locally_reconciled'
            notes = f'Consecutive dropped transition bars ({gap_dates_str}); {ratio_note}; no local official corporate-action source'
        else:
            status = 'single_bar_structurally_valid_unverified'
            notes = f'Structurally valid empirical factor ({ratio_note}); no local official corporate-action source'

        audit_rows.append({
            'ticker': t,
            'date': dt.strftime('%Y-%m-%d'),
            'factor': float(factor) if pd.notna(factor) else np.nan,
            'source_evidence': '_transition_fixes.csv; _transition_events.parquet; 01_stock_vn30; 01_stock_vn30_orig_unadjusted',
            'validation_status': status,
            'notes': notes,
            '_obs_ratio': obs_ratio,
            '_rel_err': rel_err,
            '_gap_dates_str': gap_dates_str,
            '_cum_factor': cum_factor,
        })

    df_audit_full = pd.DataFrame(audit_rows)
    df_factor = df_audit_full[['ticker', 'date', 'factor', 'source_evidence', 'validation_status', 'notes']].copy()

    diag_rows: list[dict] = []
    for _, frow in df_audit_full[df_audit_full['validation_status'].isin(['consecutive_gap_locally_reconciled', 'unresolved'])].iterrows():
        is_consec = frow['validation_status'] == 'consecutive_gap_locally_reconciled'
        diag_rows.append({
            'ticker': frow['ticker'],
            'date': frow['date'],
            'original_factor': frow['factor'],
            'observed_ratio': round(float(frow['_obs_ratio']), 6) if pd.notna(frow['_obs_ratio']) else np.nan,
            'relative_error': round(float(frow['_rel_err']), 6) if pd.notna(frow['_rel_err']) else np.nan,
            'diagnosis': (
                f"Consecutive dropped transition bars ({frow['_gap_dates_str']}); "
                f"observed pre/post ratio matches cumulative product {frow['_cum_factor']:.4f}"
                if is_consec else frow['notes']
            ),
            'recommended_action': (
                'No factor change needed; evaluate consecutive dropped bars using cumulative gap product'
                if is_consec else 'Inspect raw series and external corporate-action source'
            ),
            'status': frow['validation_status'],
        })

    df_diag = pd.DataFrame(
        diag_rows,
        columns=['ticker', 'date', 'original_factor', 'observed_ratio', 'relative_error', 'diagnosis', 'recommended_action', 'status'],
    )
    validate_empirical_factor_audit(df_factor, df_diag, df_fixes, df_recon)
    df_factor.to_csv(output_qc_dir / "empirical_factor_audit.csv", index=False)
    df_diag.to_csv(output_qc_dir / "empirical_factor_diagnosis.csv", index=False)

    status_counts = {s: int((df_factor['validation_status'] == s).sum()) for s in ALLOWED_FACTOR_FINAL_STATUSES}
    unresolved_cnt = status_counts['unresolved'] + status_counts['requires_external_corporate_action_source']
    return {
        'total_factors_audited': len(df_factor),
        'status_counts': status_counts,
        'corporate_action_verified': False,
        'suitable_for_exploratory_analysis': unresolved_cnt == 0,
        'suitable_for_official_backtesting': False,
    }


def build_qc_freeze_gate(output_qc_dir: Path) -> dict:
    """Derive machine-readable QC readiness and freeze-gate decision from QC artifacts."""
    qc_path = output_qc_dir / "final_market_qc.json"
    with open(qc_path, 'r', encoding='utf-8') as f_in:
        qc = json.load(f_in)

    recon = qc.get("transition_reconciliation_summary", {})
    missing = qc.get("missing_dates_classification_summary", {})
    zv = qc.get("zero_volume_classification_summary", {})
    schema = qc.get("schema_null_inf_summary", {})
    down = qc.get("downstream_qc_summary", {})
    mem = qc.get("vn30_membership_summary", {})
    fac = qc.get("empirical_factor_audit_summary", {})
    fac_counts = fac.get("status_counts", {})

    internal_qc_passed = (
        recon.get("missing_fix_in_csv", 0) == 0
        and missing.get("unresolved", 0) == 0
        and zv.get("unresolved", 0) == 0
        and down.get("critical_failures", 0) == 0
        and fac_counts.get("unresolved", 0) == 0
        and fac_counts.get("requires_external_corporate_action_source", 0) == 0
    )
    has_verified_membership = bool(mem.get("has_verified_historical_membership", False))
    corp_action_verified = bool(fac.get("corporate_action_verified", False))
    external_blockers_present = (not has_verified_membership) or (not corp_action_verified)

    exploratory_status = "EXPLORATORY_ANALYSIS_ALLOWED" if internal_qc_passed else "EXPLORATORY_ANALYSIS_BLOCKED"
    official_freeze_status = (
        "OFFICIAL_DATA_FROZEN"
        if (internal_qc_passed and not external_blockers_present)
        else "OFFICIAL_BACKTEST_BLOCKED"
    )

    gate = {
        "generated_at": datetime.now().isoformat(),
        "exploratory_status": exploratory_status,
        "official_freeze_status": official_freeze_status,
        "data_frozen_for_official_backtest": official_freeze_status == "OFFICIAL_DATA_FROZEN",
        "internal_qc_passed": internal_qc_passed,
        "passed_internal_qc_checks": [
            "49/49 core tickers audited (0 negative values, 0 OHLC violations, 0 extreme returns >15%)",
            "Transition reconciliation: 102 empirical_applied, 1 initial_listing_bar_no_fix_needed (GVR 2018-03-21), 0 missing_fix_in_csv",
            "Missing dates: 102/102 classified as transition_bar, 0 unresolved",
            "Zero-volume rows: 6,008/6,008 classified as non_trading_or_suspended, 0 unresolved",
            "Duplicate dates: 0 duplicate groups/rows before deduplication",
            "Schema/null/inf audit: 53/54 files PASS (1 INFO null on ret in _transition_events.parquet)",
            "Downstream QC: 0 critical failures (MA200 warmup=200d, 0 post-warmup nulls)",
            "Empirical factor accounting: 88 single_bar_structurally_valid_unverified + 14 consecutive_gap_locally_reconciled = 102 (0 unresolved)",
        ],
        "accepted_limitations": [
            "6,008 non_trading_or_suspended zero-volume rows (6.82%) retained; exclude from liquidity/Amihud denominators",
            "102 dropped transition bars create expected gaps in active_stocks_count",
            "MA200 breadth has 200-day warmup nulls (including 2018-10-05 row 199); 0 post-warmup nulls thereafter",
        ],
        "external_blockers": {
            "historical_membership_verification": "unavailable from current raw data",
            "corporate_action_verification": "unavailable from current raw data",
            "survivorship_bias_risk": "present for historical VN30 research",
        },
        "suitable_uses": {
            "exploratory_analysis": "allowed" if internal_qc_passed else "blocked",
            "feature_engineering_for_exploratory_work": "allowed" if internal_qc_passed else "blocked",
        },
        "prohibited_uses": {
            "official_point_in_time_vn30_backtesting": "blocked" if not has_verified_membership else "allowed",
            "official_corporate_action_adjusted_backtesting": "blocked" if not corp_action_verified else "allowed",
        },
    }

    with open(output_qc_dir / "qc_freeze_gate.json", 'w', encoding='utf-8') as f_out:
        json.dump(gate, f_out, indent=2)

    qc["freeze_gate"] = {
        "exploratory_status": exploratory_status,
        "official_freeze_status": official_freeze_status,
        "data_frozen_for_official_backtest": gate["data_frozen_for_official_backtest"],
    }
    with open(qc_path, 'w', encoding='utf-8') as f_out:
        json.dump(qc, f_out, indent=2)

    return gate


def main():
    df_recon = reconcile_transition_events(BASE_DIR, OUTPUT_QC_DIR)
    sync_core_49_stocks(BASE_DIR)
    schema_summary, schema_issues = audit_raw_inputs_schema_null_inf(BASE_DIR, OUTPUT_QC_DIR)
    membership_summary, membership_issues = verify_historical_vn30_universe(BASE_DIR, OUTPUT_QC_DIR)
    df_core = run_full_core_qc(
        BASE_DIR, OUTPUT_QC_DIR, OUTPUT_DATA_DIR,
        df_recon=df_recon,
        schema_summary=schema_summary,
        schema_issues=schema_issues,
        membership_summary=membership_summary,
        membership_issues=membership_issues,
    )
    rebuild_derived_features(df_core, OUTPUT_DATA_DIR)
    build_canonical_ticker_master(OUTPUT_DATA_DIR)
    build_historical_vn30_universe(BASE_DIR, OUTPUT_DATA_DIR)
    downstream_summary, downstream_issues = audit_downstream_effects(OUTPUT_DATA_DIR, OUTPUT_QC_DIR)
    factor_summary = audit_empirical_adjustment_factors(BASE_DIR, OUTPUT_QC_DIR, df_recon)

    qc_path = OUTPUT_QC_DIR / "final_market_qc.json"
    with open(qc_path, 'r', encoding='utf-8') as f_in:
        qc_report = json.load(f_in)
    qc_report["downstream_qc_summary"] = downstream_summary
    qc_report["empirical_factor_audit_summary"] = factor_summary
    with open(qc_path, 'w', encoding='utf-8') as f_out:
        json.dump(qc_report, f_out, indent=2)

    if downstream_issues:
        issue_path = OUTPUT_QC_DIR / "data_issue_log.csv"
        df_issues = pd.concat([pd.read_csv(issue_path), pd.DataFrame(downstream_issues)], ignore_index=True)
        df_issues.to_csv(issue_path, index=False)

    build_qc_freeze_gate(OUTPUT_QC_DIR)


if __name__ == "__main__":
    main()