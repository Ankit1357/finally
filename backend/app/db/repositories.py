"""Typed CRUD repository functions for every FinAlly table.

All database access flows through this module — services and routers must never
issue raw SQL. Each function opens its own short-lived connection so callers stay
stateless and thread-safe alongside the market-data background task.

Conventions (BUILD_DECISIONS.md):
    * IDs are UUID4 strings; timestamps are ISO-8601 UTC strings.
    * ``user_id`` defaults to ``"default"`` (single-user).
    * The ``trades`` table is the source of truth for portfolio math.
    * Selling a position to (near) zero DELETES the ``positions`` row.
    * Trade *math* (weighted-average cost, cash changes) lives in the service
      layer; this module only persists what it is told.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

from .connection import get_connection
from .models import (
    DEFAULT_USER_ID,
    ChatMessage,
    PortfolioSnapshot,
    Position,
    Trade,
    UserProfile,
    WatchlistEntry,
)

# Positions with |quantity| below this are treated as fully closed and deleted.
_ZERO_QTY_EPSILON = 1e-9


def _utc_now() -> str:
    """ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).isoformat()


# --------------------------------------------------------------------------- #
# users_profile
# --------------------------------------------------------------------------- #


def _row_to_user(row: sqlite3.Row) -> UserProfile:
    return UserProfile(
        id=row["id"],
        cash_balance=row["cash_balance"],
        created_at=row["created_at"],
    )


def get_user_profile(user_id: str = DEFAULT_USER_ID) -> UserProfile | None:
    """Return the user's profile, or None if it does not exist."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, cash_balance, created_at FROM users_profile WHERE id = ?",
            (user_id,),
        ).fetchone()
    return _row_to_user(row) if row else None


def get_cash_balance(user_id: str = DEFAULT_USER_ID) -> float:
    """Return the user's current cash balance.

    Raises ``KeyError`` if the profile is missing (init_db should prevent this).
    """
    profile = get_user_profile(user_id)
    if profile is None:
        raise KeyError(f"No user profile for user_id={user_id!r}")
    return profile.cash_balance


def set_cash_balance(new_balance: float, user_id: str = DEFAULT_USER_ID) -> UserProfile:
    """Overwrite the user's cash balance and return the updated profile."""
    with get_connection() as conn:
        conn.execute(
            "UPDATE users_profile SET cash_balance = ? WHERE id = ?",
            (new_balance, user_id),
        )
        conn.commit()
    profile = get_user_profile(user_id)
    if profile is None:
        raise KeyError(f"No user profile for user_id={user_id!r}")
    return profile


# --------------------------------------------------------------------------- #
# watchlist
# --------------------------------------------------------------------------- #


def _row_to_watchlist(row: sqlite3.Row) -> WatchlistEntry:
    return WatchlistEntry(
        id=row["id"],
        user_id=row["user_id"],
        ticker=row["ticker"],
        added_at=row["added_at"],
    )


def list_watchlist(user_id: str = DEFAULT_USER_ID) -> list[WatchlistEntry]:
    """Return all watchlist entries for the user, oldest-added first."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, user_id, ticker, added_at FROM watchlist "
            "WHERE user_id = ? ORDER BY added_at ASC",
            (user_id,),
        ).fetchall()
    return [_row_to_watchlist(r) for r in rows]


def list_watchlist_tickers(user_id: str = DEFAULT_USER_ID) -> list[str]:
    """Return just the ticker symbols on the watchlist, oldest-added first."""
    return [e.ticker for e in list_watchlist(user_id)]


def add_watchlist_ticker(ticker: str, user_id: str = DEFAULT_USER_ID) -> WatchlistEntry:
    """Add a ticker to the watchlist. Idempotent on ``(user_id, ticker)``.

    If the ticker is already present, the existing entry is returned unchanged.
    """
    with get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO watchlist (id, user_id, ticker, added_at) "
            "VALUES (?, ?, ?, ?)",
            (str(uuid4()), user_id, ticker, _utc_now()),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, user_id, ticker, added_at FROM watchlist "
            "WHERE user_id = ? AND ticker = ?",
            (user_id, ticker),
        ).fetchone()
    return _row_to_watchlist(row)


def remove_watchlist_ticker(ticker: str, user_id: str = DEFAULT_USER_ID) -> bool:
    """Remove a ticker from the watchlist. Returns True if a row was deleted."""
    with get_connection() as conn:
        cur = conn.execute(
            "DELETE FROM watchlist WHERE user_id = ? AND ticker = ?",
            (user_id, ticker),
        )
        conn.commit()
        return cur.rowcount > 0


def is_watched(ticker: str, user_id: str = DEFAULT_USER_ID) -> bool:
    """True if the ticker is currently on the user's watchlist."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT 1 FROM watchlist WHERE user_id = ? AND ticker = ?",
            (user_id, ticker),
        ).fetchone()
    return row is not None


