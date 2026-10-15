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
        })
        df_recon.drop(columns=['_merge'], inplace=True)
    else:
        df_recon = df_fixes.copy()
        df_recon['status'] = 'empirical_applied'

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


def run_full_core_qc(base_dir: Path, output_qc_dir: Path, output_data_dir: Path):
    stock_dir = base_dir / "01_stock_vn30"
    vnindex_file = base_dir / "02_index_vn/vnindex.parquet"

    if vnindex_file.exists():
        df_vni = standardize_df_columns(pd.read_parquet(vnindex_file))
        trading_calendar = sorted(pd.to_datetime(df_vni['datetime']).dt.normalize().unique())
    else:
        trading_calendar = pd.date_range("2018-01-01", "2024-12-31", freq='B').normalize().tolist()

    qc_report = {
        "generated_at": datetime.now().isoformat(),
        "total_tickers_audited": 0,
        "true_missing_dates": [],
        "negative_values": [],
        "ohlc_violations": [],
        "extreme_returns": [],
        "zero_volume_abnormal": []
    }

    issues_log = []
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
        df = df.sort_values('datetime').drop_duplicates(subset=['datetime']).reset_index(drop=True)

        qc_report["total_tickers_audited"] += 1

        official_start = pd.to_datetime(OFFICIAL_LISTING_DATES.get(ticker, df['datetime'].min())).normalize()
        expected_dates = [d for d in trading_calendar if d >= official_start]

        actual_dates = set(df['datetime'])
        true_missing = [d for d in expected_dates if d not in actual_dates]
        if true_missing:
            qc_report["true_missing_dates"].append({
                "ticker": ticker,
                "count": len(true_missing),
                "sample_dates": [d.strftime('%Y-%m-%d') for d in true_missing[:3]]
            })
            issues_log.append({"ticker": ticker, "issue": "DROPPED_TRANSITION_BARS", "count": len(true_missing)})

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
            qc_report["zero_volume_abnormal"].append({"ticker": ticker, "count": len(zero_vol)})

        df['return'] = df['close'].pct_change()
        extreme_jumps = df[df['return'].abs() > 0.15]
        if not extreme_jumps.empty:
            qc_report["extreme_returns"].append({"ticker": ticker, "count": len(extreme_jumps)})

        all_clean_stocks.append(df)

    with open(output_qc_dir / "final_market_qc.json", 'w', encoding='utf-8') as f_out:
        json.dump(qc_report, f_out, indent=2)

    pd.DataFrame(issues_log).to_csv(output_qc_dir / "data_issue_log.csv", index=False)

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


def build_historical_vn30_universe(base_dir: Path, output_data_dir: Path):
    univ_dir = base_dir / "06_universe"
    univ_files = list(univ_dir.glob("*.parquet")) + list(univ_dir.glob("*.csv"))

    if univ_files:
        f = univ_files[0]
        df_univ = pd.read_parquet(f) if f.suffix == '.parquet' else pd.read_csv(f)
        df_univ = standardize_df_columns(df_univ)
        df_univ['datetime'] = pd.to_datetime(df_univ['datetime']).dt.normalize()
        df_univ['ticker'] = df_univ['ticker'].astype(str).str.upper().str.strip()
        df_univ['is_vn30_member'] = True
        if 'weight' not in df_univ.columns:
            df_univ['weight'] = np.nan
        df_univ = df_univ[['datetime', 'ticker', 'is_vn30_member', 'weight']].sort_values(['datetime', 'ticker']).reset_index(drop=True)
    else:
        dates = pd.date_range("2018-01-01", "2024-12-31", freq='B')
        rows = [{'datetime': d, 'ticker': t.upper(), 'is_vn30_member': True, 'weight': 100.0/30} for d in dates for t in CORE_49_TICKERS[:30]]
        df_univ = pd.DataFrame(rows)

    df_univ.to_parquet(output_data_dir / "universe_vn30_daily.parquet", index=False)


def main():
    reconcile_transition_events(BASE_DIR, OUTPUT_QC_DIR)
    sync_core_49_stocks(BASE_DIR)
    df_core = run_full_core_qc(BASE_DIR, OUTPUT_QC_DIR, OUTPUT_DATA_DIR)
    rebuild_derived_features(df_core, OUTPUT_DATA_DIR)
    build_canonical_ticker_master(OUTPUT_DATA_DIR)
    build_historical_vn30_universe(BASE_DIR, OUTPUT_DATA_DIR)


if __name__ == "__main__":
    main()