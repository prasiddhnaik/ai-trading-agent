"""
Position Sizer - Calculates optimal position sizes based on risk parameters.
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional

from ..utils import logger, config


class PositionSizer:
    """Calculates position sizes based on risk constraints."""
    
    def __init__(self, capital: float = None):
        """
        Initialize position sizer.
        
        Args:
            capital: Total capital available
        """
        self.capital = capital or config.capital
        self.max_position_size_pct = config.get('risk.max_position_size_pct', 5.0) / 100
        self.max_total_exposure_pct = config.get('risk.max_total_exposure_pct', 80.0) / 100
        
        logger.info(f"PositionSizer initialized with capital=${self.capital:,.2f}")
    
    def calculate_position_size(self, 
                               symbol: str,
                               signal: float,
                               current_price: float,
                               volatility: float,
                               current_positions: Dict = None) -> Dict:
        """
        Calculate position size for a trade.
        
        Args:
            symbol: Trading symbol
            signal: Signal strength (-1 to 1)
            current_price: Current price
            volatility: Asset volatility (ATR or std dev)
            current_positions: Dict of current positions
            
        Returns:
            Dict with position sizing information
        """
        current_positions = current_positions or {}
        
        # Base position size (% of capital)
        base_size = self.capital * self.max_position_size_pct
        
        # Adjust for signal strength
        adjusted_size = base_size * abs(signal)
        
        # Adjust for volatility (risk parity approach)
        # Higher volatility = smaller position
        if volatility > 0:
            target_volatility = 0.02  # 2% target volatility
            vol_adjusted_size = adjusted_size * (target_volatility / volatility)
        else:
            vol_adjusted_size = adjusted_size
        
        # Calculate number of shares/units
        quantity = int(vol_adjusted_size / current_price)
        
        # Check against maximum exposure
        current_exposure = sum(pos['value'] for pos in current_positions.values())
        max_exposure = self.capital * self.max_total_exposure_pct
        available_exposure = max_exposure - current_exposure
        
        # Limit quantity if it would exceed max exposure
        if quantity * current_price > available_exposure:
            quantity = int(available_exposure / current_price)
        
        # Calculate actual position value
        position_value = quantity * current_price
        position_pct = (position_value / self.capital) * 100 if self.capital > 0 else 0
        
        result = {
            'symbol': symbol,
            'quantity': quantity,
            'price': current_price,
            'value': position_value,
            'position_pct': position_pct,
            'signal': signal,
            'volatility': volatility
        }
        
        logger.debug(f"Position size for {symbol}: {quantity} shares @ ${current_price:.2f} "
                    f"= ${position_value:,.2f} ({position_pct:.2f}%)")
        
        return result
    
    def calculate_kelly_criterion(self, win_rate: float, avg_win: float, 
                                  avg_loss: float) -> float:
        """
        Calculate Kelly Criterion for position sizing.
        
        Args:
            win_rate: Historical win rate (0-1)
            avg_win: Average winning trade return
            avg_loss: Average losing trade return (positive number)
            
        Returns:
            Optimal position size fraction
        """
        if avg_loss == 0:
            return 0
        
        win_loss_ratio = avg_win / avg_loss
        kelly_fraction = (win_rate * win_loss_ratio - (1 - win_rate)) / win_loss_ratio
        
        # Use half-Kelly for safety
        kelly_fraction = max(0, min(kelly_fraction * 0.5, 0.25))
        
        return kelly_fraction
    
    def update_capital(self, new_capital: float):
        """Update available capital."""
        old_capital = self.capital
        self.capital = new_capital
        logger.info(f"Capital updated: ${old_capital:,.2f} -> ${new_capital:,.2f}")


class RiskFilter:
    """Filters trades based on risk constraints."""
    
    def __init__(self):
        self.max_daily_loss_pct = config.get('risk.max_daily_loss_pct', 3.0) / 100
        self.max_drawdown_pct = config.get('risk.max_drawdown_pct', 15.0) / 100
        self.stop_loss_pct = config.get('risk.stop_loss_pct', 2.0) / 100
        self.take_profit_pct = config.get('risk.take_profit_pct', 6.0) / 100
        
        self.daily_pnl = 0
        self.daily_start_capital = None
        self.peak_capital = None
        self.trading_halted = False
        
        logger.info("RiskFilter initialized")
    
    def check_trade_allowed(self, capital: float, trade_value: float) -> tuple[bool, str]:
        """
        Check if a trade is allowed based on risk constraints.
        
        Args:
            capital: Current capital
            trade_value: Value of proposed trade
            
        Returns:
            Tuple of (allowed: bool, reason: str)
        """
        # Initialize tracking variables
        if self.daily_start_capital is None:
            self.daily_start_capital = capital
        
        if self.peak_capital is None:
            self.peak_capital = capital
        else:
            self.peak_capital = max(self.peak_capital, capital)
        
        # Check if trading is halted
        if self.trading_halted:
            return False, "Trading halted due to risk limits"
        
        # Check daily loss limit
        daily_loss = (capital - self.daily_start_capital) / self.daily_start_capital
        if daily_loss < -self.max_daily_loss_pct:
            self.trading_halted = True
            logger.warning(f"Daily loss limit hit: {daily_loss*100:.2f}%")
            return False, f"Daily loss limit exceeded ({daily_loss*100:.2f}%)"
        
        # Check maximum drawdown
        drawdown = (self.peak_capital - capital) / self.peak_capital
        if drawdown > self.max_drawdown_pct:
            self.trading_halted = True
            logger.warning(f"Max drawdown hit: {drawdown*100:.2f}%")
            return False, f"Maximum drawdown exceeded ({drawdown*100:.2f}%)"
        
        # All checks passed
        return True, "Trade allowed"
    
    def calculate_stop_loss(self, entry_price: float, direction: str) -> float:
        """
        Calculate stop loss price.
        
        Args:
            entry_price: Entry price
            direction: 'long' or 'short'
            
        Returns:
            Stop loss price
        """
        if direction == 'long':
            return entry_price * (1 - self.stop_loss_pct)
        else:  # short
            return entry_price * (1 + self.stop_loss_pct)
    
    def calculate_take_profit(self, entry_price: float, direction: str) -> float:
        """
        Calculate take profit price.
        
        Args:
            entry_price: Entry price
            direction: 'long' or 'short'
            
        Returns:
            Take profit price
        """
        if direction == 'long':
            return entry_price * (1 + self.take_profit_pct)
        else:  # short
            return entry_price * (1 - self.take_profit_pct)
    
    def reset_daily_limits(self, capital: float):
        """Reset daily tracking (call at start of new trading day)."""
        self.daily_start_capital = capital
        self.daily_pnl = 0
        self.trading_halted = False
        logger.info("Daily risk limits reset")
    
    def update_pnl(self, pnl: float):
        """Update daily PnL tracking."""
        self.daily_pnl += pnl


class PortfolioAllocator:
    """Manages allocation across multiple symbols."""
    
    def __init__(self, capital: float = None):
        """
        Initialize portfolio allocator.
        
        Args:
            capital: Total capital
        """
        self.capital = capital or config.capital
        logger.info("PortfolioAllocator initialized")
    
    def allocate_capital(self, signals: Dict[str, float], 
                        prices: Dict[str, float],
                        volatilities: Dict[str, float]) -> Dict[str, Dict]:
        """
        Allocate capital across multiple symbols.
        
        Args:
            signals: Dict of {symbol: signal} 
            prices: Dict of {symbol: price}
            volatilities: Dict of {symbol: volatility}
            
        Returns:
            Dict of {symbol: position_info}
        """
        # Filter to symbols with strong signals
        strong_signals = {
            symbol: signal 
            for symbol, signal in signals.items() 
            if abs(signal) > 0.2
        }
        
        if not strong_signals:
            logger.info("No strong signals, no allocations")
            return {}
        
        # Calculate total signal strength
        total_signal = sum(abs(s) for s in strong_signals.values())
        
        # Allocate proportionally to signal strength
        allocations = {}
        position_sizer = PositionSizer(self.capital)
        
        for symbol, signal in strong_signals.items():
            # Proportional weight
            weight = abs(signal) / total_signal
            
            # Calculate position
            position_info = position_sizer.calculate_position_size(
                symbol=symbol,
                signal=signal,
                current_price=prices.get(symbol, 0),
                volatility=volatilities.get(symbol, 0.02),
                current_positions=allocations
            )
            
            if position_info['quantity'] > 0:
                allocations[symbol] = position_info
        
        logger.info(f"Allocated capital across {len(allocations)} symbols")
        return allocations

