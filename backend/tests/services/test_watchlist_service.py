"""Watchlist service tests: add/remove, tracked-set coupling, validation."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from app import db
from app.services import portfolio_service, watchlist_service


def test_build_watchlist_has_live_prices(fresh_db, cache, app_state):
    result = watchlist_service.build_watchlist(cache)
    tickers = {w["ticker"]: w for w in result["watchlist"]}
    assert tickers["AAPL"]["price"] == 100.0
    assert tickers["AAPL"]["direction"] in {"up", "down", "flat"}
    # A seeded ticker with no cache price yet has null fields.
    assert tickers["GOOGL"]["price"] is None


async def test_add_ticker_normalizes_and_tracks(fresh_db, cache, app_state):
    result = await watchlist_service.add_ticker("pypl", cache, app_state)
    tickers = [w["ticker"] for w in result["watchlist"]]
    assert "PYPL" in tickers
    assert "PYPL" in app_state.market_source.added
    assert db.is_watched("PYPL")


async def test_add_ticker_idempotent(fresh_db, cache, app_state):
    await watchlist_service.add_ticker("AAPL", cache, app_state)
    result = await watchlist_service.add_ticker("AAPL", cache, app_state)
    tickers = [w["ticker"] for w in result["watchlist"]]
    assert tickers.count("AAPL") == 1


async def test_add_invalid_ticker_rejected(fresh_db, cache, app_state):
    with pytest.raises(HTTPException) as exc:
        await watchlist_service.add_ticker("123", cache, app_state)
    assert exc.value.status_code == 400
    assert exc.value.detail == "Invalid ticker"


async def test_remove_ticker_untracks_when_no_position(fresh_db, cache, app_state):
    await watchlist_service.remove_ticker("AAPL", cache, app_state)
    assert not db.is_watched("AAPL")
    assert "AAPL" in app_state.market_source.removed


async def test_remove_ticker_keeps_pricing_with_open_position(fresh_db, cache, app_state):
    # Buy AAPL, then remove it from the watchlist; pricing must continue.
    await portfolio_service.execute_trade("AAPL", 1, "buy", cache, app_state)
    await watchlist_service.remove_ticker("AAPL", cache, app_state)

    assert not db.is_watched("AAPL")
    # Still tracked because a position keeps it alive → not removed from source.
    assert "AAPL" not in app_state.market_source.removed
    assert cache.get_price("AAPL") is not None


async def test_remove_ticker_idempotent(fresh_db, cache, app_state):
    await watchlist_service.remove_ticker("AAPL", cache, app_state)
    # Removing again is a no-op, no error.
    result = await watchlist_service.remove_ticker("AAPL", cache, app_state)
    assert "AAPL" not in [w["ticker"] for w in result["watchlist"]]
