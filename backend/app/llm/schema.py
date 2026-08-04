"""Structured-output schema for the FinAlly chat assistant.

The LLM is asked to return JSON matching :class:`ChatResponse` (PLAN.md §9). These
Pydantic models are used both as the ``response_format`` for structured outputs and
to validate/repair a JSON-mode fallback response.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class TradeInstruction(BaseModel):
    """A single trade the assistant wants to auto-execute."""

    ticker: str = Field(description="Ticker symbol, e.g. AAPL")
    side: Literal["buy", "sell"] = Field(description="'buy' or 'sell'")
    quantity: float = Field(gt=0, description="Number of shares (fractional allowed)")

    @field_validator("ticker")
    @classmethod
    def _normalize_ticker(cls, v: str) -> str:
        return v.strip().upper()


class WatchlistChange(BaseModel):
    """A single watchlist modification the assistant wants to apply."""

    ticker: str = Field(description="Ticker symbol, e.g. PYPL")
    action: Literal["add", "remove"] = Field(description="'add' or 'remove'")

    @field_validator("ticker")
    @classmethod
    def _normalize_ticker(cls, v: str) -> str:
        return v.strip().upper()


class ChatResponse(BaseModel):
    """The complete structured response the LLM must produce.

    ``message`` is the conversational text shown to the user. ``trades`` and
    ``watchlist_changes`` are optional lists of actions the backend auto-executes.
    """

    message: str = Field(description="Conversational reply shown to the user")
    trades: list[TradeInstruction] = Field(
        default_factory=list, description="Trades to auto-execute (may be empty)"
    )
    watchlist_changes: list[WatchlistChange] = Field(
        default_factory=list, description="Watchlist changes to apply (may be empty)"
    )
