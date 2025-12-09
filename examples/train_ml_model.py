"""
ML Model Training Example

This script demonstrates how to train an ML model on historical data.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.market_data import DataIngestor
from src.features import FeaturePipeline
from src.strategy import MLStrategy


def main():
    """Train an ML model."""
    
    print("="*60)
    print("ML MODEL TRAINING EXAMPLE")
    print("="*60)
    
    # Fetch historical data
    print("\n1. Fetching historical data...")
    ingestor = DataIngestor()
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)
    
    symbols = ['AAPL', 'MSFT', 'GOOGL']
    all_data = []
    
    for symbol in symbols:
        print(f"   Fetching {symbol}...")
        df = ingestor.fetch_historical(symbol, start_date, end_date)
        if not df.empty:
            all_data.append(df)
    
    # Combine data
    import pandas as pd
    combined_data = pd.concat(all_data)
    print(f"   Total rows: {len(combined_data)}")
    
    # Create ML strategy
    print("\n2. Initializing ML strategy...")
    pipeline = FeaturePipeline()
    ml_strategy = MLStrategy(
        model=None,
        feature_pipeline=pipeline
    )
    
    # Train model
    print("\n3. Training model...")
    ml_strategy.train(combined_data, horizon=5)
    
    # Save model
    print("\n4. Saving model...")
    model_path = Path(__file__).parent.parent / 'data' / 'models' / 'example_ml_model.pkl'
    ml_strategy.save_model(str(model_path))
    
    print(f"\n✅ Model saved to: {model_path}")
    print("\nYou can now use this model in your trading strategy!")
    print("="*60)


if __name__ == "__main__":
    main()

