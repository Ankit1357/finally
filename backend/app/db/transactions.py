"""Multi-table atomic operations that must commit as a single transaction.

The simple per-call repository functions in ``repositories.py`` each open and
commit their own connection — perfect for single-row reads/writes. A trade,
however, mutates up to four tables (cash balance, positions, trades log, and an
optional snapshot) and must be all-or-nothing. This module keeps that atomicity
inside ``app/db/`` (services never open connections or write SQL) while leaving
the trade *math* to the service layer: the caller computes the final cash
balance, position quantity, and average cost, then hands us the resulting state
to persist.
"""

from __future__ import annotations

from uuid import uuid4

from .connection import get_connection
from .models import DEFAULT_USER_ID, Trade
from .repositories import _ZERO_QTY_EPSILON, _utc_now


def commit_trade(
    *,
    ticker: str,
    side: str,
    quantity: float,
    price: float,
    new_cash_balance: float,
    new_position_quantity: float,
    new_position_avg_cost: float,
    snapshot_total_value: float | None = None,
    user_id: str = DEFAULT_USER_ID,
) -> Trade:
    """Persist a full trade atomically in one transaction and return the Trade.

    The caller (portfolio service) is responsible for all validation and math:
      * ``new_cash_balance`` — the cash balance AFTER this trade.
      * ``new_position_quantity`` / ``new_position_avg_cost`` — the resulting
        ABSOLUTE position state. If ``new_position_quantity`` is ~0 the position
        row is DELETED (sell-to-zero, BUILD_DECISIONS #8).
      * ``snapshot_total_value`` — if given, a ``portfolio_snapshots`` row is
        recorded in the same transaction (record a snapshot immediately after
        each trade per PLAN.md §7).

    Everything commits together; on any error nothing is written.
    """
    now = _utc_now()
    trade = Trade(
        id=str(uuid4()),
        user_id=user_id,
        ticker=ticker,
        side=side,
        quantity=quantity,
        price=price,
        executed_at=now,
    )

    conn = get_connection()
    try:
        # sqlite3 opens an implicit transaction on the first DML statement and
        # holds it until commit/rollback — so these four writes are atomic.
        conn.execute(
            "UPDATE users_profile SET cash_balance = ? WHERE id = ?",
            (new_cash_balance, user_id),
        )

        if abs(new_position_quantity) < _ZERO_QTY_EPSILON:
            conn.execute(
                "DELETE FROM positions WHERE user_id = ? AND ticker = ?",
                (user_id, ticker),
            )
        else:
            conn.execute(
                "INSERT INTO positions "
                "(id, user_id, ticker, quantity, avg_cost, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT (user_id, ticker) DO UPDATE SET "
                "quantity = excluded.quantity, "
                "avg_cost = excluded.avg_cost, "
                "updated_at = excluded.updated_at",
                (str(uuid4()), user_id, ticker, new_position_quantity,
                 new_position_avg_cost, now),
            )

        conn.execute(
            "INSERT INTO trades "
            "(id, user_id, ticker, side, quantity, price, executed_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (trade.id, trade.user_id, trade.ticker, trade.side,
             trade.quantity, trade.price, trade.executed_at),
        )

        if snapshot_total_value is not None:
            conn.execute(
                "INSERT INTO portfolio_snapshots "
                "(id, user_id, total_value, recorded_at) VALUES (?, ?, ?, ?)",
                (str(uuid4()), user_id, snapshot_total_value, now),
            )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return trade
