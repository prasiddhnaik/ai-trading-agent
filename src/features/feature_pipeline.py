"""
Feature Pipeline - Orchestrates feature engineering and label generation.
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, RobustScaler
from typing import Optional, List

from .technical_indicators import TechnicalIndicators, Returns, RegimeDetection
from ..utils import logger, config


class FeaturePipeline:
    """Main feature engineering pipeline."""
    
    def __init__(self):
        self.scaler = None
        self.feature_columns = []
        logger.info("FeaturePipeline initialized")
    
    def create_features(self, df: pd.DataFrame, fit_scaler: bool = False) -> pd.DataFrame:
        """
        Create all features from raw OHLCV data.
        
        Args:
            df: DataFrame with OHLCV data
            fit_scaler: Whether to fit the scaler (True for training, False for inference)
            
        Returns:
            DataFrame with features
        """
        if df.empty:
            return df
        
        df = df.copy()
        
        # Add technical indicators
        df = TechnicalIndicators.add_all_indicators(df)
        
        # Add returns
        df = Returns.add_returns(df, periods=[1, 5, 15, 30])
        df = Returns.add_log_returns(df, periods=[1, 5, 15])
        df = Returns.add_volatility(df, periods=[10, 20, 50])
        
        # Add regime detection
        df = RegimeDetection.add_trend_regime(df)
        df = RegimeDetection.add_volatility_regime(df)
        df = RegimeDetection.add_volume_regime(df)
        
        # Add time-based features
        df = self._add_time_features(df)
        
        # Add price action features
        df = self._add_price_action_features(df)
        
        # Drop rows with NaN (from indicators)
        original_len = len(df)
        df = df.dropna()
        dropped = original_len - len(df)
        if dropped > 0:
            logger.info(f"Dropped {dropped} rows with NaN values after feature creation")
        
        # Normalize features (optional)
        if config.get('features.normalize', False):
            df = self.normalize_features(df, fit=fit_scaler)
        
        logger.info(f"Created {len(df.columns)} total features")
        return df
    
    def _add_time_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add time-based features."""
        if not isinstance(df.index, pd.DatetimeIndex):
            return df
        
        df['hour'] = df.index.hour
        df['day_of_week'] = df.index.dayofweek
        df['month'] = df.index.month
        
        # Market session (for US markets)
        df['market_open'] = ((df.index.hour == 9) & (df.index.minute >= 30)) | (df.index.hour > 9)
        df['market_close'] = (df.index.hour == 16) | ((df.index.hour == 15) & (df.index.minute >= 30))
        df['market_midday'] = (df.index.hour >= 11) & (df.index.hour <= 14)
        
        return df
    
    def _add_price_action_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add price action based features."""
        # Candle body size
        df['body_size'] = abs(df['close'] - df['open']) / df['open']
        
        # Upper/lower shadows
        df['upper_shadow'] = (df['high'] - df[['open', 'close']].max(axis=1)) / df['open']
        df['lower_shadow'] = (df[['open', 'close']].min(axis=1) - df['low']) / df['open']
        
        # Range
        df['range'] = (df['high'] - df['low']) / df['low']
        
        # Gap (difference from previous close)
        df['gap'] = (df['open'] - df['close'].shift(1)) / df['close'].shift(1)
        
        return df
    
    def normalize_features(self, df: pd.DataFrame, fit: bool = False,
                          method: str = 'robust') -> pd.DataFrame:
        """
        Normalize features using specified method.
        
        Args:
            df: DataFrame with features
            fit: Whether to fit the scaler
            method: 'standard' or 'robust'
            
        Returns:
            DataFrame with normalized features
        """
        # Select numeric columns to normalize (exclude binary/categorical)
        exclude_cols = ['symbol', 'regime_trending', 'regime_high_volatility', 
                       'regime_high_volume', 'market_open', 'market_close', 
                       'market_midday', 'hour', 'day_of_week', 'month']
        
        cols_to_normalize = [col for col in df.columns 
                            if col not in exclude_cols and 
                            pd.api.types.is_numeric_dtype(df[col])]
        
        if not cols_to_normalize:
            return df
        
        if fit or self.scaler is None:
            if method == 'robust':
                self.scaler = RobustScaler()
            else:
                self.scaler = StandardScaler()
            
            df[cols_to_normalize] = self.scaler.fit_transform(df[cols_to_normalize])
            logger.info(f"Fitted {method} scaler on {len(cols_to_normalize)} features")
        else:
            df[cols_to_normalize] = self.scaler.transform(df[cols_to_normalize])
        
        self.feature_columns = cols_to_normalize
        return df
    
    def select_features(self, df: pd.DataFrame, 
                       feature_list: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Select specific features for modeling.
        
        Args:
            df: DataFrame with all features
            feature_list: List of feature names to select
            
        Returns:
            DataFrame with selected features
        """
        if feature_list is None:
            # Use configured feature list
            feature_list = config.get('strategy.ml.features', [])
        
        if not feature_list:
            # Return all numeric features
            return df.select_dtypes(include=[np.number])
        
        # Ensure all requested features exist
        available_features = [f for f in feature_list if f in df.columns]
        missing_features = [f for f in feature_list if f not in df.columns]
        
        if missing_features:
            logger.warning(f"Missing features: {missing_features}")
        
        return df[available_features]


class LabelGenerator:
    """Generates labels for supervised learning."""
    
    @staticmethod
    def create_classification_labels(df: pd.DataFrame, 
                                     horizon: int = 5,
                                     threshold: float = 0.01) -> pd.DataFrame:
        """
        Create classification labels (up/down/neutral).
        
        Args:
            df: DataFrame with price data
            horizon: Periods ahead to predict
            threshold: Minimum return to classify as up/down
            
        Returns:
            DataFrame with 'label' column
        """
        # Calculate forward returns
        future_returns = df['close'].pct_change(periods=horizon).shift(-horizon)
        
        # Create labels: 1 = up, 0 = neutral, -1 = down
        df['label'] = 0
        df.loc[future_returns > threshold, 'label'] = 1
        df.loc[future_returns < -threshold, 'label'] = -1
        
        # Drop rows without labels (at the end)
        df = df[df['label'] != 0]
        
        logger.info(f"Created classification labels with {horizon} period horizon")
        return df
    
    @staticmethod
    def create_regression_labels(df: pd.DataFrame, horizon: int = 5) -> pd.DataFrame:
        """
        Create regression labels (future returns).
        
        Args:
            df: DataFrame with price data
            horizon: Periods ahead to predict
            
        Returns:
            DataFrame with 'target' column
        """
        df['target'] = df['close'].pct_change(periods=horizon).shift(-horizon)
        
        # Drop rows without targets
        df = df.dropna(subset=['target'])
        
        logger.info(f"Created regression labels with {horizon} period horizon")
        return df
    
    @staticmethod
    def create_ranking_labels(df: pd.DataFrame, horizon: int = 5,
                            quantiles: int = 5) -> pd.DataFrame:
        """
        Create ranking labels (which quantile of returns).
        
        Args:
            df: DataFrame with price data
            horizon: Periods ahead to predict
            quantiles: Number of quantiles
            
        Returns:
            DataFrame with 'rank_label' column
        """
        future_returns = df['close'].pct_change(periods=horizon).shift(-horizon)
        
        # Create quantile labels
        df['rank_label'] = pd.qcut(future_returns, q=quantiles, 
                                   labels=False, duplicates='drop')
        
        df = df.dropna(subset=['rank_label'])
        
        logger.info(f"Created ranking labels with {quantiles} quantiles")
        return df

