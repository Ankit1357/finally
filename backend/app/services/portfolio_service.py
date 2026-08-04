"""Portfolio business logic: valuation, P&L, and trade execution.

All money math lives here (BUILD_DECISIONS money rules). Prices come from the
live ``PriceCache``; persistence goes through ``app.db`` repositories. The
``trades`` table is the source of truth for holdings; positions store the
running quantity + weighted-average cost.

The public ``execute_trade`` / ``get_portfolio`` functions are also imported by
the LLM chat service to auto-execute trades, so their signatures are stable.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import HTTPException

from app import db
from app.market import PriceCache
from app.services.pricing import normalize_ticker, require_price

logger = logging.getLogger(__name__)

_VALID_SIDES = {"buy", "sell"}


def build_portfolio(cache: PriceCache) -> dict[str, Any]:
    """Compute the full portfolio snapshot dict (GET /api/portfolio shape).

    Positions are valued at the current cache price. A position whose ticker has
    no cached price yet is valued at its ``avg_cost`` so totals stay sensible
    until the first tick arrives.
    """
    cash_balance = db.get_cash_balance()
    positions_out: list[dict[str, Any]] = []
    positions_value = 0.0
    total_cost = 0.0

    for pos in db.list_positions():
        price = cache.get_price(pos.ticker)
        current_price = price if price is not None else pos.avg_cost
        market_value = pos.quantity * current_price
        cost_basis = pos.quantity * pos.avg_cost
        unrealized = market_value - cost_basis
        pnl_percent = (unrealized / cost_basis * 100.0) if cost_basis else 0.0

        positions_value += market_value
        total_cost += cost_basis
        positions_out.append(
            {
                "ticker": pos.ticker,
                "quantity": pos.quantity,
                "avg_cost": pos.avg_cost,
                "current_price": current_price,
                "market_value": market_value,
                "unrealized_pnl": unrealized,
                "unrealized_pnl_percent": pnl_percent,
            }
        )

    total_value = cash_balance + positions_value
    return {
        "cash_balance": cash_balance,
        "total_value": total_value,
        "positions_value": positions_value,
        "unrealized_pnl": positions_value - total_cost,
        "positions": positions_out,
    }


def compute_total_value(cache: PriceCache) -> float:
    """Total portfolio value (cash + positions at live prices).

    Used by the background snapshot task; avoids building the full dict.
    """
    total = db.get_cash_balance()
    for pos in db.list_positions():
        price = cache.get_price(pos.ticker)
        total += pos.quantity * (price if price is not None else pos.avg_cost)
    return total


def get_history() -> dict[str, Any]:
    """Return portfolio value snapshots ascending by time (P&L chart data)."""
    snapshots = db.list_snapshots()
    return {
        "snapshots": [
            {"total_value": s.total_value, "recorded_at": s.recorded_at} for s in snapshots
        ]
    }


async def execute_trade(
    ticker: str,
    quantity: float,
    side: str,
    cache: PriceCache,
    app_state: Any | None = None,
) -> dict[str, Any]:
    """Validate and execute a market order, returning ``{"trade", "portfolio"}``.

    Steps (BUILD_DECISIONS money rules):
      1. Normalize + validate ticker and side; quantity must be > 0.
      2. Resolve the fill price from the live cache (400 if none).
      3. Buy: require ``cash >= quantity * price``; update weighted avg_cost.
         Sell: require ``position.quantity >= quantity``; avg_cost unchanged,
         quantity decreases (row deleted at ~zero).
      4. Persist cash, position, the trade row, and a portfolio snapshot.

    ``app_state`` (optional) lets a buy of a brand-new ticker enter the tracked
    set so it gets a live price going forward. Raises ``HTTPException(400)`` on
    any validation failure.
    """
    ticker = normalize_ticker(ticker)
    side = (side or "").strip().lower()
    if side not in _VALID_SIDES:
        raise HTTPException(status_code=400, detail="side must be 'buy' or 'sell'")
    if quantity is None or quantity <= 0:
        raise HTTPException(status_code=400, detail="quantity must be positive")

    # Ensure the ticker is tracked so it has (or will have) a live price. For a
    # brand-new buy this synthesizes a seed price in simulator mode.
    if app_state is not None:
        await app_state.ensure_tracked(ticker)

    price = require_price(cache, ticker)
    existing = db.get_position(ticker)

    if side == "buy":
        cost = quantity * price
        cash = db.get_cash_balance()
        if cash < cost:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient cash: need {cost:.2f}, have {cash:.2f}",
            )
        prev_qty = existing.quantity if existing else 0.0
        prev_cost = existing.avg_cost if existing else 0.0
        new_qty = prev_qty + quantity
        # Weighted-average cost across the old and new shares.
        new_avg_cost = ((prev_qty * prev_cost) + (quantity * price)) / new_qty

        db.set_cash_balance(cash - cost)
        db.upsert_position(ticker, new_qty, new_avg_cost)

    else:  # sell
        if existing is None or existing.quantity < quantity:
            held = existing.quantity if existing else 0.0
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient shares: need {quantity}, have {held}",
            )
        proceeds = quantity * price
        new_qty = existing.quantity - quantity

        db.set_cash_balance(db.get_cash_balance() + proceeds)
        # avg_cost unchanged on sell; upsert deletes the row when new_qty ~= 0.
        db.upsert_position(ticker, new_qty, existing.avg_cost)

    trade = db.record_trade(ticker, side, quantity, price)

    portfolio = build_portfolio(cache)
    db.record_snapshot(portfolio["total_value"])

    logger.info("Executed %s %s x%s @ %.2f", side, ticker, quantity, price)
    return {
        "trade": {
            "id": trade.id,
            "ticker": trade.ticker,
            "side": trade.side,
            "quantity": trade.quantity,
            "price": trade.price,
            "executed_at": trade.executed_at,
        },
        "portfolio": portfolio,
    }
