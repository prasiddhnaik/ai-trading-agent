"""
Database Usage Example

This script demonstrates how to use the database with the trading agent.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import DatabaseManager


def main():
    """Demonstrate database operations."""
    
    print("="*60)
    print("DATABASE USAGE EXAMPLE")
    print("="*60)
    
    # Initialize database
    print("\n[1] Initializing database connection...")
    db = DatabaseManager()
    print("✅ Connected to database")
    
    # Example 1: Save market data
    print("\n[2] Saving sample market data...")
    dates = pd.date_range(end=datetime.now(), periods=100, freq='5min')
    sample_data = pd.DataFrame({
        'open': np.random.randn(100).cumsum() + 150,
        'high': np.random.randn(100).cumsum() + 151,
        'low': np.random.randn(100).cumsum() + 149,
        'close': np.random.randn(100).cumsum() + 150,
        'volume': np.random.randint(10000, 100000, 100)
    }, index=dates)
    
    db.save_market_data(sample_data, 'EXAMPLE', '5min')
    print("✅ Saved 100 bars of market data")
    
    # Example 2: Load market data
    print("\n[3] Loading market data back...")
    loaded_data = db.load_market_data('EXAMPLE', '5min')
    print(f"✅ Loaded {len(loaded_data)} bars")
    print(f"   Date range: {loaded_data.index.min()} to {loaded_data.index.max()}")
    
    # Example 3: Save an order
    print("\n[4] Saving sample order...")
    order = {
        'order_id': 'TEST_001',
        'broker_order_id': None,
        'symbol': 'EXAMPLE',
        'side': 'buy',
        'quantity': 10,
        'filled_quantity': 10,
        'order_type': 'market',
        'limit_price': None,
        'stop_price': None,
        'filled_price': 150.25,
        'commission': 1.50,
        'status': 'filled',
        'created_at': datetime.now(),
        'submitted_at': datetime.now(),
        'filled_at': datetime.now()
    }
    
    db.save_order(order)
    print("✅ Order saved")
    
    # Example 4: Save a position
    print("\n[5] Saving sample position...")
    position = {
        'symbol': 'EXAMPLE',
        'quantity': 10,
        'avg_price': 150.25,
        'current_price': 152.00,
        'unrealized_pnl': 17.50,  # (152 - 150.25) * 10
        'realized_pnl': 0,
        'opened_at': datetime.now(),
        'status': 'open'
    }
    
    db.save_position(position)
    print("✅ Position saved")
    
    # Example 5: Get open positions
    print("\n[6] Retrieving open positions...")
    positions = db.get_open_positions()
    if not positions.empty:
        print(f"✅ Found {len(positions)} open position(s)")
        for _, pos in positions.iterrows():
            print(f"   {pos['symbol']}: {pos['side']} {abs(pos['quantity'])} @ ${pos['avg_price']:.2f}")
            print(f"   Unrealized PnL: ${pos['unrealized_pnl']:.2f}")
    
    # Example 6: Save a completed trade
    print("\n[7] Saving sample trade...")
    trade = {
        'symbol': 'EXAMPLE',
        'side': 'long',
        'quantity': 10,
        'entry_price': 150.25,
        'exit_price': 152.00,
        'pnl': 17.50,
        'pnl_pct': 1.16,
        'commission': 3.00,
        'entry_time': datetime.now() - timedelta(hours=2),
        'exit_time': datetime.now(),
        'duration_seconds': 7200,
        'strategy': 'example_strategy',
        'signal_strength': 0.75
    }
    
    db.save_trade(trade)
    print("✅ Trade saved")
    
    # Example 7: Get performance summary
    print("\n[8] Getting performance summary...")
    summary = db.get_performance_summary()
    if summary:
        print("✅ Performance Summary:")
        print(f"   Total Trades: {summary.get('total_trades', 0)}")
        print(f"   Win Rate: {summary.get('win_rate', 0):.2f}%")
        print(f"   Avg Win: ${summary.get('avg_win', 0):.2f}")
        print(f"   Avg Loss: ${summary.get('avg_loss', 0):.2f}")
        print(f"   Total PnL: ${summary.get('total_pnl', 0):.2f}")
    
    # Example 8: Save equity point
    print("\n[9] Saving equity curve point...")
    db.save_equity_point(
        capital=100017.50,
        cash=98500.00,
        position_value=1517.50,
        num_positions=1
    )
    print("✅ Equity point saved")
    
    # Example 9: Log risk event
    print("\n[10] Logging risk event...")
    db.log_risk_event({
        'event_type': 'position_size_warning',
        'severity': 'warning',
        'message': 'Position approaching max size limit',
        'capital': 100000,
        'threshold_value': 5.0,
        'actual_value': 4.5,
        'action_taken': 'monitored'
    })
    print("✅ Risk event logged")
    
    # Example 10: Query custom data
    print("\n[11] Running custom query...")
    custom_query = """
        SELECT symbol, COUNT(*) as count, AVG(pnl) as avg_pnl
        FROM trades
        GROUP BY symbol
    """
    
    results = db.execute_query(custom_query)
    if not results.empty:
        print("✅ Query results:")
        print(results.to_string(index=False))
    
    # Example 11: Set agent state
    print("\n[12] Setting agent state...")
    db.set_agent_state('example_run', str(datetime.now()))
    state_value = db.get_agent_state('example_run')
    print(f"✅ Agent state set and retrieved: {state_value}")
    
    print("\n" + "="*60)
    print("DATABASE EXAMPLE COMPLETE")
    print("="*60)
    
    print("\n📊 Summary:")
    print("  • Saved market data")
    print("  • Created orders and positions")
    print("  • Logged trades and performance")
    print("  • Tracked equity curve")
    print("  • Monitored risk events")
    print("  • Ran custom queries")
    
    print("\n🔍 You can now:")
    print("  • Connect with: psql trading_agent")
    print("  • Query data: SELECT * FROM trades;")
    print("  • View positions: SELECT * FROM v_open_positions;")
    print("  • Check performance: SELECT * FROM v_performance_summary;")
    
    print("\n" + "="*60)
    
    # Close database
    db.close()


if __name__ == "__main__":
    main()

