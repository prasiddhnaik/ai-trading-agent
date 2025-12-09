"""
Risk checks for the chat-driven trading agent.
"""

from typing import List, Dict

from config.settings import settings
from core.schemas import Action, RiskCheckResult


def check_allowed_symbols(action: Action) -> RiskCheckResult:
    if not action.symbol:
        return RiskCheckResult(allowed=False, reasons=["symbol is required"])

    if settings.risk.allowed_symbols and action.symbol not in settings.risk.allowed_symbols:
        return RiskCheckResult(allowed=False, reasons=[f"symbol {action.symbol} not allowed"])

    return RiskCheckResult(allowed=True)


def check_position_size(action: Action, account: Dict, price: float | None) -> RiskCheckResult:
    reasons: List[str] = []

    if action.intent == "no_action":
        return RiskCheckResult(allowed=True)

    if action.quantity is None or action.quantity <= 0:
        reasons.append("quantity must be > 0")

    equity = float(account.get("equity", 0))
    if equity <= 0:
        reasons.append("account equity unavailable or zero")

    if price is None or price <= 0:
        reasons.append("price unavailable")

    if reasons:
        return RiskCheckResult(allowed=False, reasons=reasons)

    notional = action.quantity * price
    max_notional = equity * settings.risk.max_position_pct_per_symbol / 100.0
    if notional > max_notional:
        reasons.append(
            f"position too large: ${notional:,.2f} > {settings.risk.max_position_pct_per_symbol}% of equity (${max_notional:,.2f})"
        )

    return RiskCheckResult(allowed=not reasons, reasons=reasons)


def check_open_positions_limit(current_positions: List[Dict]) -> RiskCheckResult:
    if len(current_positions) >= settings.risk.max_open_positions:
        return RiskCheckResult(
            allowed=False,
            reasons=[f"max open positions reached ({settings.risk.max_open_positions})"],
        )
    return RiskCheckResult(allowed=True)


def run_all_risk_checks(action: Action, account: Dict, price: float | None, positions: List[Dict]) -> RiskCheckResult:
    checks = [
        check_allowed_symbols(action),
        check_position_size(action, account, price),
        check_open_positions_limit(positions),
    ]

    reasons: List[str] = []
    allowed = True
    for c in checks:
        if not c.allowed:
            allowed = False
            reasons.extend(c.reasons)

    return RiskCheckResult(allowed=allowed, reasons=reasons)

