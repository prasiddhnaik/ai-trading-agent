"""
Alpaca client wrapper (paper trading only).

All Alpaca interactions are centralized here:
- Account and positions
- Quotes (latest price)
- Order submission and cancellation

Environment-driven configuration (no literals in code):
- APCA_API_KEY_ID
- APCA_API_SECRET_KEY
- APCA_API_BASE_URL (https://paper-api.alpaca.markets)
- APCA_API_DATA_URL (https://data.alpaca.markets)
"""

from typing import Any, Dict, List, Optional
from datetime import datetime

from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce, OrderType as AlpacaOrderType
from alpaca.data import StockHistoricalDataClient
from alpaca.data.requests import StockLatestQuoteRequest
from alpaca.data.timeframe import TimeFrame

from config.settings import settings
from src.utils import logger


class AlpacaClient:
    """Thin wrapper around Alpaca SDK, paper-only."""

    def __init__(self):
        if settings.trading_mode != "paper":
            raise RuntimeError("Only paper trading is allowed in this project.")

        self.trading = TradingClient(
            settings.alpaca.api_key,
            settings.alpaca.api_secret,
            paper=True,  # Safety: paper only
            url=str(settings.alpaca.trading_base_url),
        )
        self.data = StockHistoricalDataClient(
            settings.alpaca.api_key,
            settings.alpaca.api_secret,
            url=str(settings.alpaca.data_base_url),
        )
        logger.info("AlpacaClient initialized (paper trading)")

    # ------------------------- Account & Positions ------------------------- #
    def get_account(self) -> Dict[str, Any]:
        acct = self.trading.get_account()
        return {
            "id": acct.id,
            "status": acct.status,
            "cash": float(acct.cash),
            "portfolio_value": float(acct.portfolio_value),
            "buying_power": float(acct.buying_power),
            "equity": float(acct.equity),
        }

    def get_positions(self) -> List[Dict[str, Any]]:
        positions = self.trading.get_all_positions()
        parsed = []
        for p in positions:
            parsed.append(
                {
                    "symbol": p.symbol,
                    "qty": float(p.qty),
                    "avg_entry_price": float(p.avg_entry_price),
                    "market_value": float(p.market_value),
                    "unrealized_pl": float(p.unrealized_pl),
                }
            )
        return parsed

    # ----------------------------- Market Data ----------------------------- #
    def get_latest_price(self, symbol: str) -> Optional[float]:
        try:
            quote_req = StockLatestQuoteRequest(symbol_or_symbols=symbol)
            quote = self.data.get_stock_latest_quote(quote_req)
            if quote and symbol in quote:
                # price approximation via midpoint
                bid = quote[symbol].bid_price or 0
                ask = quote[symbol].ask_price or 0
                if bid and ask:
                    return (bid + ask) / 2
                return quote[symbol].last or ask or bid
            return None
        except Exception as exc:
            logger.error(f"Failed to fetch latest price for {symbol}: {exc}")
            return None

    # ------------------------------- Orders -------------------------------- #
    def submit_order(
        self,
        symbol: str,
        qty: float,
        side: str,
        order_type: str = "market",
        time_in_force: str = "day",
        limit_price: Optional[float] = None,
    ) -> Dict[str, Any]:
        side_enum = OrderSide.BUY if side.lower() == "buy" else OrderSide.SELL
        tif_enum = TimeInForce.DAY if time_in_force.lower() == "day" else TimeInForce.GTC

        if order_type == "limit":
            if limit_price is None:
                raise ValueError("limit_price required for limit orders")
            req = LimitOrderRequest(
                symbol=symbol,
                qty=qty,
                side=side_enum,
                limit_price=limit_price,
                time_in_force=tif_enum,
            )
        else:
            req = MarketOrderRequest(
                symbol=symbol,
                qty=qty,
                side=side_enum,
                time_in_force=tif_enum,
            )

        order = self.trading.submit_order(req)
        return {
            "id": order.id,
            "symbol": order.symbol,
            "side": order.side.value,
            "qty": float(order.qty),
            "type": order.type.value,
            "status": order.status.value,
            "submitted_at": order.submitted_at,
        }

    def cancel_order(self, order_id: str) -> bool:
        try:
            self.trading.cancel_order_by_id(order_id)
            return True
        except Exception as exc:
            logger.error(f"Failed to cancel order {order_id}: {exc}")
            return False

    # ------------------------------ Smoke Tests ---------------------------- #
    def smoke_test(self, symbol: str = "AAPL") -> Dict[str, Any]:
        """Run basic connectivity checks: account, positions, latest price."""
        try:
            account = self.get_account()
            positions = self.get_positions()
            price = self.get_latest_price(symbol)
            return {
                "account_ok": bool(account),
                "positions_ok": positions is not None,
                "price_ok": price is not None,
                "price": price,
            }
        except Exception as exc:
            logger.error(f"Smoke test failed: {exc}")
            return {"error": str(exc)}

