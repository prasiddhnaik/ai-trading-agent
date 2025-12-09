"""
Data Store - Manages persistent storage of market data.
Supports both file-based (Parquet) and database storage.
"""

import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Optional, List
import pickle

from ..utils import logger, config


class DataStore:
    """Manages storage and retrieval of market data."""
    
    def __init__(self, storage_type: str = 'parquet'):
        """
        Initialize data store.
        
        Args:
            storage_type: 'parquet' or 'database'
        """
        self.storage_type = storage_type
        self.base_path = Path(__file__).parent.parent.parent / 'data'
        self.raw_path = self.base_path / 'raw'
        self.processed_path = self.base_path / 'processed'
        self.models_path = self.base_path / 'models'
        
        # Create directories
        self.raw_path.mkdir(parents=True, exist_ok=True)
        self.processed_path.mkdir(parents=True, exist_ok=True)
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"DataStore initialized with {storage_type} backend")
    
    def save_raw_data(self, symbol: str, data: pd.DataFrame, timeframe: str):
        """
        Save raw market data.
        
        Args:
            symbol: Trading symbol
            data: DataFrame with OHLCV data
            timeframe: Timeframe (e.g., '5min')
        """
        if data.empty:
            logger.warning(f"Empty DataFrame for {symbol}, skipping save")
            return
        
        filename = f"{symbol}_{timeframe}.parquet"
        filepath = self.raw_path / filename
        
        try:
            # If file exists, append new data
            if filepath.exists():
                existing_df = pd.read_parquet(filepath)
                
                # Combine and remove duplicates
                combined = pd.concat([existing_df, data])
                combined = combined[~combined.index.duplicated(keep='last')]
                combined = combined.sort_index()
                
                data = combined
            
            data.to_parquet(filepath, compression='snappy')
            logger.info(f"Saved {len(data)} rows for {symbol} to {filepath}")
            
        except Exception as e:
            logger.error(f"Error saving data for {symbol}: {e}")
    
    def load_raw_data(self, symbol: str, timeframe: str, 
                     start_date: Optional[datetime] = None,
                     end_date: Optional[datetime] = None) -> pd.DataFrame:
        """
        Load raw market data.
        
        Args:
            symbol: Trading symbol
            timeframe: Timeframe
            start_date: Optional start date filter
            end_date: Optional end date filter
            
        Returns:
            DataFrame with OHLCV data
        """
        filename = f"{symbol}_{timeframe}.parquet"
        filepath = self.raw_path / filename
        
        if not filepath.exists():
            logger.warning(f"No data file found for {symbol} at {filepath}")
            return pd.DataFrame()
        
        try:
            df = pd.read_parquet(filepath)
            
            # Apply date filters
            if start_date:
                df = df[df.index >= start_date]
            if end_date:
                df = df[df.index <= end_date]
            
            logger.info(f"Loaded {len(df)} rows for {symbol} from {filepath}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading data for {symbol}: {e}")
            return pd.DataFrame()
    
    def save_processed_data(self, symbol: str, data: pd.DataFrame, suffix: str = 'features'):
        """
        Save processed data (e.g., with features).
        
        Args:
            symbol: Trading symbol
            data: Processed DataFrame
            suffix: File suffix (e.g., 'features', 'labels')
        """
        if data.empty:
            return
        
        filename = f"{symbol}_{suffix}.parquet"
        filepath = self.processed_path / filename
        
        try:
            data.to_parquet(filepath, compression='snappy')
            logger.info(f"Saved processed data for {symbol} to {filepath}")
        except Exception as e:
            logger.error(f"Error saving processed data for {symbol}: {e}")
    
    def load_processed_data(self, symbol: str, suffix: str = 'features') -> pd.DataFrame:
        """Load processed data."""
        filename = f"{symbol}_{suffix}.parquet"
        filepath = self.processed_path / filename
        
        if not filepath.exists():
            logger.warning(f"No processed data found: {filepath}")
            return pd.DataFrame()
        
        try:
            df = pd.read_parquet(filepath)
            logger.info(f"Loaded processed data for {symbol} from {filepath}")
            return df
        except Exception as e:
            logger.error(f"Error loading processed data: {e}")
            return pd.DataFrame()
    
    def save_model(self, model, model_name: str):
        """
        Save a trained model.
        
        Args:
            model: Trained model object
            model_name: Name for the model file
        """
        filepath = self.models_path / f"{model_name}.pkl"
        
        try:
            with open(filepath, 'wb') as f:
                pickle.dump(model, f)
            logger.info(f"Saved model to {filepath}")
        except Exception as e:
            logger.error(f"Error saving model: {e}")
    
    def load_model(self, model_name: str):
        """Load a trained model."""
        filepath = self.models_path / f"{model_name}.pkl"
        
        if not filepath.exists():
            logger.warning(f"Model not found: {filepath}")
            return None
        
        try:
            with open(filepath, 'rb') as f:
                model = pickle.load(f)
            logger.info(f"Loaded model from {filepath}")
            return model
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            return None
    
    def list_symbols(self, timeframe: str) -> List[str]:
        """List all symbols with stored data."""
        symbols = []
        for file in self.raw_path.glob(f"*_{timeframe}.parquet"):
            symbol = file.stem.replace(f"_{timeframe}", "")
            symbols.append(symbol)
        return symbols
    
    def get_data_info(self, symbol: str, timeframe: str) -> dict:
        """Get information about stored data."""
        df = self.load_raw_data(symbol, timeframe)
        
        if df.empty:
            return {
                'symbol': symbol,
                'timeframe': timeframe,
                'exists': False
            }
        
        return {
            'symbol': symbol,
            'timeframe': timeframe,
            'exists': True,
            'rows': len(df),
            'start_date': df.index.min(),
            'end_date': df.index.max(),
            'columns': list(df.columns)
        }

