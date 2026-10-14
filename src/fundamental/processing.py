import calendar

import pandas as pd


def parse_period_end(period_str: str) -> tuple[pd.Timestamp, bool]:
    """
    Parses strings like 'Quý 1- 2024', 'Quý 4- 2023', 'Năm 2023'
    Returns (period_end, is_quarterly).
    """
    period_str = str(period_str).strip()
    period_end = pd.NaT
    is_quarterly = False
    
    if period_str.startswith("Quý"):
        # e.g., "Quý 1- 2024" or "Quý 4 - 2023"
        parts = period_str.replace("-", " ").split()
        # parts might be ['Quý', '1', '2024'] or similar
        try:
            q = int(parts[1])
            year = int(parts[-1])
            month = q * 3
            day = calendar.monthrange(year, month)[1]
            period_end = pd.Timestamp(year=year, month=month, day=day)
            is_quarterly = True
        except (ValueError, TypeError, IndexError):
            pass
    elif period_str.startswith("Năm"):
        # e.g., "Năm 2023"
        parts = period_str.split()
        try:
            year = int(parts[-1])
            period_end = pd.Timestamp(year=year, month=12, day=31)
            is_quarterly = False
        except (ValueError, TypeError, IndexError):
            pass
            
    return period_end, is_quarterly

def to_fiscal_period(period_end: pd.Timestamp, is_quarterly: bool) -> str:
    """
    Convert period_end to the data-contract label: 'YYYYQn' for quarters, 'YYYYFY' for annual.
    """
    if pd.isna(period_end):
        return None
    if is_quarterly:
        return f"{period_end.year}Q{(period_end.month - 1) // 3 + 1}"
    return f"{period_end.year}FY"

def clean_numeric_value(val):
    if pd.isna(val) or val == "":
        return float('nan')
    if isinstance(val, (int, float)):
        return float(val)
    # String manipulation
    val_str = str(val).strip()
    if not val_str:
        return float('nan')
    # CafeF format: 14.093.297.397.476 (dots for thousands, comma for decimal)
    val_str = val_str.replace('.', '')
    val_str = val_str.replace(',', '.')
    try:
        return float(val_str)
    except (ValueError, TypeError):
        return float('nan')

def standardize_dataframe(df: pd.DataFrame, ticker: str, statement: str, col_map: dict, lag_rules: dict) -> pd.DataFrame:
    """
    Standardize a single raw dataframe from CafeF.
    """
    # Filter rows with mapped Chi_tieu
    # Drop completely empty Chi_tieu
    df = df.dropna(subset=['Chi_tieu'])
    
    # Strip whitespace from Chi_tieu
    df['Chi_tieu'] = df['Chi_tieu'].astype(str).str.strip()
    
    # Keep only rows that are in the col_map
    mapped_rows = []
    
    # Iterate to match keys
    # Some items in cafeF might have leading/trailing spaces or slightly different chars,
    # but exact match should work for most since we dumped them directly.
    # To be safe, we map by exact match.
    for idx, row in df.iterrows():
        chi_tieu = row['Chi_tieu']
        if chi_tieu in col_map:
            eng_name = col_map[chi_tieu]
            row_dict = row.to_dict()
            row_dict['Eng_Chi_tieu'] = eng_name
            mapped_rows.append(row_dict)
            
    if not mapped_rows:
        return pd.DataFrame()
        
    mapped_df = pd.DataFrame(mapped_rows)
    
    # Set Eng_Chi_tieu as index
    mapped_df = mapped_df.set_index('Eng_Chi_tieu')
    mapped_df = mapped_df.drop(columns=['Chi_tieu'])
    
    # Handle duplicate Eng_Chi_tieu by keeping the first or dropping. 
    # CafeF has some duplicated rows, we keep the first one
    mapped_df = mapped_df.loc[~mapped_df.index.duplicated(keep='first')]
    
    # Transpose so columns are items, index is period strings
    df_t = mapped_df.T
    df_t.index.name = 'raw_period'
    df_t = df_t.reset_index()
    
    # Clean up any columns that might accidentally be named 'index' or similar if T reset
    records = []
    
    q_lag = lag_rules.get("quarterly_lag_days", 45)
    a_lag = lag_rules.get("annual_lag_days", 90)
    
    for idx, row in df_t.iterrows():
        raw_period = str(row['raw_period'])
        period_end, is_quarterly = parse_period_end(raw_period)
        if pd.isna(period_end):
            continue # skip invalid columns (e.g. metadata columns if any)
            
        lag_days = q_lag if is_quarterly else a_lag
        available_date = period_end + pd.Timedelta(days=lag_days)
        
        record = {
            "ticker": ticker,
            "period_end": period_end,
            "available_date": available_date,
            "fiscal_period": to_fiscal_period(period_end, is_quarterly),
            "raw_period": raw_period,
            "statement": statement,
        }
        
        # Parse all mapped items
        for col in df_t.columns:
            if col == 'raw_period':
                continue
            val = clean_numeric_value(row[col])
            record[col] = val
            
        records.append(record)
        
    if not records:
        return pd.DataFrame()
        
    final_df = pd.DataFrame(records)
    # Sort by period_end
    final_df = final_df.sort_values("period_end").reset_index(drop=True)
    return final_df
