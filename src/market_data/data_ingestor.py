"""
Market Data Ingestor - Responsible for fetching market data from various sources.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Optional, Dict
import yfinance as yf
from abc import ABC, abstractmethod

from ..utils import logger, config


class DataSource(ABC):
    """Abstract base class for data sources."""
    
    @abstractmethod
    def fetch_historical(self, symbol: str, start_date: datetime, end_date: datetime, 
                        timeframe: str) -> pd.DataFrame:
        """Fetch historical OHLCV data."""
        pass
    
    @abstractmethod
    def fetch_latest(self, symbol: str, timeframe: str) -> pd.DataFrame:
        """Fetch latest bar data."""
        pass
    
    @abstractmethod
    def is_connected(self) -> bool:
        """Check if connection is active."""
        pass


class YFinanceSource(DataSource):
    """Yahoo Finance data source."""
    
    def __init__(self):
        self.name = "YFinance"
        logger.info(f"Initialized {self.name} data source")
    
    def _convert_timeframe(self, timeframe: str) -> str:
        """Convert internal timeframe to yfinance format."""
        mapping = {
            '1min': '1m',
            '5min': '5m',
            '15min': '15m',
            '30min': '30m',
            '1h': '1h',
            '1d': '1d'
        }
        return mapping.get(timeframe, '5m')
    
    def fetch_historical(self, symbol: str, start_date: datetime, end_date: datetime,
                        timeframe: str) -> pd.DataFrame:
        """Fetch historical data from Yahoo Finance."""
        try:
            interval = self._convert_timeframe(timeframe)
            ticker = yf.Ticker(symbol)
            
            # Determine period based on interval (yfinance has limitations)
            if interval in ['1m', '5m']:
                # For intraday data, we can only get last 7 days
                actual_start = max(start_date, datetime.now() - timedelta(days=7))
            else:
                actual_start = start_date
            
            df = ticker.history(
                start=actual_start,
                end=end_date,
                interval=interval
            )
            
            if df.empty:
                logger.warning(f"No data retrieved for {symbol}")
                return pd.DataFrame()
            
            # Standardize column names
            df = df.rename(columns={
                'Open': 'open',
                'High': 'high',
                'Low': 'low',
                'Close': 'close',
                'Volume': 'volume'
            })
            
            # Ensure we have the required columns
            required_cols = ['open', 'high', 'low', 'close', 'volume']
            df = df[required_cols]
            
            # Add symbol column
            df['symbol'] = symbol
            
            logger.info(f"Fetched {len(df)} bars for {symbol} from {actual_start} to {end_date}")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {e}")
            return pd.DataFrame()
    
    def fetch_latest(self, symbol: str, timeframe: str) -> pd.DataFrame:
        """Fetch latest bar."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=1)
        df = self.fetch_historical(symbol, start_date, end_date, timeframe)
        return df.tail(1) if not df.empty else df
    
    def is_connected(self) -> bool:
        """Check connection by fetching a test symbol."""
        try:
            test_ticker = yf.Ticker("SPY")
            data = test_ticker.history(period="1d")
            return not data.empty
        except:
            return False


class AlpacaSource(DataSource):
    """Alpaca data source (requires alpaca-py)."""
    
    def __init__(self):
        self.name = "Alpaca"
        try:
            from alpaca.data.historical import StockHistoricalDataClient
            from alpaca.data.requests import StockBarsRequest
            from alpaca.data.timeframe import TimeFrame
            
            api_keys = config.api_keys
            if not api_keys['alpaca_key'] or not api_keys['alpaca_secret']:
                raise ValueError("Alpaca API keys not configured")
            
            self.client = StockHistoricalDataClient(
                api_keys['alpaca_key'],
                api_keys['alpaca_secret']
            )
            self.StockBarsRequest = StockBarsRequest
            self.TimeFrame = TimeFrame
            
            logger.info(f"Initialized {self.name} data source")
            
        except ImportError:
            logger.error("alpaca-py not installed. Install with: pip install alpaca-py")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Alpaca source: {e}")
            raise
    
    def _convert_timeframe(self, timeframe: str):
        """Convert internal timeframe to Alpaca TimeFrame."""
        mapping = {
            '1min': self.TimeFrame.Minute,
            '5min': self.TimeFrame(5, self.TimeFrame.Unit.Minute),
            '15min': self.TimeFrame(15, self.TimeFrame.Unit.Minute),
            '30min': self.TimeFrame(30, self.TimeFrame.Unit.Minute),
            '1h': self.TimeFrame.Hour,
            '1d': self.TimeFrame.Day
        }
        return mapping.get(timeframe, self.TimeFrame(5, self.TimeFrame.Unit.Minute))
    
    def fetch_historical(self, symbol: str, start_date: datetime, end_date: datetime,
                        timeframe: str) -> pd.DataFrame:
        """Fetch historical data from Alpaca."""
        try:
            request_params = self.StockBarsRequest(
                symbol_or_symbols=symbol,
                timeframe=self._convert_timeframe(timeframe),
                start=start_date,
                end=end_date
            )
            
            bars = self.client.get_stock_bars(request_params)
            df = bars.df
            
            if df.empty:
                logger.warning(f"No data retrieved for {symbol}")
                return pd.DataFrame()
            
            # Reset index to get timestamp as column
            df = df.reset_index()
            
            # Standardize column names
            df = df.rename(columns={
                'timestamp': 'timestamp',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume',
                'symbol': 'symbol'
            })
            
            # Set timestamp as index
            df.set_index('timestamp', inplace=True)
            
            logger.info(f"Fetched {len(df)} bars for {symbol} from Alpaca")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching Alpaca data for {symbol}: {e}")
            return pd.DataFrame()
    
    def fetch_latest(self, symbol: str, timeframe: str) -> pd.DataFrame:
        """Fetch latest bar."""
        end_date = datetime.now()
        start_date = end_date - timedelta(hours=1)
        df = self.fetch_historical(symbol, start_date, end_date, timeframe)
        return df.tail(1) if not df.empty else df
    
    def is_connected(self) -> bool:
        """Check connection."""
        try:
            # Try to fetch a small amount of data
            end_date = datetime.now()
            start_date = end_date - timedelta(days=1)
            df = self.fetch_historical("SPY", start_date, end_date, "1d")
            return not df.empty
        except:
            return False