# --------------------------------------------------------------------------- #
# positions
# --------------------------------------------------------------------------- #


def _row_to_position(row: sqlite3.Row) -> Position:
    return Position(
        id=row["id"],
        user_id=row["user_id"],
        ticker=row["ticker"],
        quantity=row["quantity"],
        avg_cost=row["avg_cost"],
        updated_at=row["updated_at"],
    )


def list_positions(user_id: str = DEFAULT_USER_ID) -> list[Position]:
    """Return all open positions for the user, by ticker."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, user_id, ticker, quantity, avg_cost, updated_at FROM positions "
            "WHERE user_id = ? ORDER BY ticker ASC",
            (user_id,),
        ).fetchall()
    return [_row_to_position(r) for r in rows]


def get_position(ticker: str, user_id: str = DEFAULT_USER_ID) -> Position | None:
    """Return the open position for a ticker, or None if none is held."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, user_id, ticker, quantity, avg_cost, updated_at FROM positions "
            "WHERE user_id = ? AND ticker = ?",
            (user_id, ticker),
        ).fetchone()
    return _row_to_position(row) if row else None


def upsert_position(
    ticker: str,
    quantity: float,
    avg_cost: float,
    user_id: str = DEFAULT_USER_ID,
) -> Position | None:
    """Set the absolute quantity and avg_cost for a ticker's position.

    This persists an already-computed position state (the service layer owns the
    weighted-average math). If ``quantity`` rounds to ~zero the position row is
    DELETED and None is returned (BUILD_DECISIONS: sell-to-zero deletes the row).
    Otherwise the row is inserted or updated and the resulting Position returned.
    """
    if abs(quantity) < _ZERO_QTY_EPSILON:
        delete_position(ticker, user_id)
        return None

    now = _utc_now()
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (user_id, ticker) DO UPDATE SET "
            "quantity = excluded.quantity, "
            "avg_cost = excluded.avg_cost, "
            "updated_at = excluded.updated_at",
            (str(uuid4()), user_id, ticker, quantity, avg_cost, now),
        )
        conn.commit()
    return get_position(ticker, user_id)


def delete_position(ticker: str, user_id: str = DEFAULT_USER_ID) -> bool:
    """Delete a position row outright. Returns True if a row was deleted."""
    with get_connection() as conn:
        cur = conn.execute(
            "DELETE FROM positions WHERE user_id = ? AND ticker = ?",
            (user_id, ticker),
        )
        conn.commit()
        return cur.rowcount > 0


# --------------------------------------------------------------------------- #
# trades
# --------------------------------------------------------------------------- #


def _row_to_trade(row: sqlite3.Row) -> Trade:
    return Trade(
        id=row["id"],
        user_id=row["user_id"],
        ticker=row["ticker"],
        side=row["side"],
        quantity=row["quantity"],
        price=row["price"],
        executed_at=row["executed_at"],
    )


def record_trade(
    ticker: str,
    side: str,
    quantity: float,
    price: float,
    user_id: str = DEFAULT_USER_ID,
) -> Trade:
    """Append a trade to the immutable trade log and return it."""
    trade = Trade(
        id=str(uuid4()),
        user_id=user_id,
        ticker=ticker,
        side=side,
        quantity=quantity,
        price=price,
        executed_at=_utc_now(),
    )
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                trade.id,
                trade.user_id,
                trade.ticker,
                trade.side,
                trade.quantity,
                trade.price,
                trade.executed_at,
            ),
        )
        conn.commit()
    return trade


