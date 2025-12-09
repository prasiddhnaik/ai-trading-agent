"""
Data Validator - Ensures data quality and handles missing/anomalous data.
"""

import pandas as pd
import numpy as np
from typing import Tuple

from ..utils import logger


class DataValidator:
    """Validates and cleans market data."""
    
    @staticmethod
    def validate_ohlcv(df: pd.DataFrame) -> Tuple[pd.DataFrame, dict]:
        """
        Validate OHLCV data and return cleaned DataFrame with report.
        
        Args:
            df: DataFrame with OHLCV columns
            
        Returns:
            Tuple of (cleaned DataFrame, validation report dict)
        """
        if df.empty:
            return df, {'valid': True, 'issues': []}
        
        issues = []
        original_len = len(df)
        
        # Check for required columns
        required_cols = ['open', 'high', 'low', 'close', 'volume']
        missing_cols = [col for col in required_cols if col not in df.columns]
        
        if missing_cols:
            issues.append(f"Missing columns: {missing_cols}")
            return df, {'valid': False, 'issues': issues}
        
        # Remove rows with NaN values
        df_clean = df.dropna(subset=required_cols)
        nan_count = original_len - len(df_clean)
        if nan_count > 0:
            issues.append(f"Removed {nan_count} rows with NaN values")
        
        # Check OHLC relationships
        invalid_ohlc = (
            (df_clean['high'] < df_clean['low']) |
            (df_clean['high'] < df_clean['open']) |
            (df_clean['high'] < df_clean['close']) |
            (df_clean['low'] > df_clean['open']) |
            (df_clean['low'] > df_clean['close'])
        )
        
        invalid_count = invalid_ohlc.sum()
        if invalid_count > 0:
            issues.append(f"Found {invalid_count} rows with invalid OHLC relationships")
            df_clean = df_clean[~invalid_ohlc]
        
        # Check for negative values
        negative_prices = (df_clean[['open', 'high', 'low', 'close']] <= 0).any(axis=1)
        negative_count = negative_prices.sum()
        if negative_count > 0:
            issues.append(f"Removed {negative_count} rows with negative/zero prices")
            df_clean = df_clean[~negative_prices]
        
        # Check for negative volume
        negative_volume = df_clean['volume'] < 0
        neg_vol_count = negative_volume.sum()
        if neg_vol_count > 0:
            issues.append(f"Found {neg_vol_count} rows with negative volume")
            df_clean = df_clean[~negative_volume]
        
        # Detect price spikes (potential errors)
        df_clean = DataValidator._handle_price_spikes(df_clean, issues)
        
        # Log validation results
        if issues:
            logger.warning(f"Data validation issues: {'; '.join(issues)}")
        else:
            logger.info("Data validation passed")
        
        report = {
            'valid': len(df_clean) > 0,
            'original_rows': original_len,
            'cleaned_rows': len(df_clean),
            'removed_rows': original_len - len(df_clean),
            'issues': issues
        }
        
        return df_clean, report
    
    @staticmethod
    def _handle_price_spikes(df: pd.DataFrame, issues: list, 
                            threshold: float = 0.5) -> pd.DataFrame:
        """
        Detect and handle extreme price spikes that are likely errors.
        
        Args:
            df: DataFrame with price data
            issues: List to append issues to
            threshold: Price change threshold (e.g., 0.5 = 50% change)
            
        Returns:
            Cleaned DataFrame
        """
        if len(df) < 2:
            return df
        
        # Calculate returns
        returns = df['close'].pct_change()
        
        # Find extreme spikes
        spikes = abs(returns) > threshold
        spike_count = spikes.sum()
        
        if spike_count > 0:
            issues.append(f"Detected {spike_count} potential price spikes (>{threshold*100}%)")
            
            # For suspected spikes, use interpolation
            for col in ['open', 'high', 'low', 'close']:
                df.loc[spikes, col] = np.nan
                df[col] = df[col].interpolate(method='linear')
        
        return df
    
    @staticmethod
    def fill_missing_bars(df: pd.DataFrame, freq: str = '5min') -> pd.DataFrame:
        """
        Fill missing time bars with forward-filled values.
        
        Args:
            df: DataFrame with datetime index
            freq: Expected frequency (e.g., '5min', '1h')
            
        Returns:
            DataFrame with filled gaps
        """
        if df.empty or not isinstance(df.index, pd.DatetimeIndex):
            return df
        
        # Create complete date range
        full_range = pd.date_range(
            start=df.index.min(),
            end=df.index.max(),
            freq=freq
        )
        
        # Reindex and forward fill
        df_filled = df.reindex(full_range)
        
        # Forward fill prices (assume no trading = same price)
        price_cols = ['open', 'high', 'low', 'close']
        df_filled[price_cols] = df_filled[price_cols].fillna(method='ffill')
        
        # Fill volume with 0 (no trading = no volume)
        df_filled['volume'] = df_filled['volume'].fillna(0)
        
        # Forward fill symbol if present
        if 'symbol' in df_filled.columns:
            df_filled['symbol'] = df_filled['symbol'].fillna(method='ffill')
        
        gaps_filled = len(df_filled) - len(df)
        if gaps_filled > 0:
            logger.info(f"Filled {gaps_filled} missing bars")
        
        return df_filled
    
    @staticmethod
    def check_data_quality(df: pd.DataFrame) -> dict:
        """
        Comprehensive data quality check.
        
        Returns:
            Dictionary with quality metrics
        """
        if df.empty:
            return {'quality_score': 0, 'issues': ['Empty DataFrame']}
        
        issues = []
        
        # Check completeness
        missing_pct = df.isnull().sum().sum() / (len(df) * len(df.columns)) * 100
        if missing_pct > 0:
            issues.append(f"Missing data: {missing_pct:.2f}%")
        
        # Check volume
        zero_volume_pct = (df['volume'] == 0).sum() / len(df) * 100
        if zero_volume_pct > 10:
            issues.append(f"High zero volume: {zero_volume_pct:.2f}%")
        
        # Check for duplicates
        duplicate_pct = df.index.duplicated().sum() / len(df) * 100
        if duplicate_pct > 0:
            issues.append(f"Duplicate timestamps: {duplicate_pct:.2f}%")
        
        # Calculate quality score (0-100)
        quality_score = 100
        quality_score -= missing_pct
        quality_score -= min(zero_volume_pct, 20)  # Cap penalty at 20
        quality_score -= duplicate_pct
        quality_score = max(0, quality_score)
        
        return {
            'quality_score': quality_score,
            'total_rows': len(df),
            'missing_pct': missing_pct,
            'zero_volume_pct': zero_volume_pct,
            'duplicate_pct': duplicate_pct,
            'issues': issues if issues else ['No major issues']
        }

