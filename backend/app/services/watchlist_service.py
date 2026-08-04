"""Watchlist business logic: listing with live prices, add, remove.

The tracked ticker set is the union of the watchlist and every open position
(BUILD_DECISIONS §1-2). Adding a ticker enters it into the market source (which
synthesizes a seed price for unknown symbols in simulator mode). Removing a
ticker stops tracking it *only if* no position keeps it alive.
"""

from __future__ import annotations

import logging
from typing import Any

from app import db
from app.market import PriceCache
from app.services.pricing import normalize_ticker

logger = logging.getLogger(__name__)


def build_watchlist(cache: PriceCache) -> dict[str, Any]:
    """Return the watchlist with live price fields (GET /api/watchlist shape).

    Price fields are ``None`` until the first tick for a ticker arrives.
    """
    entries: list[dict[str, Any]] = []
    for entry in db.list_watchlist():
        update = cache.get(entry.ticker)
        if update is None:
            entries.append(
                {
                    "ticker": entry.ticker,
                    "price": None,
                    "previous_price": None,
                    "change": None,
                    "change_percent": None,
                    "direction": None,
                }
            )
        else:
            entries.append(
                {
                    "ticker": entry.ticker,
                    "price": update.price,
                    "previous_price": update.previous_price,
                    "change": update.change,
                    "change_percent": update.change_percent,
                    "direction": update.direction,
                }
            )
    return {"watchlist": entries}


async def add_ticker(ticker: str, cache: PriceCache, app_state: Any) -> dict[str, Any]:
    """Validate + add a ticker to the watchlist and the tracked set.

    Returns the full watchlist. Idempotent — re-adding an existing ticker is a
    no-op on the DB but still ensures it is tracked. Raises
    ``HTTPException(400, "Invalid ticker")`` on a bad symbol.
    """
    ticker = normalize_ticker(ticker)
    db.add_watchlist_ticker(ticker)
    # Enter the tracked set; synthesizes a seed price for unknown symbols (sim).
    await app_state.ensure_tracked(ticker)
    logger.info("Added %s to watchlist", ticker)
    return build_watchlist(cache)


async def remove_ticker(ticker: str, cache: PriceCache, app_state: Any) -> dict[str, Any]:
    """Remove a ticker from the watchlist (idempotent).

    Pricing continues if an open position still needs the ticker; otherwise it
    is dropped from the tracked set and its cached price is removed
    (BUILD_DECISIONS §2). Returns the full watchlist.
    """
    ticker = normalize_ticker(ticker)
    db.remove_watchlist_ticker(ticker)

    still_needed = db.get_position(ticker) is not None
    await app_state.release_if_untracked(ticker, still_needed)
    logger.info("Removed %s from watchlist (still tracked=%s)", ticker, still_needed)
    return build_watchlist(cache)
