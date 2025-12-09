"""
Centralized settings loader for the chat-based trading agent.

Reads environment variables and provides validated access to:
- Alpaca paper trading configuration
- OpenRouter LLM configuration
- Risk limits
"""

from functools import lru_cache
import os
from pydantic import BaseModel, Field, HttpUrl, ValidationError, field_validator


class AlpacaSettings(BaseModel):
    api_key: str = Field(alias="APCA_API_KEY_ID")
    api_secret: str = Field(alias="APCA_API_SECRET_KEY")
    trading_base_url: HttpUrl = Field(
        default="https://paper-api.alpaca.markets", alias="APCA_API_BASE_URL"
    )
    data_base_url: HttpUrl = Field(
        default="https://data.alpaca.markets", alias="APCA_API_DATA_URL"
    )

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_secret)


class OpenRouterSettings(BaseModel):
    api_key: str = Field(alias="OPENROUTER_API_KEY")
    base_url: HttpUrl = Field(
        default="https://openrouter.ai/api/v1", alias="OPENROUTER_BASE_URL"
    )
    model: str = Field(default="deepseek/deepseek-chat", alias="OPENROUTER_MODEL")
    http_referer: str | None = Field(default=None, alias="HTTP_REFERER")
    x_title: str | None = Field(default=None, alias="X_TITLE")

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)


class RiskSettings(BaseModel):
    max_position_pct_per_symbol: float = Field(
        default=5.0, alias="MAX_POSITION_PCT_PER_SYMBOL"
    )
    max_daily_loss_pct: float = Field(default=3.0, alias="MAX_DAILY_LOSS_PCT")
    max_open_positions: int = Field(default=5, alias="MAX_OPEN_POSITIONS")
    allowed_symbols: list[str] = Field(default_factory=list, alias="ALLOWED_SYMBOLS")

    @field_validator("allowed_symbols", mode="before")
    @classmethod
    def split_symbols(cls, v):
        if isinstance(v, str):
            return [s.strip().upper() for s in v.split(",") if s.strip()]
        return v or []


class AppSettings(BaseModel):
    trading_mode: str = Field(default="paper", alias="TRADING_MODE")
    capital: float = Field(default=100000.0, alias="CAPITAL")

    alpaca: AlpacaSettings
    openrouter: OpenRouterSettings
    risk: RiskSettings

    @field_validator("trading_mode")
    @classmethod
    def validate_mode(cls, v):
        mode = v.lower()
        if mode not in {"paper", "backtest"}:
            # Enforce safety: live trading not allowed in this project
            raise ValueError("Only 'paper' or 'backtest' modes are allowed")
        return mode


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """
    Load and cache settings from environment variables.
    Raises ValidationError with clear messaging if required values are missing.
    """
    try:
        return AppSettings(
            **os.environ, alpaca=AlpacaSettings(**os.environ), openrouter=OpenRouterSettings(**os.environ), risk=RiskSettings(**os.environ)
        )
    except ValidationError as exc:
        missing = []
        for err in exc.errors():
            loc = ".".join(str(p) for p in err["loc"])
            missing.append(f"{loc}: {err['msg']}")
        raise RuntimeError(
            "Configuration error. Please set the required environment variables:\n"
            + "\n".join(missing)
        ) from exc


settings = get_settings()

