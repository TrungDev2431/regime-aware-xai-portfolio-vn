import vnstock


def explore_vnstock():
    print(f"vnstock version: {getattr(vnstock, '__version__', 'unknown')}")
    print("Methods available in vnstock:")
    print([m for m in dir(vnstock) if not m.startswith('_')])
    
    tickers = ["FPT", "VCB", "SSI"]
    for ticker in tickers:
        print(f"\n--- Exploring Ticker: {ticker} ---")
        try:
            # For vnstock 0.2.x, the method is financial_ratio, financial_report
            # In vnstock 0.2.x, financial_report takes: symbol, report_type, frequency
            # report_type: 'IncomeStatement', 'BalanceSheet', 'CashFlow'
            # frequency: 'Quarterly', 'Yearly'
            income = vnstock.financial_report(symbol=ticker, report_type='IncomeStatement', frequency='Quarterly')
            balance = vnstock.financial_report(symbol=ticker, report_type='BalanceSheet', frequency='Quarterly')
            cashflow = vnstock.financial_report(symbol=ticker, report_type='CashFlow', frequency='Quarterly')
            
            for name, df in zip(['Income', 'Balance', 'CashFlow'], [income, balance, cashflow]):
                print(f"\n{name} for {ticker}:")
                if df is not None and not df.empty:
                    print(f"Shape: {df.shape}")
                    print(f"Columns: {list(df.columns)}")
                    print(f"First 3 rows:\n{df.head(3)}")
                else:
                    print("Empty DataFrame or None returned.")
        except (OSError, RuntimeError, ValueError) as e:
            print(f"Error fetching {ticker}: {e}")

if __name__ == "__main__":
    explore_vnstock()
