"""
Data Fetching Example

This script demonstrates how to fetch and store historical data.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.market_data import DataIngestor, DataStore, DataValidator


def main():
    """Fetch and store data for multiple symbols."""
    
    print("="*60)
    print("DATA FETCHING EXAMPLE")
    print("="*60)
    
    # Initialize components
    ingestor = DataIngestor()
    store = DataStore()
    validator = DataValidator()
    
    # Configuration
    symbols = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'SPY']
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)
    timeframe = '5min'
    
    print(f"\nFetching data for: {', '.join(symbols)}")
    print(f"Period: {start_date.date()} to {end_date.date()}")
    print(f"Timeframe: {timeframe}\n")
    
    # Fetch and store data for each symbol
    for i, symbol in enumerate(symbols, 1):
        print(f"[{i}/{len(symbols)}] Processing {symbol}...")
        
        # Fetch data
        df = ingestor.fetch_historical(symbol, start_date, end_date, timeframe)
        
        if df.empty:
            print(f"   ⚠️  No data received for {symbol}")
            continue
        
        print(f"   ✓ Fetched {len(df)} bars")
        
        # Validate data
        df_clean, report = validator.validate_ohlcv(df)
        
        if report['valid']:
            print(f"   ✓ Validation passed ({report['cleaned_rows']} clean rows)")
        else:
            print(f"   ⚠️  Validation issues: {', '.join(report['issues'])}")
        
        # Store data
        store.save_raw_data(symbol, df_clean, timeframe)
        print(f"   ✓ Saved to storage\n")
    
    print("="*60)
    print("Data fetching complete!")
    print("\nStored data can be found in: data/raw/")
    print("="*60)


if __name__ == "__main__":
    main()

