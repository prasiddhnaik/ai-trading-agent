"""
Agent orchestrator: OpenRouter (LLM) + Alpaca (paper) with local risk controls.
"""

from __future__ import annotations

import json
import re
from typing import Dict, List, Optional, Any

from adapters.alpaca_client import AlpacaClient
from adapters.llm_client import LLMClient
from config.settings import settings
from core.schemas import Action, LLMActionResponse, AgentResult
from core.risk import run_all_risk_checks
from src.utils import logger


SYSTEM_PROMPT = """You are a cautious trading assistant. Rules:
- Paper trading only. Never mention or imply real money.
- Follow risk discipline and keep sizes small.
- If uncertain, choose no_action.
- Respond with a clear explanation AND an ACTION JSON.

ACTION schema (strict):
{
  "intent": "open_position" | "close_position" | "no_action",
  "symbol": "AAPL",
  "side": "buy" | "sell",
  "quantity": 1,
  "order_type": "market" | "limit",
  "limit_price": null,
  "time_in_force": "day"
}

If no trade: set intent = "no_action" and others can be null.
Keep quantity small (paper learning)."""


class TradingAgent:
    """Coordinates LLM reasoning with Alpaca execution under risk controls."""

    def __init__(self):
        self.llm = LLMClient()
        self.alpaca = AlpacaClient()

    # --------------------------- Prompt Construction --------------------------- #
    def _build_messages(self, user_message: str, account: Dict, positions: List[Dict]) -> List[Dict[str, str]]:
        pos_summary = "\n".join(
            [
                f"- {p['symbol']}: qty={p['qty']} avg=${p['avg_entry_price']}"
                for p in positions
            ]
        ) or "None"

        system = SYSTEM_PROMPT + f"""

Risk limits (enforced after your response):
- Max position per symbol: {settings.risk.max_position_pct_per_symbol}% of equity
- Max daily loss: {settings.risk.max_daily_loss_pct}% (trading halts if breached)
- Max open positions: {settings.risk.max_open_positions}
- Allowed symbols: {settings.risk.allowed_symbols or 'Any (defaults)'}"""

        user = f"""User request: {user_message}

Account snapshot:
- Equity: ${account.get('equity', 'N/A')}
- Cash: ${account.get('cash', 'N/A')}
- Buying power: ${account.get('buying_power', 'N/A')}

Open positions:
{pos_summary}

Provide an explanation and an ACTION JSON."""

        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]

    # --------------------------- Response Parsing ----------------------------- #
    @staticmethod
    def _extract_action_from_text(text: str) -> Action:
        """
        Extract the JSON action block from the LLM text.
        Looks for the first JSON object in the response.
        """
        try:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                raw = match.group(0)
                data = json.loads(raw)
                return Action(**data)
        except Exception as exc:
            logger.warning(f"Failed to parse ACTION JSON: {exc}")
        return Action()  # defaults to no_action

    # ---------------------------- Main Handling ------------------------------- #
    def handle_message(self, user_message: str, auto_execute: bool = False) -> AgentResult:
        # Fetch current state
        account = self.alpaca.get_account()
        positions = self.alpaca.get_positions()

        # Build prompt and call LLM
        messages = self._build_messages(user_message, account, positions)
        llm_raw = self.llm.chat(messages)
        content = llm_raw["choices"][0]["message"]["content"]

        # Parse action
        action = self._extract_action_from_text(content)
        explanation = content.split("```")[0].strip() if "```" in content else content.strip()

        # Price for risk sizing if available
        price = None
        if action.symbol:
            price = self.alpaca.get_latest_price(action.symbol)

        # Run risk checks
        risk_result = run_all_risk_checks(action, account, price, positions)

        executed = False
        order_result: Optional[Any] = None
        if auto_execute and risk_result.allowed and action.intent != "no_action":
            if action.intent == "open_position":
                order_result = self.alpaca.submit_order(
                    symbol=action.symbol,
                    qty=action.quantity,
                    side=action.side or "buy",
                    order_type=action.order_type,
                    time_in_force=action.time_in_force,
                    limit_price=action.limit_price,
                )
                executed = True
            elif action.intent == "close_position":
                # For simplicity, closing = submit opposite side for current qty
                current = next((p for p in positions if p["symbol"] == action.symbol), None)
                if current:
                    side = "sell" if current["qty"] > 0 else "buy"
                    qty = abs(current["qty"])
                    order_result = self.alpaca.submit_order(
                        symbol=action.symbol,
                        qty=qty,
                        side=side,
                        order_type="market",
                        time_in_force="day",
                    )
                    executed = True

        return AgentResult(
            explanation=explanation,
            action=action,
            risk=risk_result,
            executed=executed,
            order_result=order_result,
        )

