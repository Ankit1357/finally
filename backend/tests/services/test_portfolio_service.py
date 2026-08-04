"""Trade-execution and valuation tests for portfolio_service."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from app import db
from app.services import portfolio_service


async def test_buy_decrements_cash_and_creates_position(fresh_db, cache, app_state):
    result = await portfolio_service.execute_trade("AAPL", 5, "buy", cache, app_state)

    assert result["trade"]["ticker"] == "AAPL"
    assert result["trade"]["price"] == 100.0
    # 10000 - 5*100 = 9500
    assert db.get_cash_balance() == pytest.approx(9500.0)
    pos = db.get_position("AAPL")
    assert pos is not None
    assert pos.quantity == pytest.approx(5.0)
    assert pos.avg_cost == pytest.approx(100.0)


async def test_buy_uses_weighted_average_cost(fresh_db, cache, app_state):
    await portfolio_service.execute_trade("AAPL", 5, "buy", cache, app_state)  # @100
    cache.update("AAPL", 200.0)
    await portfolio_service.execute_trade("AAPL", 5, "buy", cache, app_state)  # @200

    pos = db.get_position("AAPL")
    # (5*100 + 5*200) / 10 = 150
    assert pos.avg_cost == pytest.approx(150.0)
    assert pos.quantity == pytest.approx(10.0)


async def test_buy_insufficient_cash_rejected(fresh_db, cache, app_state):
    with pytest.raises(HTTPException) as exc:
        await portfolio_service.execute_trade("NVDA", 1000, "buy", cache, app_state)  # @500
    assert exc.value.status_code == 400
    assert "Insufficient cash" in exc.value.detail
    # Nothing persisted.
    assert db.get_cash_balance() == pytest.approx(10000.0)
    assert db.get_position("NVDA") is None


async def test_sell_reduces_quantity_and_keeps_avg_cost(fresh_db, cache, app_state):
    await portfolio_service.execute_trade("AAPL", 10, "buy", cache, app_state)  # @100
    cache.update("AAPL", 150.0)
    await portfolio_service.execute_trade("AAPL", 4, "sell", cache, app_state)  # @150

    pos = db.get_position("AAPL")
    assert pos.quantity == pytest.approx(6.0)
    assert pos.avg_cost == pytest.approx(100.0)  # unchanged on sell
    # cash: 10000 - 1000 (buy) + 600 (sell) = 9600
    assert db.get_cash_balance() == pytest.approx(9600.0)


async def test_sell_to_zero_deletes_position(fresh_db, cache, app_state):
    await portfolio_service.execute_trade("AAPL", 5, "buy", cache, app_state)
    await portfolio_service.execute_trade("AAPL", 5, "sell", cache, app_state)

    assert db.get_position("AAPL") is None
    assert db.list_positions() == []


async def test_oversell_rejected(fresh_db, cache, app_state):
    await portfolio_service.execute_trade("AAPL", 3, "buy", cache, app_state)
    with pytest.raises(HTTPException) as exc:
        await portfolio_service.execute_trade("AAPL", 10, "sell", cache, app_state)
    assert exc.value.status_code == 400
    assert "Insufficient shares" in exc.value.detail
    # Position unchanged.
    assert db.get_position("AAPL").quantity == pytest.approx(3.0)


async def test_sell_with_no_position_rejected(fresh_db, cache, app_state):
    with pytest.raises(HTTPException) as exc:
        await portfolio_service.execute_trade("AAPL", 1, "sell", cache, app_state)
    assert exc.value.status_code == 400


async def test_invalid_ticker_rejected(fresh_db, cache, app_state):
    with pytest.raises(HTTPException) as exc:
        await portfolio_service.execute_trade("toolong", 1, "buy", cache, app_state)
    assert exc.value.status_code == 400
    assert exc.value.detail == "Invalid ticker"


async def test_invalid_side_rejected(fresh_db, cache, app_state):
    with pytest.raises(HTTPException) as exc:
        await portfolio_service.execute_trade("AAPL", 1, "hold", cache, app_state)
    assert exc.value.status_code == 400


async def test_nonpositive_quantity_rejected(fresh_db, cache, app_state):
    for qty in (0, -5):
        with pytest.raises(HTTPException) as exc:
            await portfolio_service.execute_trade("AAPL", qty, "buy", cache, app_state)
        assert exc.value.status_code == 400


async def test_trade_at_unpriced_ticker_rejected(fresh_db, cache, app_state):
    # GOOGL has no cached price and the fake source won't synthesize because we
    # bypass ensure_tracked by passing app_state=None.
    with pytest.raises(HTTPException) as exc:
        await portfolio_service.execute_trade("GOOGL", 1, "buy", cache, app_state=None)
    assert exc.value.status_code == 400
    assert "No price" in exc.value.detail


async def test_buy_new_ticker_gets_tracked_and_priced(fresh_db, cache, app_state):
    # ZZ isn't in the cache; ensure_tracked (via fake source) synthesizes a seed.
    result = await portfolio_service.execute_trade("ZZ", 1, "buy", cache, app_state)
    assert "ZZ" in app_state.market_source.added
    assert result["trade"]["ticker"] == "ZZ"
    assert db.get_position("ZZ") is not None


async def test_build_portfolio_valuation_and_pnl(fresh_db, cache, app_state):
    await portfolio_service.execute_trade("AAPL", 10, "buy", cache, app_state)  # @100
    cache.update("AAPL", 120.0)

    p = portfolio_service.build_portfolio(cache)
    assert p["cash_balance"] == pytest.approx(9000.0)
    assert p["positions_value"] == pytest.approx(1200.0)
    assert p["total_value"] == pytest.approx(10200.0)
    assert p["unrealized_pnl"] == pytest.approx(200.0)
    pos = p["positions"][0]
    assert pos["current_price"] == pytest.approx(120.0)
    assert pos["market_value"] == pytest.approx(1200.0)
    assert pos["unrealized_pnl"] == pytest.approx(200.0)
    assert pos["unrealized_pnl_percent"] == pytest.approx(20.0)


async def test_trade_records_snapshot(fresh_db, cache, app_state):
    assert db.list_snapshots() == []
    await portfolio_service.execute_trade("AAPL", 1, "buy", cache, app_state)
    snaps = db.list_snapshots()
    assert len(snaps) == 1
    assert snaps[0].total_value == pytest.approx(10000.0)  # value unchanged at fill price


async def test_history_ascending(fresh_db, cache, app_state):
    await portfolio_service.execute_trade("AAPL", 1, "buy", cache, app_state)
    await portfolio_service.execute_trade("AAPL", 1, "buy", cache, app_state)
    hist = portfolio_service.get_history()
    assert len(hist["snapshots"]) == 2
    times = [s["recorded_at"] for s in hist["snapshots"]]
    assert times == sorted(times)