class DataIngestor:
    """Main data ingestor that manages multiple data sources."""
    
    def __init__(self):
        self.sources: Dict[str, DataSource] = {}
        self.primary_source = None
        self.backup_source = None
        
        self._initialize_sources()
    
    def _initialize_sources(self):
        """Initialize configured data sources."""
        primary = config.get('data.sources.primary', 'yfinance')
        backup = config.get('data.sources.backup', 'yfinance')
        
        # Initialize YFinance (always available)
        try:
            self.sources['yfinance'] = YFinanceSource()
        except Exception as e:
            logger.error(f"Failed to initialize YFinance: {e}")
        
        # Initialize Alpaca if configured
        try:
            api_keys = config.api_keys
            if api_keys['alpaca_key'] and api_keys['alpaca_secret']:
                self.sources['alpaca'] = AlpacaSource()
        except Exception as e:
            logger.warning(f"Alpaca source not available: {e}")
        
        # Set primary and backup
        self.primary_source = self.sources.get(primary)
        self.backup_source = self.sources.get(backup)
        
        if not self.primary_source:
            logger.warning(f"Primary source '{primary}' not available, using YFinance")
            self.primary_source = self.sources.get('yfinance')
        
        logger.info(f"Data ingestor initialized with primary: {primary}, backup: {backup}")
    
    def fetch_historical(self, symbol: str, start_date: datetime, end_date: datetime,
                        timeframe: str = None) -> pd.DataFrame:
        """
        Fetch historical data with automatic fallback to backup source.
        
        Args:
            symbol: Trading symbol
            start_date: Start date
            end_date: End date
            timeframe: Timeframe (1min, 5min, 15min, 1h, 1d)
            
        Returns:
            DataFrame with OHLCV data
        """
        if timeframe is None:
            timeframe = config.get('data.timeframe', '5min')
        
        # Try primary source
        if self.primary_source:
            df = self.primary_source.fetch_historical(symbol, start_date, end_date, timeframe)
            if not df.empty:
                return df
            
            logger.warning(f"Primary source failed for {symbol}, trying backup...")
        
        # Fallback to backup source
        if self.backup_source:
            df = self.backup_source.fetch_historical(symbol, start_date, end_date, timeframe)
            if not df.empty:
                return df
        
        logger.error(f"All sources failed for {symbol}")
        return pd.DataFrame()
    
    def fetch_latest(self, symbol: str, timeframe: str = None) -> pd.DataFrame:
        """Fetch latest bar data."""
        if timeframe is None:
            timeframe = config.get('data.timeframe', '5min')
        
        if self.primary_source:
            df = self.primary_source.fetch_latest(symbol, timeframe)
            if not df.empty:
                return df
        
        if self.backup_source:
            df = self.backup_source.fetch_latest(symbol, timeframe)
            if not df.empty:
                return df
        
        logger.error(f"Failed to fetch latest data for {symbol}")
        return pd.DataFrame()
    
    def fetch_multiple(self, symbols: List[str], start_date: datetime, 
                      end_date: datetime, timeframe: str = None) -> Dict[str, pd.DataFrame]:
        """Fetch data for multiple symbols."""
        data = {}
        for symbol in symbols:
            df = self.fetch_historical(symbol, start_date, end_date, timeframe)
            if not df.empty:
                data[symbol] = df
        return data
    
    def is_healthy(self) -> bool:
        """Check if at least one data source is connected."""
        return any(source.is_connected() for source in self.sources.values())

