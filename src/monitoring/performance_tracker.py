"""
Performance Tracker - Tracks and calculates performance metrics.
"""

import pandas as pd
import numpy as np
from typing import Dict, List
from datetime import datetime

from ..utils import logger


class PerformanceTracker:
    """Tracks trading performance metrics."""
    
    def __init__(self, initial_capital: float):
        """
        Initialize performance tracker.
        
        Args:
            initial_capital: Starting capital
        """
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.peak_capital = initial_capital
        
        self.trades: List[Dict] = []
        self.equity_curve: List[Dict] = []
        
        self.start_time = datetime.now()
        
        logger.info(f"PerformanceTracker initialized with ${initial_capital:,.2f}")
    
    def record_trade(self, trade: Dict):
        """
        Record a completed trade.
        
        Args:
            trade: Dict with trade information
        """
        self.trades.append({
            'timestamp': datetime.now(),
            'symbol': trade.get('symbol'),
            'side': trade.get('side'),
            'quantity': trade.get('quantity'),
            'entry_price': trade.get('entry_price'),
            'exit_price': trade.get('exit_price'),
            'pnl': trade.get('pnl', 0),
            'pnl_pct': trade.get('pnl_pct', 0),
            'commission': trade.get('commission', 0),
            'duration': trade.get('duration', 0)
        })
    
    def update_equity(self, capital: float):
        """Update equity curve."""
        self.current_capital = capital
        self.peak_capital = max(self.peak_capital, capital)
        
        self.equity_curve.append({
            'timestamp': datetime.now(),
            'capital': capital
        })
    
    def get_metrics(self) -> Dict:
        """Calculate performance metrics."""
        if not self.trades:
            return self._empty_metrics()
        
        df_trades = pd.DataFrame(self.trades)
        
        # Basic metrics
        total_return = (self.current_capital - self.initial_capital) / self.initial_capital
        total_return_pct = total_return * 100
        
        # Trade statistics
        num_trades = len(df_trades)
        winning_trades = df_trades[df_trades['pnl'] > 0]
        losing_trades = df_trades[df_trades['pnl'] < 0]
        
        num_wins = len(winning_trades)
        num_losses = len(losing_trades)
        win_rate = (num_wins / num_trades * 100) if num_trades > 0 else 0
        
        avg_win = winning_trades['pnl'].mean() if num_wins > 0 else 0
        avg_loss = abs(losing_trades['pnl'].mean()) if num_losses > 0 else 0
        
        # Risk metrics
        max_drawdown = self._calculate_max_drawdown()
        sharpe_ratio = self._calculate_sharpe_ratio()
        profit_factor = self._calculate_profit_factor()
        
        # Return metrics
        avg_trade_return = df_trades['pnl'].mean()
        best_trade = df_trades['pnl'].max()
        worst_trade = df_trades['pnl'].min()
        
        return {
            # Capital
            'initial_capital': self.initial_capital,
            'current_capital': self.current_capital,
            'total_return': total_return_pct,
            
            # Trade stats
            'num_trades': num_trades,
            'num_wins': num_wins,
            'num_losses': num_losses,
            'win_rate': win_rate,
            
            # Returns
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'avg_trade_return': avg_trade_return,
            'best_trade': best_trade,
            'worst_trade': worst_trade,
            
            # Risk metrics
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe_ratio,
            'profit_factor': profit_factor,
            
            # Risk/Reward
            'risk_reward_ratio': avg_win / avg_loss if avg_loss > 0 else 0,
            'expectancy': (win_rate/100 * avg_win) - ((1-win_rate/100) * avg_loss),
            
            # Time
            'trading_days': (datetime.now() - self.start_time).days,
        }
    
    def _empty_metrics(self) -> Dict:
        """Return empty metrics dict."""
        return {
            'initial_capital': self.initial_capital,
            'current_capital': self.current_capital,
            'total_return': 0,
            'num_trades': 0,
            'num_wins': 0,
            'num_losses': 0,
            'win_rate': 0,
            'avg_win': 0,
            'avg_loss': 0,
            'avg_trade_return': 0,
            'best_trade': 0,
            'worst_trade': 0,
            'max_drawdown': 0,
            'sharpe_ratio': 0,
            'profit_factor': 0,
            'risk_reward_ratio': 0,
            'expectancy': 0,
            'trading_days': 0,
        }
    
    def _calculate_max_drawdown(self) -> float:
        """Calculate maximum drawdown percentage."""
        if not self.equity_curve:
            return 0
        
        df = pd.DataFrame(self.equity_curve)
        df['peak'] = df['capital'].cummax()
        df['drawdown'] = (df['capital'] - df['peak']) / df['peak']
        
        max_dd = abs(df['drawdown'].min()) * 100
        return max_dd
    
    def _calculate_sharpe_ratio(self, risk_free_rate: float = 0.02) -> float:
        """Calculate Sharpe ratio."""
        if not self.trades:
            return 0
        
        df_trades = pd.DataFrame(self.trades)
        returns = df_trades['pnl_pct'] / 100
        
        if len(returns) < 2:
            return 0
        
        excess_returns = returns - (risk_free_rate / 252)  # Daily risk-free rate
        sharpe = (excess_returns.mean() / excess_returns.std()) * np.sqrt(252) if returns.std() > 0 else 0
        
        return sharpe
    
    def _calculate_profit_factor(self) -> float:
        """Calculate profit factor (gross profit / gross loss)."""
        if not self.trades:
            return 0
        
        df_trades = pd.DataFrame(self.trades)
        
        gross_profit = df_trades[df_trades['pnl'] > 0]['pnl'].sum()
        gross_loss = abs(df_trades[df_trades['pnl'] < 0]['pnl'].sum())
        
        if gross_loss == 0:
            return gross_profit if gross_profit > 0 else 0
        
        return gross_profit / gross_loss
    
    def print_summary(self):
        """Print performance summary."""
        metrics = self.get_metrics()
        
        print("\n" + "="*50)
        print("PERFORMANCE SUMMARY")
        print("="*50)
        print(f"Initial Capital:    ${metrics['initial_capital']:>12,.2f}")
        print(f"Current Capital:    ${metrics['current_capital']:>12,.2f}")
        print(f"Total Return:       {metrics['total_return']:>12.2f}%")
        print(f"Max Drawdown:       {metrics['max_drawdown']:>12.2f}%")
        print("-"*50)
        print(f"Total Trades:       {metrics['num_trades']:>12}")
        print(f"Winning Trades:     {metrics['num_wins']:>12}")
        print(f"Losing Trades:      {metrics['num_losses']:>12}")
        print(f"Win Rate:           {metrics['win_rate']:>12.2f}%")
        print("-"*50)
        print(f"Avg Win:            ${metrics['avg_win']:>12,.2f}")
        print(f"Avg Loss:           ${metrics['avg_loss']:>12,.2f}")
        print(f"Risk/Reward:        {metrics['risk_reward_ratio']:>12.2f}")
        print(f"Profit Factor:      {metrics['profit_factor']:>12.2f}")
        print(f"Sharpe Ratio:       {metrics['sharpe_ratio']:>12.2f}")
        print("-"*50)
        print(f"Best Trade:         ${metrics['best_trade']:>12,.2f}")
        print(f"Worst Trade:        ${metrics['worst_trade']:>12,.2f}")
        print(f"Avg Trade:          ${metrics['avg_trade_return']:>12,.2f}")
        print(f"Expectancy:         ${metrics['expectancy']:>12,.2f}")
        print("="*50 + "\n")
    
    def get_equity_curve_df(self) -> pd.DataFrame:
        """Get equity curve as DataFrame."""
        if not self.equity_curve:
            return pd.DataFrame()
        
        df = pd.DataFrame(self.equity_curve)
        df.set_index('timestamp', inplace=True)
        return df
    
    def get_trades_df(self) -> pd.DataFrame:
        """Get trades as DataFrame."""
        if not self.trades:
            return pd.DataFrame()
        
        return pd.DataFrame(self.trades)