def list_trades(
    user_id: str = DEFAULT_USER_ID,
    limit: int | None = None,
) -> list[Trade]:
    """Return the trade log, most recent first. Optionally capped to ``limit``."""
    sql = (
        "SELECT id, user_id, ticker, side, quantity, price, executed_at FROM trades "
        "WHERE user_id = ? ORDER BY executed_at DESC"
    )
    params: tuple = (user_id,)
    if limit is not None:
        sql += " LIMIT ?"
        params = (user_id, limit)
    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_row_to_trade(r) for r in rows]


# --------------------------------------------------------------------------- #
# portfolio_snapshots
# --------------------------------------------------------------------------- #


def _row_to_snapshot(row: sqlite3.Row) -> PortfolioSnapshot:
    return PortfolioSnapshot(
        id=row["id"],
        user_id=row["user_id"],
        total_value=row["total_value"],
        recorded_at=row["recorded_at"],
    )


def record_snapshot(
    total_value: float,
    user_id: str = DEFAULT_USER_ID,
) -> PortfolioSnapshot:
    """Append a portfolio-value snapshot and return it."""
    snapshot = PortfolioSnapshot(
        id=str(uuid4()),
        user_id=user_id,
        total_value=total_value,
        recorded_at=_utc_now(),
    )
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) "
            "VALUES (?, ?, ?, ?)",
            (snapshot.id, snapshot.user_id, snapshot.total_value, snapshot.recorded_at),
        )
        conn.commit()
    return snapshot


def list_snapshots(
    user_id: str = DEFAULT_USER_ID,
    limit: int | None = None,
) -> list[PortfolioSnapshot]:
    """Return portfolio snapshots ascending by time (for the P&L chart).

    When ``limit`` is given, the most recent ``limit`` snapshots are returned,
    still in ascending time order.
    """
    with get_connection() as conn:
        if limit is None:
            rows = conn.execute(
                "SELECT id, user_id, total_value, recorded_at FROM portfolio_snapshots "
                "WHERE user_id = ? ORDER BY recorded_at ASC",
                (user_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, user_id, total_value, recorded_at FROM ("
                "  SELECT id, user_id, total_value, recorded_at FROM portfolio_snapshots "
                "  WHERE user_id = ? ORDER BY recorded_at DESC LIMIT ?"
                ") ORDER BY recorded_at ASC",
                (user_id, limit),
            ).fetchall()
    return [_row_to_snapshot(r) for r in rows]


# --------------------------------------------------------------------------- #
# chat_messages
# --------------------------------------------------------------------------- #


def _row_to_chat(row: sqlite3.Row) -> ChatMessage:
    return ChatMessage(
        id=row["id"],
        user_id=row["user_id"],
        role=row["role"],
        content=row["content"],
        actions=row["actions"],
        created_at=row["created_at"],
    )


def add_chat_message(
    role: str,
    content: str,
    actions: str | None = None,
    user_id: str = DEFAULT_USER_ID,
) -> ChatMessage:
    """Append a chat message and return it.

    ``actions`` is a display-only JSON string (BUILD_DECISIONS #14) and should be
    None for user turns.
    """
    message = ChatMessage(
        id=str(uuid4()),
        user_id=user_id,
        role=role,
        content=content,
        actions=actions,
        created_at=_utc_now(),
    )
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                message.id,
                message.user_id,
                message.role,
                message.content,
                message.actions,
                message.created_at,
            ),
        )
        conn.commit()
    return message


def list_recent_chat_messages(
    limit: int = 20,
    user_id: str = DEFAULT_USER_ID,
) -> list[ChatMessage]:
    """Return the most recent ``limit`` chat messages in ascending time order.

    Defaults to 20 (10 turns) per BUILD_DECISIONS #9 — the conversation-history
    budget for the LLM prompt.
    """
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, user_id, role, content, actions, created_at FROM ("
            "  SELECT id, user_id, role, content, actions, created_at FROM chat_messages "
            "  WHERE user_id = ? ORDER BY created_at DESC LIMIT ?"
            ") ORDER BY created_at ASC",
            (user_id, limit),
        ).fetchall()
    return [_row_to_chat(r) for r in rows]
