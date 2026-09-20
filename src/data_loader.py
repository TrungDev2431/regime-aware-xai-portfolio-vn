import os
import pandas as pd
import numpy as np

def generate_mock_stock_daily(output_dir="data/raw/market", start_date="2015-01-01", end_date="2024-01-01"):
    os.makedirs(output_dir, exist_ok=True)
    dates = pd.date_range(start_date, end_date, freq='B')
    tickers = [f"TICKER_{i}" for i in range(1, 31)]
    
    data = []
    for ticker in tickers:
        base_price = np.random.uniform(10, 100)
        returns = np.random.normal(0.0005, 0.02, len(dates))
        prices = base_price * np.exp(np.cumsum(returns))
        volume = np.random.randint(10000, 1000000, len(dates))
        
        df_ticker = pd.DataFrame({
            "date": dates,
            "ticker": ticker,
            "open": prices * np.random.uniform(0.99, 1.01, len(dates)),
            "high": prices * np.random.uniform(1.0, 1.03, len(dates)),
            "low": prices * np.random.uniform(0.97, 1.0, len(dates)),
            "close": prices,
            "adjusted_close": prices,
            "volume": volume,
            "trading_value": prices * volume
        })
        data.append(df_ticker)
        
    df = pd.concat(data)
    df.to_parquet(os.path.join(output_dir, "stock_daily.parquet"), index=False)
    print(f"Generated stock_daily.parquet at {output_dir}")

def generate_mock_index_daily(output_dir="data/raw/market", start_date="2015-01-01", end_date="2024-01-01"):
    os.makedirs(output_dir, exist_ok=True)
    dates = pd.date_range(start_date, end_date, freq='B')
    
    base_price = 1000
    returns = np.random.normal(0.0003, 0.015, len(dates))
    prices = base_price * np.exp(np.cumsum(returns))
    
    df = pd.DataFrame({
        "date": dates,
        "index_name": "VNINDEX",
        "close": prices
    })
    df.to_parquet(os.path.join(output_dir, "index_daily.parquet"), index=False)
    print(f"Generated index_daily.parquet at {output_dir}")

def generate_mock_universe(output_dir="data/raw/universe"):
    os.makedirs(output_dir, exist_ok=True)
    tickers = [f"TICKER_{i}" for i in range(1, 31)]
    df = pd.DataFrame({
        "ticker": tickers,
        "effective_from": pd.to_datetime("2015-01-01"),
        "effective_to": pd.to_datetime("2099-12-31"),
        "index_membership": "VN30"
    })
    df.to_parquet(os.path.join(output_dir, "historical_membership.parquet"), index=False)
    
    sectors = ["Financials", "Real Estate", "Consumer", "Materials", "Industrials"]
    df_sector = pd.DataFrame({
        "ticker": tickers,
        "sector": np.random.choice(sectors, len(tickers)),
        "effective_from": pd.to_datetime("2015-01-01"),
        "effective_to": pd.to_datetime("2099-12-31")
    })
    df_sector.to_parquet(os.path.join(output_dir, "sector_mapping.parquet"), index=False)
    print(f"Generated universe data at {output_dir}")

if __name__ == "__main__":
    print("Generating Mock Data...")
    generate_mock_stock_daily()
    generate_mock_index_daily()
    generate_mock_universe()
    print("Mock Data Generation Complete.")
