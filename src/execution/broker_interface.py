"""
Broker Interface - Abstract interface and implementations for different brokers.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional
from datetime import datetime

from ..utils import logger, config
from .order_manager import Order, OrderStatus, OrderSide, OrderType


class BrokerInterface(ABC):
    """Abstract base class for broker implementations."""
    
    @abstractmethod
    def connect(self) -> bool:
        """Connect to broker API."""
        pass
    
    @abstractmethod
    def submit_order(self, order: Order) -> bool:
        """Submit an order to the broker."""
        pass
    
    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        """Cancel an order."""
        pass
    
    @abstractmethod
    def get_account_info(self) -> Dict:
        """Get account information."""
        pass
    
    @abstractmethod
    def get_positions(self) -> Dict:
        """Get current positions."""
        pass
    
    @abstractmethod
    def is_connected(self) -> bool:
        """Check if connected to broker."""
        pass


class PaperBroker(BrokerInterface):
    """Paper trading broker (simulated trading)."""
    
    def __init__(self, initial_capital: float = None):
        """
        Initialize paper broker.
        
        Args:
            initial_capital: Starting capital
        """
        self.initial_capital = initial_capital or config.capital
        self.cash = self.initial_capital
        self.positions = {}
        self.orders = {}
        self.connected = True
        
        logger.info(f"PaperBroker initialized with ${self.cash:,.2f}")
    
    def connect(self) -> bool:
        """Connect (always succeeds for paper trading)."""
        self.connected = True
        logger.info("PaperBroker connected")
        return True
    
    def submit_order(self, order: Order) -> bool:
        """
        Simulate order submission.
        
        In paper trading, we immediately fill market orders at current price.
        """
        try:
            # Store order
            self.orders[order.order_id] = order
            
            # For paper trading, immediately "fill" market orders
            if order.order_type == OrderType.MARKET:
                # Simulate fill (would need current market price)
                order.status = OrderStatus.FILLED
                order.filled_quantity = order.quantity
                # Note: filled_price would be set by the execution engine
                # based on current market price
                order.submitted_at = datetime.now()
                order.filled_at = datetime.now()
            else:
                order.status = OrderStatus.SUBMITTED
                order.submitted_at = datetime.now()
            
            logger.info(f"Paper order submitted: {order}")
            return True
            
        except Exception as e:
            logger.error(f"Error submitting paper order: {e}")
            order.status = OrderStatus.REJECTED
            return False
    
    def cancel_order(self, order_id: str) -> bool:
        """Cancel an order."""
        if order_id in self.orders:
            self.orders[order_id].status = OrderStatus.CANCELLED
            logger.info(f"Paper order cancelled: {order_id}")
            return True
        return False
    
    def get_account_info(self) -> Dict:
        """Get paper account information."""
        total_value = self.cash
        for symbol, pos in self.positions.items():
            total_value += pos['quantity'] * pos['avg_price']
        
        return {
            'cash': self.cash,
            'portfolio_value': total_value,
            'buying_power': self.cash,
            'equity': total_value
        }
    
    def get_positions(self) -> Dict:
        """Get paper positions."""
        return self.positions.copy()
    
    def is_connected(self) -> bool:
        """Check connection status."""
        return self.connected
    
    def update_position(self, symbol: str, quantity: int, price: float):
        """Update position (called after order fill)."""
        if symbol not in self.positions:
            self.positions[symbol] = {
                'symbol': symbol,
                'quantity': 0,
                'avg_price': 0
            }
        
        pos = self.positions[symbol]
        old_qty = pos['quantity']
        new_qty = old_qty + quantity
        
        if new_qty == 0:
            # Position closed
            del self.positions[symbol]
        else:
            # Update average price
            if (old_qty > 0 and quantity > 0) or (old_qty < 0 and quantity < 0):
                # Adding to position
                pos['avg_price'] = (old_qty * pos['avg_price'] + quantity * price) / new_qty
            else:
                # Reversing position
                pos['avg_price'] = price
            
            pos['quantity'] = new_qty
        
        # Update cash
        self.cash -= quantity * price


class AlpacaBroker(BrokerInterface):
    """Alpaca broker integration."""
    
    def __init__(self):
        """Initialize Alpaca broker."""
        try:
            # The alpaca-py package is optional at import time; silence type checkers.
            from alpaca.trading.client import TradingClient  # type: ignore[import]
            from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest  # type: ignore[import]
            from alpaca.trading.enums import OrderSide as AlpacaOrderSide, TimeInForce  # type: ignore[import]
            
            api_keys = config.api_keys
            
            if not api_keys['alpaca_key'] or not api_keys['alpaca_secret']:
                raise ValueError("Alpaca API keys not configured")
            
            self.client = TradingClient(
                api_keys['alpaca_key'],
                api_keys['alpaca_secret'],
                paper=True  # Use paper trading by default
            )
            
            self.MarketOrderRequest = MarketOrderRequest
            self.LimitOrderRequest = LimitOrderRequest
            self.AlpacaOrderSide = AlpacaOrderSide
            self.TimeInForce = TimeInForce
            
            self.connected = False
            logger.info("AlpacaBroker initialized")
            
        except ImportError:
            logger.error("alpaca-py not installed")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Alpaca broker: {e}")
            raise
    
    def connect(self) -> bool:
        """Connect to Alpaca API."""
        try:
            # Test connection by getting account
            account = self.client.get_account()
            self.connected = True
            logger.info(f"Connected to Alpaca. Account status: {account.status}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Alpaca: {e}")
            self.connected = False
            return False
    
    def submit_order(self, order: Order) -> bool:
        """Submit order to Alpaca."""
        try:
            # Convert to Alpaca order request
            side = self.AlpacaOrderSide.BUY if order.side == OrderSide.BUY else self.AlpacaOrderSide.SELL
            
            if order.order_type == OrderType.MARKET:
                request = self.MarketOrderRequest(
                    symbol=order.symbol,
                    qty=order.quantity,
                    side=side,
                    time_in_force=self.TimeInForce.DAY
                )
            elif order.order_type == OrderType.LIMIT:
                request = self.LimitOrderRequest(
                    symbol=order.symbol,
                    qty=order.quantity,
                    side=side,
                    time_in_force=self.TimeInForce.DAY,
                    limit_price=order.limit_price
                )
            else:
                logger.error(f"Unsupported order type: {order.order_type}")
                return False
            
            # Submit to Alpaca
            alpaca_order = self.client.submit_order(request)
            
            # Update our order with Alpaca's order ID
            order.broker_order_id = alpaca_order.id
            order.status = OrderStatus.SUBMITTED
            
            logger.info(f"Order submitted to Alpaca: {order}")
            return True
            
        except Exception as e:
            logger.error(f"Error submitting order to Alpaca: {e}")
            order.status = OrderStatus.REJECTED
            return False
    
    def cancel_order(self, order_id: str) -> bool:
        """Cancel order on Alpaca."""
        try:
            self.client.cancel_order_by_id(order_id)
            logger.info(f"Order cancelled on Alpaca: {order_id}")
            return True
        except Exception as e:
            logger.error(f"Error cancelling Alpaca order: {e}")
            return False
    
    def get_account_info(self) -> Dict:
        """Get Alpaca account info."""
        try:
            account = self.client.get_account()
            return {
                'cash': float(account.cash),
                'portfolio_value': float(account.portfolio_value),
                'buying_power': float(account.buying_power),
                'equity': float(account.equity)
            }
        except Exception as e:
            logger.error(f"Error getting Alpaca account info: {e}")
            return {}
    
    def get_positions(self) -> Dict:
        """Get Alpaca positions."""
        try:
            positions = self.client.get_all_positions()
            return {
                pos.symbol: {
                    'symbol': pos.symbol,
                    'quantity': int(pos.qty),
                    'avg_price': float(pos.avg_entry_price),
                    'current_price': float(pos.current_price),
                    'unrealized_pnl': float(pos.unrealized_pl)
                }
                for pos in positions
            }
        except Exception as e:
            logger.error(f"Error getting Alpaca positions: {e}")
            return {}
    
    def is_connected(self) -> bool:
        """Check if connected."""
        return self.connected


class ExecutionEngine:
    """Manages order execution through broker interface."""
    
    def __init__(self, broker: BrokerInterface):
        """
        Initialize execution engine.
        
        Args:
            broker: Broker interface implementation
        """
        self.broker = broker
        self.spread_threshold = config.get('execution.spread_threshold', 0.02)
        self.slippage_model = config.get('execution.slippage_model', 'conservative')
        
        logger.info("ExecutionEngine initialized")
    
    def execute_order(self, order: Order, current_price: float) -> bool:
        """
        Execute an order through the broker.
        
        Args:
            order: Order to execute
            current_price: Current market price
            
        Returns:
            True if order submitted successfully
        """
        # Apply slippage model for paper trading
        if isinstance(self.broker, PaperBroker):
            slippage = self._calculate_slippage(current_price)
            
            if order.side == OrderSide.BUY:
                execution_price = current_price * (1 + slippage)
            else:
                execution_price = current_price * (1 - slippage)
            
            order.filled_price = execution_price
        
        # Submit order
        success = self.broker.submit_order(order)
        
        if success and isinstance(self.broker, PaperBroker):
            # For paper trading, update position immediately
            qty = order.quantity if order.side == OrderSide.BUY else -order.quantity
            self.broker.update_position(order.symbol, qty, order.filled_price)
        
        return success
    
    def _calculate_slippage(self, price: float) -> float:
        """Calculate slippage percentage based on model."""
        if self.slippage_model == 'conservative':
            return 0.001  # 0.1%
        elif self.slippage_model == 'moderate':
            return 0.0005  # 0.05%
        else:  # aggressive
            return 0.0002  # 0.02%

