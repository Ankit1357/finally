"""SQLite connection management and lazy schema initialization.

The DB path is resolved from the ``FINALLY_DB_PATH`` env var, defaulting to
``/app/db/finally.db`` (the container bind-mount target). When that directory is
not writable — i.e. running locally outside Docker — we fall back to
``backend/db/finally.db``. Parent directories are created as needed.

Every connection enables foreign keys and a busy timeout. ``row_factory`` is set
to ``sqlite3.Row`` so repositories can address columns by name.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .models import DEFAULT_USER_ID

# Default watchlist seeded on first init (PLAN.md §7).
DEFAULT_TICKERS: list[str] = [
    "AAPL",
    "GOOGL",
    "MSFT",
    "AMZN",
    "TSLA",
    "NVDA",
    "META",
    "JPM",
    "V",
    "NFLX",
]
DEFAULT_CASH_BALANCE = 10000.0

_CONTAINER_DEFAULT_PATH = Path("/app/db/finally.db")
_LOCAL_FALLBACK_PATH = Path(__file__).resolve().parents[2] / "db" / "finally.db"
_SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def _utc_now() -> str:
    """ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).isoformat()


def resolve_db_path() -> Path:
    """Determine the SQLite file path.

    Order of preference:
    1. ``FINALLY_DB_PATH`` env var, if set.
    2. ``/app/db/finally.db`` if its parent directory exists and is writable
       (the Docker bind mount).
    3. ``backend/db/finally.db`` local fallback.

    The chosen path's parent directory is created if missing.
    """
    env_path = os.environ.get("FINALLY_DB_PATH")
    if env_path:
        path = Path(env_path)
    elif _container_dir_available():
        path = _CONTAINER_DEFAULT_PATH
    else:
        path = _LOCAL_FALLBACK_PATH

    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _container_dir_available() -> bool:
    """True if the container bind-mount dir exists and is writable."""
    parent = _CONTAINER_DEFAULT_PATH.parent
    return parent.is_dir() and os.access(parent, os.W_OK)


def get_connection() -> sqlite3.Connection:
    """Open a new SQLite connection with FinAlly's standard settings.

    Callers own the connection lifecycle (use as a context manager or close
    explicitly). Foreign keys are enabled and a busy timeout is set so
    concurrent writers from background tasks don't immediately error.
    """
    path = resolve_db_path()
    conn = sqlite3.connect(str(path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 10000")
    return conn


def init_db() -> None:
    """Create tables if missing and seed default data if the DB is empty.

    Idempotent: safe to call on every startup. Seeding only happens when the
    ``users_profile`` table has no rows, so restarts preserve existing state.
    """
    schema_sql = _SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection() as conn:
        conn.executescript(schema_sql)
        _seed_if_empty(conn)
        conn.commit()


def _seed_if_empty(conn: sqlite3.Connection) -> None:
    """Insert the default user profile and watchlist if none exist."""
    row = conn.execute("SELECT COUNT(*) AS n FROM users_profile").fetchone()
    if row["n"] > 0:
        return

    now = _utc_now()
    conn.execute(
        "INSERT INTO users_profile (id, cash_balance, created_at) VALUES (?, ?, ?)",
        (DEFAULT_USER_ID, DEFAULT_CASH_BALANCE, now),
    )
    conn.executemany(
        "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
        [(str(uuid4()), DEFAULT_USER_ID, ticker, now) for ticker in DEFAULT_TICKERS],
    )
