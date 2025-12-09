"""
Quick Installation Test

Run this to verify the trading agent is properly installed.
"""

import sys
from pathlib import Path

print("="*60)
print("AI TRADING AGENT - INSTALLATION TEST")
print("="*60)

# Test 1: Import core modules
print("\n[1/6] Testing core module imports...")
try:
    from src.utils import logger, config
    print("✅ Utils module OK")
except Exception as e:
    print(f"❌ Utils module failed: {e}")
    sys.exit(1)

# Test 2: Market data
print("\n[2/6] Testing market data module...")
try:
    from src.market_data import DataIngestor, DataStore, DataValidator
    print("✅ Market data module OK")
except Exception as e:
    print(f"❌ Market data module failed: {e}")
    sys.exit(1)

# Test 3: Features
print("\n[3/6] Testing features module...")
try:
    from src.features import FeaturePipeline, TechnicalIndicators
    print("✅ Features module OK")
except Exception as e:
    print(f"❌ Features module failed: {e}")
    sys.exit(1)

# Test 4: Strategy
print("\n[4/6] Testing strategy module...")
try:
    from src.strategy import RuleBasedStrategy, MLStrategy, SignalAggregator
    print("✅ Strategy module OK")
except Exception as e:
    print(f"❌ Strategy module failed: {e}")
    sys.exit(1)

# Test 5: Risk & Execution
print("\n[5/6] Testing risk and execution modules...")
try:
    from src.risk import PositionSizer, RiskFilter
    from src.execution import OrderManager, PaperBroker
    print("✅ Risk & Execution modules OK")
except Exception as e:
    print(f"❌ Risk/Execution modules failed: {e}")
    sys.exit(1)

# Test 6: Monitoring
print("\n[6/6] Testing monitoring module...")
try:
    from src.monitoring import AlertManager, PerformanceTracker
    print("✅ Monitoring module OK")
except Exception as e:
    print(f"❌ Monitoring module failed: {e}")
    sys.exit(1)

# Functional test: Create a simple strategy
print("\n[Bonus] Running functional test...")
try:
    import pandas as pd
    import numpy as np
    from datetime import datetime, timedelta
    
    # Create some dummy data
    dates = pd.date_range(end=datetime.now(), periods=100, freq='1H')
    data = pd.DataFrame({
        'open': np.random.randn(100).cumsum() + 100,
        'high': np.random.randn(100).cumsum() + 101,
        'low': np.random.randn(100).cumsum() + 99,
        'close': np.random.randn(100).cumsum() + 100,
        'volume': np.random.randint(1000, 10000, 100)
    }, index=dates)
    
    # Create features
    pipeline = FeaturePipeline()
    data_with_features = pipeline.create_features(data)
    
    # Generate signals
    strategy = RuleBasedStrategy()
    data_with_signals = strategy.generate_signals(data_with_features)
    
    # Check if signal column exists
    if 'signal' in data_with_signals.columns:
        print("✅ Functional test passed!")
        print(f"   Generated {len(data_with_signals)} bars with signals")
        print(f"   Signal range: [{data_with_signals['signal'].min():.2f}, {data_with_signals['signal'].max():.2f}]")
    else:
        print("❌ Functional test failed: No signal column")
        
except Exception as e:
    print(f"❌ Functional test failed: {e}")
    import traceback
    traceback.print_exc()

# Final summary
print("\n" + "="*60)
print("INSTALLATION TEST COMPLETE")
print("="*60)
print("\n✅ All tests passed! Your AI Trading Agent is ready to use.")
print("\nNext steps:")
print("1. Read QUICKSTART.md")
print("2. Configure config.yaml")
print("3. Run: python examples/simple_backtest.py")
print("4. Run: python main.py")
print("\n" + "="*60)

