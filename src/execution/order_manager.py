"""
Order Manager - Manages order lifecycle and tracks positions.
"""

import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional
from enum import Enum

from ..utils import logger


class OrderStatus(Enum):
    """Order status enumeration."""
    PENDING = "pending"
    SUBMITTED = "submitted"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class OrderSide(Enum):
    """Order side enumeration."""
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    """Order type enumeration."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class Order:
    """Represents a trading order."""
    
    def __init__(self, 
                 symbol: str,
                 side: OrderSide,
                 quantity: int,
                 order_type: OrderType = OrderType.MARKET,
                 limit_price: Optional[float] = None,
                 stop_price: Optional[float] = None):
        """
        Initialize order.
        
        Args:
            symbol: Trading symbol
            side: Buy or sell
            quantity: Number of shares
            order_type: Market, limit, etc.
            limit_price: Limit price (for limit orders)
            stop_price: Stop price (for stop orders)
        """
        self.order_id = self._generate_order_id()
        self.symbol = symbol
        self.side = side
        self.quantity = quantity
        self.order_type = order_type
        self.limit_price = limit_price
        self.stop_price = stop_price
        self.status = OrderStatus.PENDING
        
        self.filled_quantity = 0
        self.filled_price = None
        self.commission = 0
        
        self.created_at = datetime.now()
        self.submitted_at = None
        self.filled_at = None
        
        self.broker_order_id = None
    
    @staticmethod
    def _generate_order_id() -> str:
        """Generate unique order ID."""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def to_dict(self) -> Dict:
        """Convert order to dictionary."""
        return {
            'order_id': self.order_id,
            'broker_order_id': self.broker_order_id,
            'symbol': self.symbol,
            'side': self.side.value,
            'quantity': self.quantity,
            'filled_quantity': self.filled_quantity,
            'order_type': self.order_type.value,
            'limit_price': self.limit_price,
            'stop_price': self.stop_price,
            'filled_price': self.filled_price,
            'commission': self.commission,
            'status': self.status.value,
            'created_at': self.created_at,
            'submitted_at': self.submitted_at,
            'filled_at': self.filled_at
        }
    
    def __repr__(self):
        return f"Order({self.symbol} {self.side.value} {self.quantity}@{self.order_type.value} [{self.status.value}])"


class Position:
    """Represents a trading position."""
    
    def __init__(self, symbol: str, quantity: int = 0, avg_price: float = 0):
        """
        Initialize position.
        
        Args:
            symbol: Trading symbol
            quantity: Position size (negative for short)
            avg_price: Average entry price
        """
        self.symbol = symbol
        self.quantity = quantity
        self.avg_price = avg_price
        self.opened_at = datetime.now()
        self.last_updated = datetime.now()
        
        self.realized_pnl = 0
        self.unrealized_pnl = 0
        self.total_pnl = 0
        
    @property
    def value(self) -> float:
        """Current position value."""
        return abs(self.quantity) * self.avg_price
    
    @property
    def side(self) -> str:
        """Position side."""
        if self.quantity > 0:
            return 'long'
        elif self.quantity < 0:
            return 'short'
        else:
            return 'flat'
    
    def update_pnl(self, current_price: float):
        """Update unrealized PnL."""
        if self.quantity != 0:
            self.unrealized_pnl = (current_price - self.avg_price) * self.quantity
            self.total_pnl = self.realized_pnl + self.unrealized_pnl
        else:
            self.unrealized_pnl = 0
            self.total_pnl = self.realized_pnl
    
    def add_trade(self, quantity: int, price: float, commission: float = 0):
        """
        Add a trade to position.
        
        Args:
            quantity: Trade quantity (positive for buy, negative for sell)
            price: Trade price
            commission: Trade commission
        """
        old_quantity = self.quantity
        new_quantity = old_quantity + quantity
        
        # Calculate realized PnL if closing/reducing position
        if (old_quantity > 0 and quantity < 0) or (old_quantity < 0 and quantity > 0):
            closed_qty = min(abs(old_quantity), abs(quantity))
            if old_quantity > 0:  # Closing long
                self.realized_pnl += closed_qty * (price - self.avg_price) - commission
            else:  # Closing short
                self.realized_pnl += closed_qty * (self.avg_price - price) - commission
        
        # Update position
        if new_quantity == 0:
            # Position fully closed
            self.quantity = 0
            self.avg_price = 0
        elif (old_quantity > 0 and new_quantity > 0) or (old_quantity < 0 and new_quantity < 0):
            # Adding to position
            self.avg_price = (old_quantity * self.avg_price + quantity * price) / new_quantity
            self.quantity = new_quantity
        else:
            # Reversing position
            self.quantity = new_quantity
            self.avg_price = price
        
        self.last_updated = datetime.now()
    
    def to_dict(self) -> Dict:
        """Convert position to dictionary."""
        return {
            'symbol': self.symbol,
            'quantity': self.quantity,
            'avg_price': self.avg_price,
            'value': self.value,
            'side': self.side,
            'unrealized_pnl': self.unrealized_pnl,
            'realized_pnl': self.realized_pnl,
            'total_pnl': self.total_pnl,
            'opened_at': self.opened_at,
            'last_updated': self.last_updated
        }
    
    def __repr__(self):
        return f"Position({self.symbol} {self.side} {abs(self.quantity)}@${self.avg_price:.2f})"


class OrderManager:
    """Manages orders and positions."""
    
    def __init__(self):
        self.orders: Dict[str, Order] = {}
        self.positions: Dict[str, Position] = {}
        self.order_history: List[Order] = []
        
        logger.info("OrderManager initialized")
    
    def create_order(self,
                    symbol: str,
                    side: str,
                    quantity: int,
                    order_type: str = 'market',
                    limit_price: Optional[float] = None,
                    stop_price: Optional[float] = None) -> Order:
        """
        Create a new order.
        
        Args:
            symbol: Trading symbol
            side: 'buy' or 'sell'
            quantity: Number of shares
            order_type: 'market', 'limit', 'stop', 'stop_limit'
            limit_price: Limit price
            stop_price: Stop price
            
        Returns:
            Order object
        """
        order = Order(
            symbol=symbol,
            side=OrderSide.BUY if side.lower() == 'buy' else OrderSide.SELL,
            quantity=quantity,
            order_type=OrderType[order_type.upper()],
            limit_price=limit_price,
            stop_price=stop_price
        )
        
        self.orders[order.order_id] = order
        logger.info(f"Created order: {order}")
        
        return order
    
    def update_order_status(self, order_id: str, status: OrderStatus,
                           filled_quantity: int = None,
                           filled_price: float = None,
                           commission: float = 0):
        """Update order status and handle fills."""
        if order_id not in self.orders:
            logger.error(f"Order {order_id} not found")
            return
        
        order = self.orders[order_id]
        order.status = status
        
        if status == OrderStatus.FILLED or status == OrderStatus.PARTIALLY_FILLED:
            if filled_quantity is not None:
                order.filled_quantity = filled_quantity
            if filled_price is not None:
                order.filled_price = filled_price
            order.commission = commission
            order.filled_at = datetime.now()
            
            # Update position
            self._update_position_from_fill(order)
        
        elif status == OrderStatus.SUBMITTED:
            order.submitted_at = datetime.now()
        
        logger.info(f"Updated order {order_id}: {status.value}")
    
    def _update_position_from_fill(self, order: Order):
        """Update position based on filled order."""
        symbol = order.symbol
        
        # Get or create position
        if symbol not in self.positions:
            self.positions[symbol] = Position(symbol)
        
        position = self.positions[symbol]
        
        # Calculate quantity change (buy = positive, sell = negative)
        qty_change = order.filled_quantity if order.side == OrderSide.BUY else -order.filled_quantity
        
        # Update position
        position.add_trade(qty_change, order.filled_price, order.commission)
        
        # Remove position if flat
        if position.quantity == 0:
            del self.positions[symbol]
        
        logger.info(f"Updated position for {symbol}: {position}")
    
    def get_position(self, symbol: str) -> Optional[Position]:
        """Get current position for symbol."""
        return self.positions.get(symbol)
    
    def get_all_positions(self) -> Dict[str, Position]:
        """Get all current positions."""
        return self.positions.copy()
    
    def get_order(self, order_id: str) -> Optional[Order]:
        """Get order by ID."""
        return self.orders.get(order_id)
    
    def get_pending_orders(self) -> List[Order]:
        """Get all pending orders."""
        return [
            order for order in self.orders.values()
            if order.status in [OrderStatus.PENDING, OrderStatus.SUBMITTED]
        ]
    
    def cancel_order(self, order_id: str):
        """Cancel an order."""
        if order_id in self.orders:
            self.orders[order_id].status = OrderStatus.CANCELLED
            logger.info(f"Cancelled order {order_id}")
    
    def get_total_pnl(self) -> float:
        """Get total PnL across all positions."""
        return sum(pos.total_pnl for pos in self.positions.values())
    
    def get_portfolio_value(self, prices: Dict[str, float]) -> float:
        """
        Calculate total portfolio value.
        
        Args:
            prices: Dict of {symbol: current_price}
            
        Returns:
            Total portfolio value
        """
        total = 0
        for symbol, position in self.positions.items():
            current_price = prices.get(symbol, position.avg_price)
            position.update_pnl(current_price)
            total += position.value
        
        return total
    
    def get_portfolio_summary(self, prices: Dict[str, float] = None) -> Dict:
        """Get portfolio summary statistics."""
        prices = prices or {}
        
        total_value = 0
        total_pnl = 0
        
        position_summaries = []
        for symbol, position in self.positions.items():
            current_price = prices.get(symbol, position.avg_price)
            position.update_pnl(current_price)
            
            total_value += position.value
            total_pnl += position.total_pnl
            
            position_summaries.append(position.to_dict())
        
        return {
            'num_positions': len(self.positions),
            'total_value': total_value,
            'total_pnl': total_pnl,
            'positions': position_summaries
        }

