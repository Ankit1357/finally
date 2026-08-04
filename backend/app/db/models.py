"""Typed row models for the FinAlly database.

These are plain dataclasses mirroring the table schema (PLAN.md §7). Repositories
return these instead of raw sqlite3.Row objects so services get static typing.
"""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_USER_ID = "default"


@dataclass(frozen=True, slots=True)
class UserProfile:
    """A row of ``users_profile`` — single-user cash balance state."""

    id: str
    cash_balance: float
    created_at: str


@dataclass(frozen=True, slots=True)
class WatchlistEntry:
    """A row of ``watchlist`` — a ticker the user is watching."""

    id: str
    user_id: str
    ticker: str
    added_at: str


@dataclass(frozen=True, slots=True)
class Position:
    """A row of ``positions`` — a current holding (one per ticker per user)."""

    id: str
    user_id: str
    ticker: str
    quantity: float
    avg_cost: float
    updated_at: str


@dataclass(frozen=True, slots=True)
class Trade:
    """A row of ``trades`` — an append-only trade log entry."""

    id: str
    user_id: str
    ticker: str
    side: str  # "buy" or "sell"
    quantity: float
    price: float
    executed_at: str


@dataclass(frozen=True, slots=True)
class PortfolioSnapshot:
    """A row of ``portfolio_snapshots`` — total portfolio value at a point in time."""

    id: str
    user_id: str
    total_value: float
    recorded_at: str


@dataclass(frozen=True, slots=True)
class ChatMessage:
    """A row of ``chat_messages`` — one turn of LLM conversation history."""

    id: str
    user_id: str
    role: str  # "user" or "assistant"
    content: str
    actions: str | None  # JSON string of executed actions (display-only), null for user turns
    created_at: str
