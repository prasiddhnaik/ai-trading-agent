"""
Rule-Based Strategy - Traditional technical analysis strategies.
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional

from ..utils import logger, config


class RuleBasedStrategy:
    """Implements rule-based trading strategies."""
    
    def __init__(self, strategy_config: Optional[Dict] = None):
        """
        Initialize rule-based strategy.
        
        Args:
            strategy_config: Strategy configuration dict
        """
        self.config = strategy_config or config.get('strategy.rule_based', {})
        
        # Get parameters
        self.fast_ma = self.config.get('fast_ma_period', 20)
        self.slow_ma = self.config.get('slow_ma_period', 50)
        self.rsi_period = self.config.get('rsi_period', 14)
        self.rsi_oversold = self.config.get('rsi_oversold', 30)
        self.rsi_overbought = self.config.get('rsi_overbought', 70)
        self.min_volume_ratio = self.config.get('min_volume_ratio', 1.2)
        
        logger.info(f"RuleBasedStrategy initialized with fast_ma={self.fast_ma}, slow_ma={self.slow_ma}")
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate trading signals based on rules.
        
        Args:
            df: DataFrame with features
            
        Returns:
            DataFrame with 'signal' column (-1 to 1)
        """
        df = df.copy()
        df['signal'] = 0.0
        
        # Moving Average Crossover Signal
        ma_signal = self._moving_average_signal(df)
        
        # RSI Signal
        rsi_signal = self._rsi_signal(df)
        
        # Volume Confirmation
        volume_filter = self._volume_filter(df)
        
        # MACD Signal
        macd_signal = self._macd_signal(df)
        
        # Bollinger Bands Signal
        bb_signal = self._bollinger_signal(df)
        
        # Combine signals (weighted average)
        df['signal'] = (
            0.30 * ma_signal +
            0.25 * rsi_signal +
            0.20 * macd_signal +
            0.15 * bb_signal +
            0.10 * volume_filter
        )
        
        # Clip to [-1, 1] range
        df['signal'] = df['signal'].clip(-1, 1)
        
        logger.debug(f"Generated rule-based signals: mean={df['signal'].mean():.3f}")
        return df
    
    def _moving_average_signal(self, df: pd.DataFrame) -> pd.Series:
        """Moving average crossover signal."""
        fast_col = f'sma_{self.fast_ma}'
        slow_col = f'sma_{self.slow_ma}'
        
        if fast_col not in df.columns or slow_col not in df.columns:
            return pd.Series(0, index=df.index)
        
        signal = pd.Series(0.0, index=df.index)
        
        # Bullish: fast MA above slow MA
        bullish = df[fast_col] > df[slow_col]
        signal[bullish] = 1.0
        
        # Bearish: fast MA below slow MA
        bearish = df[fast_col] < df[slow_col]
        signal[bearish] = -1.0
        
        # Smooth the signal
        signal = signal.rolling(window=3).mean()
        
        return signal
    
    def _rsi_signal(self, df: pd.DataFrame) -> pd.Series:
        """RSI-based signal."""
        rsi_col = f'rsi_{self.rsi_period}'
        
        if rsi_col not in df.columns:
            return pd.Series(0, index=df.index)
        
        signal = pd.Series(0.0, index=df.index)
        
        # Oversold -> bullish
        oversold = df[rsi_col] < self.rsi_oversold
        signal[oversold] = 1.0
        
        # Overbought -> bearish
        overbought = df[rsi_col] > self.rsi_overbought
        signal[overbought] = -1.0
        
        # Neutral zone: scale linearly
        neutral = ~(oversold | overbought)
        signal[neutral] = (df[rsi_col][neutral] - 50) / 50
        
        return signal
    
    def _macd_signal(self, df: pd.DataFrame) -> pd.Series:
        """MACD-based signal."""
        if 'macd' not in df.columns or 'macd_signal' not in df.columns:
            return pd.Series(0, index=df.index)
        
        signal = pd.Series(0.0, index=df.index)
        
        # MACD above signal line -> bullish
        bullish = df['macd'] > df['macd_signal']
        signal[bullish] = 1.0
        
        # MACD below signal line -> bearish
        bearish = df['macd'] < df['macd_signal']
        signal[bearish] = -1.0
        
        # Scale by histogram magnitude (stronger signal = larger histogram)
        if 'macd_hist' in df.columns:
            hist_normalized = df['macd_hist'] / df['macd_hist'].rolling(window=50).std()
            signal = signal * hist_normalized.clip(-2, 2) / 2
        
        return signal
    
    def _bollinger_signal(self, df: pd.DataFrame) -> pd.Series:
        """Bollinger Bands mean reversion signal."""
        if 'bb_position' not in df.columns:
            return pd.Series(0, index=df.index)
        
        signal = pd.Series(0.0, index=df.index)
        
        # Below lower band -> oversold -> buy
        oversold = df['bb_position'] < 0.2
        signal[oversold] = 1.0
        
        # Above upper band -> overbought -> sell
        overbought = df['bb_position'] > 0.8
        signal[overbought] = -1.0
        
        # Middle -> neutral, scale based on position
        middle = ~(oversold | overbought)
        signal[middle] = (df['bb_position'][middle] - 0.5) * 2
        
        return signal
    
    def _volume_filter(self, df: pd.DataFrame) -> pd.Series:
        """Volume confirmation filter."""
        if 'volume_ratio' not in df.columns:
            return pd.Series(1, index=df.index)
        
        # High volume -> boost signal
        # Low volume -> reduce signal
        volume_signal = df['volume_ratio'] / self.min_volume_ratio
        volume_signal = volume_signal.clip(0, 2) / 2  # Normalize to [0, 1]
        
        return volume_signal
    
    def get_position_recommendation(self, signal: float) -> str:
        """
        Convert signal to position recommendation.
        
        Args:
            signal: Signal value (-1 to 1)
            
        Returns:
            'long', 'short', or 'flat'
        """
        if signal > 0.3:
            return 'long'
        elif signal < -0.3:
            return 'short'
        else:
            return 'flat'


class TrendFollowingStrategy(RuleBasedStrategy):
    """Trend following variant - only trades in trending markets."""
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate signals only in trending regimes."""
        df = super().generate_signals(df)
        
        # Filter by trend regime
        if 'regime_trending' in df.columns:
            # Reduce signal strength in non-trending markets
            non_trending = df['regime_trending'] == 0
            df.loc[non_trending, 'signal'] *= 0.3
        
        return df


class MeanReversionStrategy(RuleBasedStrategy):
    """Mean reversion variant - trades against the trend."""
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate mean reversion signals."""
        df = df.copy()
        df['signal'] = 0.0
        
        # Primarily use Bollinger Bands for mean reversion
        bb_signal = self._bollinger_signal(df)
        
        # RSI for overbought/oversold
        rsi_signal = self._rsi_signal(df)
        
        # Combine (inverse of trend following)
        df['signal'] = 0.6 * bb_signal + 0.4 * rsi_signal
        
        # Filter by non-trending regime
        if 'regime_trending' in df.columns:
            # Reduce signal in trending markets (mean reversion less reliable)
            trending = df['regime_trending'] == 1
            df.loc[trending, 'signal'] *= 0.3
        
        df['signal'] = df['signal'].clip(-1, 1)
        
        return df

