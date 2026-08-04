"""Database subsystem for FinAlly.

All persistence flows through this package — services and routers import from
``app.db`` and never touch sqlite3 directly.

Typical use::

    from app.db import init_db, list_positions, record_trade

    init_db()                      # lazy: create tables + seed if empty (idempotent)
    positions = list_positions()
    trade = record_trade("AAPL", "buy", 5, 195.2)
"""

from .connection import (
    DEFAULT_CASH_BALANCE,
    DEFAULT_TICKERS,
    get_connection,
    init_db,
    resolve_db_path,
)
from .models import (
    DEFAULT_USER_ID,
    ChatMessage,
    PortfolioSnapshot,
    Position,
    Trade,
    UserProfile,
    WatchlistEntry,
)
from .repositories import (
    add_chat_message,
    add_watchlist_ticker,
    delete_position,
    get_cash_balance,
    get_position,
    get_user_profile,
    is_watched,
    list_positions,
    list_recent_chat_messages,
    list_snapshots,
    list_trades,
    list_watchlist,
    list_watchlist_tickers,
    record_snapshot,
    record_trade,
    remove_watchlist_ticker,
    set_cash_balance,
    upsert_position,
)
from .transactions import commit_trade

__all__ = [
    # connection / init
    "init_db",
    "get_connection",
    "resolve_db_path",
    "DEFAULT_TICKERS",
    "DEFAULT_CASH_BALANCE",
    "DEFAULT_USER_ID",
    # models
    "UserProfile",
    "WatchlistEntry",
    "Position",
    "Trade",
    "PortfolioSnapshot",
    "ChatMessage",
    # users_profile
    "get_user_profile",
    "get_cash_balance",
    "set_cash_balance",
    # watchlist
    "list_watchlist",
    "list_watchlist_tickers",
    "add_watchlist_ticker",
    "remove_watchlist_ticker",
    "is_watched",
    # positions
    "list_positions",
    "get_position",
    "upsert_position",
    "delete_position",
    # trades
    "record_trade",
    "list_trades",
    "commit_trade",
    # snapshots
    "record_snapshot",
    "list_snapshots",
    # chat
    "add_chat_message",
    "list_recent_chat_messages",
]
