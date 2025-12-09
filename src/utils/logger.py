"""
Logging utilities for the AI Trading Agent.
Uses loguru for enhanced logging capabilities.
"""

import sys
from pathlib import Path
from loguru import logger
from .config_loader import config


def setup_logger():
    """Setup logger with file and console handlers."""
    
    # Remove default handler
    logger.remove()
    
    # Get log configuration
    log_level = config.get('logging.level', 'INFO')
    log_file = config.get('logging.file', 'logs/trading_agent.log')
    max_size = config.get('logging.max_file_size_mb', 100)
    backup_count = config.get('logging.backup_count', 10)
    
    # Create logs directory
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Console handler with color
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> | <level>{message}</level>",
        level=log_level,
        colorize=True
    )
    
    # File handler with rotation
    logger.add(
        log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
        level=log_level,
        rotation=f"{max_size} MB",
        retention=backup_count,
        compression="zip"
    )
    
    logger.info("Logger initialized")
    logger.info(f"Trading mode: {config.trading_mode}")
    logger.info(f"Capital: ${config.capital:,.2f}")
    
    return logger


# Initialize logger
setup_logger()

