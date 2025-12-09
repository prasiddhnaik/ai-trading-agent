"""
Simple Backtest Example

This script demonstrates how to run a basic backtest.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.backtest import run_backtest
from src.strategy import RuleBasedStrategy, SignalAggregator


def main():
    """Run a simple backtest."""
    
    print("="*60)
    print("SIMPLE BACKTEST EXAMPLE")
    print("="*60)
    
    # Create strategy
    rule_strategy = RuleBasedStrategy()
    aggregator = SignalAggregator(rule_strategy=rule_strategy)
    
    # Run backtest
    results = run_backtest(
        symbols=['AAPL', 'MSFT'],
        start_date='2023-01-01',
        end_date='2024-12-01',
        strategy=aggregator
    )
    
    # Print results
    print("\n" + "="*60)
    print("BACKTEST RESULTS")
    print("="*60)
    print(f"Final Capital: ${results['final_capital']:,.2f}")
    print(f"Total Return: {results['total_return_pct']:.2f}%")
    print(f"Number of Trades: {results['metrics']['num_trades']}")
    print(f"Win Rate: {results['metrics']['win_rate']:.2f}%")
    print(f"Sharpe Ratio: {results['metrics']['sharpe_ratio']:.2f}")
    print(f"Max Drawdown: {results['metrics']['max_drawdown']:.2f}%")
    print("="*60)


if __name__ == "__main__":
    main()

