import os
import pandas as pd
import numpy as np

def calculate_momentum_features(df):
    df = df.sort_values(['ticker', 'date']).copy()
    
    # Calculate returns with shift to prevent look-ahead bias
    df['return_1d'] = df.groupby('ticker')['adjusted_close'].pct_change(1)
    df['return_5d'] = df.groupby('ticker')['adjusted_close'].pct_change(5)
    df['return_20d'] = df.groupby('ticker')['adjusted_close'].pct_change(20)
    df['return_60d'] = df.groupby('ticker')['adjusted_close'].pct_change(60)
    
    return df

def calculate_volatility_features(df):
    df = df.sort_values(['ticker', 'date']).copy()
    
    # Volatility of daily returns over 20 and 60 days
    df['vol_20d'] = df.groupby('ticker')['return_1d'].transform(lambda x: x.rolling(20).std())
    df['vol_60d'] = df.groupby('ticker')['return_1d'].transform(lambda x: x.rolling(60).std())
    
    return df

def calculate_liquidity_features(df):
    df = df.sort_values(['ticker', 'date']).copy()
    
    df['avg_volume_20d'] = df.groupby('ticker')['volume'].transform(lambda x: x.rolling(20).mean())
    df['avg_value_20d'] = df.groupby('ticker')['trading_value'].transform(lambda x: x.rolling(20).mean())
    
    return df

def cross_sectional_normalization(df, feature_cols):
    df_norm = df.copy()
    for col in feature_cols:
        # Normalize cross-sectionally for each date
        mean = df_norm.groupby('date')[col].transform('mean')
        std = df_norm.groupby('date')[col].transform('std')
        # Avoid division by zero
        df_norm[f"{col}_zscore"] = np.where(std > 0, (df_norm[col] - mean) / std, 0)
    return df_norm

def main():
    print("Loading stock_daily data...")
    input_path = "data/raw/market/stock_daily.parquet"
    if not os.path.exists(input_path):
        print(f"File {input_path} not found. Please run data_loader.py first.")
        return
        
    df = pd.read_parquet(input_path)
    print(f"Loaded {len(df)} rows.")
    
    print("Calculating features...")
    df = calculate_momentum_features(df)
    df = calculate_volatility_features(df)
    df = calculate_liquidity_features(df)
    
    feature_cols = ['return_20d', 'return_60d', 'vol_20d', 'vol_60d']
    df = cross_sectional_normalization(df, feature_cols)
    
    # Target: Future 20-day return (Requires negative shift!)
    df['target_return_20d'] = df.groupby('ticker')['return_20d'].shift(-20)
    
    os.makedirs("data/processed", exist_ok=True)
    output_path = "data/processed/stock_features.parquet"
    df.to_parquet(output_path, index=False)
    print(f"Features saved to {output_path}")

if __name__ == "__main__":
    main()
