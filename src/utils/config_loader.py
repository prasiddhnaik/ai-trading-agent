"""
Configuration loader for the AI Trading Agent.
Handles loading from YAML and environment variables.
"""

import os
import yaml
from pathlib import Path
from typing import Any, Dict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Singleton configuration manager."""
    
    _instance = None
    _config: Dict[str, Any] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
            cls._instance._load_config()
        return cls._instance
    
    def _load_config(self):
        """Load configuration from YAML file."""
        config_path = Path(__file__).parent.parent.parent / "config.yaml"
        
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        with open(config_path, 'r') as f:
            self._config = yaml.safe_load(f)
        
        # Override with environment variables where applicable
        self._apply_env_overrides()
    
    def _apply_env_overrides(self):
        """Apply environment variable overrides."""
        if os.getenv('TRADING_MODE'):
            self._config['trading']['mode'] = os.getenv('TRADING_MODE')
        
        if os.getenv('CAPITAL'):
            self._config['trading']['capital'] = float(os.getenv('CAPITAL'))
        
        if os.getenv('MAX_DAILY_LOSS_PCT'):
            self._config['risk']['max_daily_loss_pct'] = float(os.getenv('MAX_DAILY_LOSS_PCT'))
        
        if os.getenv('MAX_POSITION_SIZE_PCT'):
            self._config['risk']['max_position_size_pct'] = float(os.getenv('MAX_POSITION_SIZE_PCT'))
    
    def get(self, key_path: str, default=None) -> Any:
        """
        Get configuration value using dot notation.
        
        Args:
            key_path: Dot-separated path (e.g., 'risk.max_position_size_pct')
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key_path.split('.')
        value = self._config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_all(self) -> Dict[str, Any]:
        """Get all configuration."""
        return self._config.copy()
    
    @property
    def trading_mode(self) -> str:
        """Get trading mode."""
        return self.get('trading.mode', 'paper')
    
    @property
    def capital(self) -> float:
        """Get initial capital."""
        return self.get('trading.capital', 100000)
    
    @property
    def symbols(self) -> list:
        """Get list of symbols to trade."""
        return self.get('trading.symbols', [])
    
    @property
    def api_keys(self) -> Dict[str, str]:
        """Get API keys from environment."""
        return {
            'alpaca_key': os.getenv('ALPACA_API_KEY'),
            'alpaca_secret': os.getenv('ALPACA_SECRET_KEY'),
            'alpaca_base_url': os.getenv('ALPACA_BASE_URL', 'https://paper-api.alpaca.markets'),
            'binance_key': os.getenv('BINANCE_API_KEY'),
            'binance_secret': os.getenv('BINANCE_SECRET_KEY'),
        }
    
    @property
    def db_config(self) -> Dict[str, str]:
        """Get database configuration."""
        return {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': os.getenv('DB_PORT', '5432'),
            'database': os.getenv('DB_NAME', 'trading_agent'),
            'user': os.getenv('DB_USER', 'trader'),
            'password': os.getenv('DB_PASSWORD', ''),
        }


# Global config instance
config = Config()

