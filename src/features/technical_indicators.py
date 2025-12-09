"""
Technical Indicators - Computes various technical analysis indicators.
"""

import pandas as pd
import numpy as np
from typing import Optional

from ..utils import logger


class TechnicalIndicators:
    """Computes technical indicators for trading strategies."""
    
    @staticmethod
    def add_sma(df: pd.DataFrame, period: int, column: str = 'close') -> pd.DataFrame:
        """Add Simple Moving Average."""
        col_name = f'sma_{period}'
        df[col_name] = df[column].rolling(window=period).mean()
        return df
    
    @staticmethod
    def add_ema(df: pd.DataFrame, period: int, column: str = 'close') -> pd.DataFrame:
        """Add Exponential Moving Average."""
        col_name = f'ema_{period}'
        df[col_name] = df[column].ewm(span=period, adjust=False).mean()
        return df
    
    @staticmethod
    def add_rsi(df: pd.DataFrame, period: int = 14, column: str = 'close') -> pd.DataFrame:
        """Add Relative Strength Index."""
        delta = df[column].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        df[f'rsi_{period}'] = 100 - (100 / (1 + rs))
        return df
    
    @staticmethod
    def add_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, 
                 signal: int = 9, column: str = 'close') -> pd.DataFrame:
        """Add MACD indicator."""
        ema_fast = df[column].ewm(span=fast, adjust=False).mean()
        ema_slow = df[column].ewm(span=slow, adjust=False).mean()
        
        df['macd'] = ema_fast - ema_slow
        df['macd_signal'] = df['macd'].ewm(span=signal, adjust=False).mean()
        df['macd_hist'] = df['macd'] - df['macd_signal']
        return df
    
    @staticmethod
    def add_bollinger_bands(df: pd.DataFrame, period: int = 20, std_dev: float = 2.0,
                           column: str = 'close') -> pd.DataFrame:
        """Add Bollinger Bands."""
        sma = df[column].rolling(window=period).mean()
        std = df[column].rolling(window=period).std()
        
        df['bb_middle'] = sma
        df['bb_upper'] = sma + (std * std_dev)
        df['bb_lower'] = sma - (std * std_dev)
        
        # BB position (where price is relative to bands)
        df['bb_position'] = (df[column] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
        return df
    
    @staticmethod
    def add_atr(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """Add Average True Range."""
        high_low = df['high'] - df['low']
        high_close = abs(df['high'] - df['close'].shift())
        low_close = abs(df['low'] - df['close'].shift())
        
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df[f'atr_{period}'] = true_range.rolling(window=period).mean()
        return df
    
    @staticmethod
    def add_adx(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """Add Average Directional Index."""
        # Calculate directional movement
        high_diff = df['high'].diff()
        low_diff = -df['low'].diff()
        
        pos_dm = high_diff.where((high_diff > low_diff) & (high_diff > 0), 0)
        neg_dm = low_diff.where((low_diff > high_diff) & (low_diff > 0), 0)
        
        # Calculate ATR
        high_low = df['high'] - df['low']
        high_close = abs(df['high'] - df['close'].shift())
        low_close = abs(df['low'] - df['close'].shift())
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = true_range.rolling(window=period).mean()
        
        # Calculate directional indicators
        pos_di = 100 * (pos_dm.rolling(window=period).mean() / atr)
        neg_di = 100 * (neg_dm.rolling(window=period).mean() / atr)
        
        # Calculate ADX
        dx = 100 * abs(pos_di - neg_di) / (pos_di + neg_di)
        df[f'adx_{period}'] = dx.rolling(window=period).mean()
        
        df[f'di_plus_{period}'] = pos_di
        df[f'di_minus_{period}'] = neg_di
        return df
    
    @staticmethod
    def add_obv(df: pd.DataFrame) -> pd.DataFrame:
        """Add On-Balance Volume."""
        obv = [0]
        for i in range(1, len(df)):
            if df['close'].iloc[i] > df['close'].iloc[i-1]:
                obv.append(obv[-1] + df['volume'].iloc[i])
            elif df['close'].iloc[i] < df['close'].iloc[i-1]:
                obv.append(obv[-1] - df['volume'].iloc[i])
            else:
                obv.append(obv[-1])
        
        df['obv'] = obv
        return df
    
    @staticmethod
    def add_stochastic(df: pd.DataFrame, k_period: int = 14, 
                      d_period: int = 3) -> pd.DataFrame:
        """Add Stochastic Oscillator."""
        low_min = df['low'].rolling(window=k_period).min()
        high_max = df['high'].rolling(window=k_period).max()
        
        df['stoch_k'] = 100 * (df['close'] - low_min) / (high_max - low_min)
        df['stoch_d'] = df['stoch_k'].rolling(window=d_period).mean()
        return df
    
    @staticmethod
    def add_volume_indicators(df: pd.DataFrame, period: int = 20) -> pd.DataFrame:
        """Add volume-based indicators."""
        # Volume moving average
        df[f'volume_ma_{period}'] = df['volume'].rolling(window=period).mean()
        
        # Volume ratio
        df['volume_ratio'] = df['volume'] / df[f'volume_ma_{period}']
        
        # Volume change
        df['volume_change'] = df['volume'].pct_change()
        
        return df
    
    @staticmethod
    def add_all_indicators(df: pd.DataFrame, config: dict = None) -> pd.DataFrame:
        """
        Add all technical indicators based on configuration.
        
        Args:
            df: DataFrame with OHLCV data
            config: Configuration dict (optional)
            
        Returns:
            DataFrame with all indicators
        """
        if df.empty:
            return df
        
        df = df.copy()
        
        try:
            # Moving averages
            df = TechnicalIndicators.add_sma(df, 20)
            df = TechnicalIndicators.add_sma(df, 50)
            df = TechnicalIndicators.add_sma(df, 200)
            df = TechnicalIndicators.add_ema(df, 12)
            df = TechnicalIndicators.add_ema(df, 26)
            
            # Momentum indicators
            df = TechnicalIndicators.add_rsi(df, 14)
            df = TechnicalIndicators.add_macd(df)
            df = TechnicalIndicators.add_stochastic(df)
            
            # Volatility indicators
            df = TechnicalIndicators.add_bollinger_bands(df)
            df = TechnicalIndicators.add_atr(df, 14)
            
            # Trend indicators
            df = TechnicalIndicators.add_adx(df, 14)
            
            # Volume indicators
            df = TechnicalIndicators.add_obv(df)
            df = TechnicalIndicators.add_volume_indicators(df, 20)
            
            logger.info(f"Added {len(df.columns)} total columns (including indicators)")
            
        except Exception as e:
            logger.error(f"Error adding indicators: {e}")
        
        return df


class Returns:
    """Calculate various return metrics."""
    
    @staticmethod
    def add_returns(df: pd.DataFrame, periods: list = [1, 5, 15, 30]) -> pd.DataFrame:
        """Add return columns for different periods."""
        for period in periods:
            df[f'returns_{period}'] = df['close'].pct_change(periods=period)
        return df
    
    @staticmethod
    def add_log_returns(df: pd.DataFrame, periods: list = [1, 5, 15]) -> pd.DataFrame:
        """Add log return columns."""
        for period in periods:
            df[f'log_returns_{period}'] = np.log(df['close'] / df['close'].shift(period))
        return df
    
    @staticmethod
    def add_volatility(df: pd.DataFrame, periods: list = [10, 20, 50]) -> pd.DataFrame:
        """Add rolling volatility."""
        returns = df['close'].pct_change()
        for period in periods:
            df[f'volatility_{period}'] = returns.rolling(window=period).std() * np.sqrt(period)
        return df


class RegimeDetection:
    """Detect market regimes (trending, ranging, volatile, calm)."""
    
    @staticmethod
    def add_trend_regime(df: pd.DataFrame, period: int = 50) -> pd.DataFrame:
        """
        Detect trending vs ranging regime.
        Uses ADX: >25 = trending, <20 = ranging
        """
        if f'adx_{period}' not in df.columns:
            df = TechnicalIndicators.add_adx(df, period)
        
        df['regime_trending'] = (df[f'adx_{period}'] > 25).astype(int)
        return df
    
    @staticmethod
    def add_volatility_regime(df: pd.DataFrame, period: int = 20) -> pd.DataFrame:
        """
        Detect high vs low volatility regime.
        Uses percentile of ATR.
        """
        if f'atr_{period}' not in df.columns:
            df = TechnicalIndicators.add_atr(df, period)
        
        atr_percentile = df[f'atr_{period}'].rolling(window=100).apply(
            lambda x: (x.iloc[-1] / x.mean()) if len(x) > 0 else 1
        )
        
        df['regime_high_volatility'] = (atr_percentile > 1.2).astype(int)
        return df
    
    @staticmethod
    def add_volume_regime(df: pd.DataFrame, period: int = 20) -> pd.DataFrame:
        """Detect high vs low volume regime."""
        if 'volume_ratio' not in df.columns:
            df = TechnicalIndicators.add_volume_indicators(df, period)
        
        df['regime_high_volume'] = (df['volume_ratio'] > 1.5).astype(int)
        return df

