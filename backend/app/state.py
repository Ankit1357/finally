"""Shared runtime state for the FinAlly backend.

A single ``AppState`` instance is created in the FastAPI lifespan and holds the
process-wide singletons that services need: the live ``PriceCache`` and the
``MarketDataSource`` driving it. Routers reach it through
``app.state.app_state`` (set in ``main.py``) so services never rely on globals.

The market source and cache also define the *tracked ticker set* — the union of
the watchlist and every ticker with an open position (BUILD_DECISIONS §1). This
module owns the helper that keeps that set in sync when tickers are added or
removed.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from app.market import MarketDataSource, PriceCache

logger = logging.getLogger(__name__)


@dataclass
class AppState:
    """Process-wide runtime singletons, created once in the lifespan."""

    price_cache: PriceCache
    market_source: MarketDataSource

    async def ensure_tracked(self, ticker: str) -> None:
        """Ensure the market source is producing prices for ``ticker``.

        Idempotent — safe to call for a ticker already tracked. Used whenever a
        ticker enters the tracked set (added to the watchlist or first bought).
        """
        if ticker not in self.market_source.get_tickers():
            await self.market_source.add_ticker(ticker)
            logger.info("Now tracking %s", ticker)

    async def release_if_untracked(self, ticker: str, still_needed: bool) -> None:
        """Stop tracking ``ticker`` unless it is still needed.

        ``still_needed`` should be True when the ticker remains in the watchlist
        or has an open position. When False, the ticker is dropped from the
        market source and its cached price is removed.
        """
        if not still_needed and ticker in self.market_source.get_tickers():
            await self.market_source.remove_ticker(ticker)
            logger.info("Stopped tracking %s", ticker)
