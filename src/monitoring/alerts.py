"""
Alert System - Sends notifications via various channels.
"""

import os
from typing import List, Dict
from abc import ABC, abstractmethod

from ..utils import logger, config


class AlertChannel(ABC):
    """Abstract base class for alert channels."""
    
    @abstractmethod
    def send(self, message: str, level: str = 'INFO'):
        """Send alert message."""
        pass


class ConsoleAlert(AlertChannel):
    """Console alert channel."""
    
    def send(self, message: str, level: str = 'INFO'):
        """Print alert to console."""
        if level == 'ERROR':
            logger.error(f"ALERT: {message}")
        elif level == 'WARNING':
            logger.warning(f"ALERT: {message}")
        else:
            logger.info(f"ALERT: {message}")


class TelegramAlert(AlertChannel):
    """Telegram alert channel."""
    
    def __init__(self):
        self.bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.enabled = bool(self.bot_token and self.chat_id)
        
        if self.enabled:
            logger.info("TelegramAlert initialized")
        else:
            logger.warning("TelegramAlert not configured (missing token or chat_id)")
    
    def send(self, message: str, level: str = 'INFO'):
        """Send alert via Telegram."""
        if not self.enabled:
            return
        
        try:
            import requests
            
            # Add emoji based on level
            emoji = {
                'INFO': 'ℹ️',
                'WARNING': '⚠️',
                'ERROR': '🚨'
            }.get(level, 'ℹ️')
            
            formatted_message = f"{emoji} {level}: {message}"
            
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            data = {
                'chat_id': self.chat_id,
                'text': formatted_message,
                'parse_mode': 'HTML'
            }
            
            response = requests.post(url, data=data, timeout=5)
            
            if response.status_code == 200:
                logger.debug("Telegram alert sent successfully")
            else:
                logger.error(f"Failed to send Telegram alert: {response.text}")
                
        except Exception as e:
            logger.error(f"Error sending Telegram alert: {e}")


class DiscordAlert(AlertChannel):
    """Discord webhook alert channel."""
    
    def __init__(self):
        self.webhook_url = os.getenv('DISCORD_WEBHOOK_URL')
        self.enabled = bool(self.webhook_url)
        
        if self.enabled:
            logger.info("DiscordAlert initialized")
        else:
            logger.warning("DiscordAlert not configured (missing webhook URL)")
    
    def send(self, message: str, level: str = 'INFO'):
        """Send alert via Discord webhook."""
        if not self.enabled:
            return
        
        try:
            import requests
            
            # Color based on level
            color = {
                'INFO': 3447003,     # Blue
                'WARNING': 16776960,  # Yellow
                'ERROR': 15158332    # Red
            }.get(level, 3447003)
            
            data = {
                'embeds': [{
                    'title': f'{level} Alert',
                    'description': message,
                    'color': color
                }]
            }
            
            response = requests.post(self.webhook_url, json=data, timeout=5)
            
            if response.status_code == 204:
                logger.debug("Discord alert sent successfully")
            else:
                logger.error(f"Failed to send Discord alert: {response.text}")
                
        except Exception as e:
            logger.error(f"Error sending Discord alert: {e}")


class AlertManager:
    """Manages alerts across multiple channels."""
    
    def __init__(self):
        """Initialize alert manager with configured channels."""
        self.channels: List[AlertChannel] = []
        
        # Initialize channels based on config
        enabled_channels = config.get('monitoring.alert_channels', ['console'])
        
        if 'console' in enabled_channels:
            self.channels.append(ConsoleAlert())
        
        if 'telegram' in enabled_channels:
            self.channels.append(TelegramAlert())
        
        if 'discord' in enabled_channels:
            self.channels.append(DiscordAlert())
        
        logger.info(f"AlertManager initialized with {len(self.channels)} channels")
    
    def send_alert(self, message: str, level: str = 'INFO'):
        """
        Send alert through all configured channels.
        
        Args:
            message: Alert message
            level: Alert level ('INFO', 'WARNING', 'ERROR')
        """
        for channel in self.channels:
            try:
                channel.send(message, level)
            except Exception as e:
                logger.error(f"Error sending alert through {channel.__class__.__name__}: {e}")
    
    def daily_loss_limit_alert(self, loss_pct: float):
        """Alert for daily loss limit."""
        self.send_alert(
            f"🛑 Daily loss limit hit: {loss_pct:.2f}%. Trading halted.",
            level='ERROR'
        )
    
    def position_size_breach_alert(self, symbol: str, size_pct: float):
        """Alert for position size breach."""
        self.send_alert(
            f"⚠️ Position size breach for {symbol}: {size_pct:.2f}%",
            level='WARNING'
        )
    
    def data_feed_down_alert(self):
        """Alert for data feed issues."""
        self.send_alert(
            "⚠️ Data feed connection lost. Unable to fetch market data.",
            level='ERROR'
        )
    
    def strategy_stopped_alert(self, reason: str):
        """Alert for strategy stop."""
        self.send_alert(
            f"🛑 Strategy stopped: {reason}",
            level='ERROR'
        )
    
    def high_pnl_alert(self, pnl: float, pnl_pct: float):
        """Alert for significant PnL moves."""
        emoji = "🎉" if pnl > 0 else "📉"
        self.send_alert(
            f"{emoji} Significant PnL move: ${pnl:,.2f} ({pnl_pct:+.2f}%)",
            level='INFO'
        )
    
    def trade_executed_alert(self, symbol: str, side: str, quantity: int, price: float):
        """Alert for trade execution."""
        self.send_alert(
            f"✅ Trade executed: {side.upper()} {quantity} {symbol} @ ${price:.2f}",
            level='INFO'
        )
    
    def daily_summary_alert(self, summary: Dict):
        """Send daily summary."""
        message = f"""
📊 Daily Trading Summary
━━━━━━━━━━━━━━━━━━━━
Capital: ${summary.get('capital', 0):,.2f}
Daily PnL: ${summary.get('daily_pnl', 0):,.2f} ({summary.get('daily_pnl_pct', 0):+.2f}%)
Trades: {summary.get('num_trades', 0)}
Win Rate: {summary.get('win_rate', 0):.1f}%
Open Positions: {summary.get('open_positions', 0)}
        """.strip()
        
        self.send_alert(message, level='INFO')

