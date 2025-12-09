"""
Pydantic schemas for trading agent protocol.
"""

from __future__ import annotations

from typing import Optional, Literal, Any
from pydantic import BaseModel, Field, validator


class Action(BaseModel):
    """
    Structured action emitted by the LLM.
    The backend enforces these fields before any order is sent.
    """

    intent: Literal["open_position", "close_position", "no_action"] = "no_action"
    symbol: Optional[str] = None
    side: Optional[Literal["buy", "sell"]] = None
    quantity: Optional[float] = None
    order_type: Literal["market", "limit"] = "market"
    limit_price: Optional[float] = None
    time_in_force: Literal["day", "gtc"] = "day"

    @validator("symbol")
    def uppercase_symbol(cls, v):
        return v.upper() if v else v

    @validator("quantity")
    def positive_qty(cls, v):
        if v is not None and v <= 0:
            raise ValueError("quantity must be positive")
        return v


class LLMActionResponse(BaseModel):
    explanation: str
    action: Action


class RiskCheckResult(BaseModel):
    allowed: bool
    reasons: list[str] = Field(default_factory=list)


class AgentResult(BaseModel):
    explanation: str
    action: Action
    risk: RiskCheckResult
    executed: bool = False
    order_result: Optional[Any] = None

