"""
Backtester - Simulates trading strategy on historical data.
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional
from datetime import datetime

from ..utils import logger, config
from ..market_data import DataIngestor
from ..features import FeaturePipeline
from ..strategy import SignalAggregator
from ..risk import PositionSizer, RiskFilter
from ..execution import OrderManager, Order, OrderSide, OrderType
from ..monitoring import PerformanceTracker


class Backtester:
    """Backtests trading strategies on historical data."""
    
    def __init__(self,
                 strategy: SignalAggregator,
                 initial_capital: float = None,
                 commission: float = None,
                 slippage: float = None):
        """
        Initialize backtester.
        
        Args:
            strategy: Signal aggregator with strategies
            initial_capital: Starting capital
            commission: Commission per trade (as percentage)
            slippage: Slippage per trade (as percentage)
        """
        self.strategy = strategy
        self.initial_capital = initial_capital or config.get('backtest.initial_capital', config.capital)
        self.commission = commission or config.get('backtest.commission', 0.001)
        self.slippage = slippage or config.get('backtest.slippage', 0.0005)
        
        self.capital = self.initial_capital
        self.cash = self.initial_capital
        
        self.position_sizer = PositionSizer(self.capital)
        self.risk_filter = RiskFilter()
        self.order_manager = OrderManager()
        self.performance_tracker = PerformanceTracker(self.initial_capital)
        
        self.current_positions = {}
        self.trades = []
        
        logger.info(f"Backtester initialized with ${self.initial_capital:,.2f}")
    
    def run(self, data: Dict[str, pd.DataFrame]) -> Dict:
        """
        Run backtest on historical data.
        
        Args:
            data: Dict of {symbol: DataFrame with OHLCV and features}
            
        Returns:
            Dict with backtest results
        """
        logger.info("Starting backtest...")
        
        # Get all timestamps (assuming all symbols have same timeframe)
        first_symbol = list(data.keys())[0]
        timestamps = data[first_symbol].index
        
        # Iterate through each timestamp
        for i, timestamp in enumerate(timestamps):
            if i % 100 == 0:
                logger.info(f"Backtest progress: {i}/{len(timestamps)} ({i/len(timestamps)*100:.1f}%)")
            
            # Get current bar for each symbol
            current_bars = {}
            for symbol, df in data.items():
                if timestamp in df.index:
                    current_bars[symbol] = df.loc[timestamp]
            
            # Process this timestamp
            self._process_bar(timestamp, current_bars)
        
        # Close all positions at end
        self._close_all_positions(timestamps[-1], current_bars)
        
        logger.info("Backtest complete")
        
        return self._generate_results()
    
    def _process_bar(self, timestamp, bars: Dict[str, pd.Series]):
        """Process a single bar (timestamp) across all symbols."""
        
        # Update positions with current prices
        current_prices = {symbol: bar['close'] for symbol, bar in bars.items()}
        self._update_positions(current_prices)
        
        # Check risk limits
        allowed, reason = self.risk_filter.check_trade_allowed(self.capital, 0)
        if not allowed:
            logger.warning(f"Trading not allowed: {reason}")
            return
        
        # Generate signals for each symbol
        for symbol, bar in bars.items():
            signal = bar.get('final_signal', 0)
            
            if abs(signal) < 0.2:  # Signal too weak
                continue
            
            # Get current position
            current_position = self.current_positions.get(symbol)
            current_side = 'flat'
            if current_position:
                current_side = 'long' if current_position['quantity'] > 0 else 'short'
            
            # Determine target position
            if signal > 0.5:
                target_side = 'long'
            elif signal < -0.5:
                target_side = 'short'
            else:
                target_side = 'flat'
            
            # Execute trades if position change needed
            if target_side != current_side:
                self._execute_trade(symbol, bar, target_side, current_side, signal)
        
        # Update equity curve
        self.performance_tracker.update_equity(self.capital)
    
    def _execute_trade(self, symbol: str, bar: pd.Series, 
                      target_side: str, current_side: str, signal: float):
        """Execute a trade."""
        current_price = bar['close']
        volatility = bar.get('volatility_20', 0.02)
        
        # Close existing position first if needed
        if current_side != 'flat':
            self._close_position(symbol, current_price)
        
        # Open new position if not flat
        if target_side != 'flat':
            self._open_position(symbol, current_price, volatility, signal, target_side)
    
    def _open_position(self, symbol: str, price: float, volatility: float, 
                      signal: float, side: str):
        """Open a new position."""
        # Calculate position size
        position_info = self.position_sizer.calculate_position_size(
            symbol=symbol,
            signal=signal,
            current_price=price,
            volatility=volatility,
            current_positions=self.current_positions
        )
        
        quantity = position_info['quantity']
        if quantity == 0:
            return
        
        # Apply slippage
        execution_price = price * (1 + self.slippage if side == 'long' else 1 - self.slippage)
        
        # Calculate cost
        cost = quantity * execution_price
        commission_cost = cost * self.commission
        total_cost = cost + commission_cost
        
        # Check if we have enough cash
        if total_cost > self.cash:
            logger.debug(f"Insufficient cash for {symbol}: need ${total_cost:.2f}, have ${self.cash:.2f}")
            return
        
        # Update cash
        self.cash -= total_cost
        
        # Record position
        self.current_positions[symbol] = {
            'symbol': symbol,
            'quantity': quantity if side == 'long' else -quantity,
            'entry_price': execution_price,
            'entry_time': datetime.now(),
            'side': side
        }
        
        logger.debug(f"Opened {side} position: {quantity} {symbol} @ ${execution_price:.2f}")
    
    def _close_position(self, symbol: str, price: float):
        """Close a position."""
        if symbol not in self.current_positions:
            return
        
        position = self.current_positions[symbol]
        quantity = abs(position['quantity'])
        side = position['side']
        entry_price = position['entry_price']
        
        # Apply slippage
        execution_price = price * (1 - self.slippage if side == 'long' else 1 + self.slippage)
        
        # Calculate proceeds
        proceeds = quantity * execution_price
        commission_cost = proceeds * self.commission
        net_proceeds = proceeds - commission_cost
        
        # Update cash
        self.cash += net_proceeds
        
        # Calculate PnL
        if side == 'long':
            pnl = (execution_price - entry_price) * quantity - (commission_cost * 2)
        else:  # short
            pnl = (entry_price - execution_price) * quantity - (commission_cost * 2)
        
        pnl_pct = (pnl / (quantity * entry_price)) * 100
        
        # Record trade
        trade = {
            'symbol': symbol,
            'side': side,
            'quantity': quantity,
            'entry_price': entry_price,
            'exit_price': execution_price,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'commission': commission_cost * 2,
            'entry_time': position['entry_time'],
            'exit_time': datetime.now(),
            'duration': 0  # Would calculate from timestamps
        }
        
        self.trades.append(trade)
        self.performance_tracker.record_trade(trade)
        
        # Remove position
        del self.current_positions[symbol]
        
        logger.debug(f"Closed {side} position: {quantity} {symbol} @ ${execution_price:.2f}, PnL: ${pnl:.2f}")
    
    def _close_all_positions(self, timestamp, bars: Dict[str, pd.Series]):
        """Close all open positions at end of backtest."""
        for symbol in list(self.current_positions.keys()):
            if symbol in bars:
                price = bars[symbol]['close']
                self._close_position(symbol, price)
    
    def _update_positions(self, prices: Dict[str, float]):
        """Update position values and capital."""
        position_value = 0
        
        for symbol, position in self.current_positions.items():
            current_price = prices.get(symbol, position['entry_price'])
            quantity = abs(position['quantity'])
            position_value += quantity * current_price
        
        self.capital = self.cash + position_value
        self.position_sizer.update_capital(self.capital)
    
    def _generate_results(self) -> Dict:
        """Generate backtest results."""
        metrics = self.performance_tracker.get_metrics()
        
        results = {
            'metrics': metrics,
            'trades': self.trades,
            'equity_curve': self.performance_tracker.get_equity_curve_df(),
            'final_capital': self.capital,
            'total_return_pct': ((self.capital - self.initial_capital) / self.initial_capital) * 100
        }
        
        return results
    
    def print_results(self):
        """Print backtest results."""
        self.performance_tracker.print_summary()


def run_backtest(symbols: list, 
                start_date: str,
                end_date: str,
                strategy: SignalAggregator) -> Dict:
    """
    Convenience function to run a backtest.
    
    Args:
        symbols: List of symbols to trade
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        strategy: Strategy to test
        
    Returns:
        Backtest results dict
    """
    logger.info(f"Running backtest for {symbols} from {start_date} to {end_date}")
    
    # Fetch data
    data_ingestor = DataIngestor()
    feature_pipeline = FeaturePipeline()
    
    data = {}
    for symbol in symbols:
        df = data_ingestor.fetch_historical(
            symbol,
            start_date=pd.to_datetime(start_date),
            end_date=pd.to_datetime(end_date)
        )
        
        if df.empty:
            logger.warning(f"No data for {symbol}")
            continue
        
        # Create features
        df = feature_pipeline.create_features(df, fit_scaler=True)
        
        # Generate signals
        df = strategy.generate_signals(df)
        
        data[symbol] = df
    
    if not data:
        logger.error("No data available for backtest")
        return {}
    
    # Run backtest
    backtester = Backtester(strategy)
    results = backtester.run(data)
    backtester.print_results()
    
    return results

