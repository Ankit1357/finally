"""Integration tests for ChatService in mock mode.

These exercise the real portfolio/watchlist services and DB (via fixtures), so
they confirm the chat flow *reuses* those services to execute trades and
watchlist changes, persists both turns, and returns the contract response shape.
"""

from __future__ import annotations

import json

import pytest

from app.llm import ChatService


@pytest.fixture
def service(fresh_db, app_state):
    return ChatService(app_state)


async def test_buy_executes_and_updates_portfolio(service, fresh_db):
    starting_cash = fresh_db.get_cash_balance()
    resp = await service.handle_message("buy 10 AAPL")  # AAPL primed at $100

    assert resp["trades"][0]["status"] == "executed"
    assert resp["trades"][0]["price"] == 100.0
    # Cash actually decreased through the real portfolio service.
    assert resp["portfolio"]["cash_balance"] == pytest.approx(starting_cash - 1000.0)
    assert fresh_db.get_cash_balance() == pytest.approx(starting_cash - 1000.0)
    # Position was created via the DB.
    pos = fresh_db.get_position("AAPL")
    assert pos is not None and pos.quantity == 10


async def test_response_shape_matches_contract(service):
    resp = await service.handle_message("buy 1 AAPL")
    assert set(resp) == {"message", "trades", "watchlist_changes", "portfolio"}
    assert set(resp["portfolio"]) >= {
        "cash_balance",
        "total_value",
        "positions_value",
        "unrealized_pnl",
        "positions",
    }


async def test_insufficient_cash_marks_failed_not_raise(service):
    # 100000 shares of AAPL @ $100 = $10M, far over the $10k balance.
    resp = await service.handle_message("buy 100000 AAPL")
    assert resp["trades"][0]["status"] == "failed"
    assert "error" in resp["trades"][0]
    assert "cash" in resp["trades"][0]["error"].lower()


async def test_sell_more_than_held_fails(service):
    resp = await service.handle_message("sell 5 AAPL")  # nothing held
    assert resp["trades"][0]["status"] == "failed"
    assert "shares" in resp["trades"][0]["error"].lower()


async def test_add_watchlist_applies(service, fresh_db):
    resp = await service.handle_message("add PYPL")
    assert resp["watchlist_changes"][0] == {
        "ticker": "PYPL",
        "action": "add",
        "status": "applied",
    }
    assert "PYPL" in fresh_db.list_watchlist_tickers()


async def test_remove_watchlist_applies(service, fresh_db):
    assert "NFLX" in fresh_db.list_watchlist_tickers()
    resp = await service.handle_message("remove NFLX")
    assert resp["watchlist_changes"][0]["status"] == "applied"
    assert "NFLX" not in fresh_db.list_watchlist_tickers()


async def test_actionless_message_persists_but_does_nothing(service, fresh_db):
    resp = await service.handle_message("how is my portfolio doing?")
    assert resp["trades"] == []
    assert resp["watchlist_changes"] == []
    # Both turns recorded.
    history = fresh_db.list_recent_chat_messages(limit=20)
    assert [m.role for m in history[-2:]] == ["user", "assistant"]


async def test_turn_is_persisted_with_actions_json(service, fresh_db):
    await service.handle_message("buy 2 AAPL")
    history = fresh_db.list_recent_chat_messages(limit=20)
    user_turn, assistant_turn = history[-2], history[-1]

    assert user_turn.role == "user"
    assert user_turn.actions is None  # user turns never carry actions

    assert assistant_turn.role == "assistant"
    actions = json.loads(assistant_turn.actions)
    assert actions["trades"][0]["ticker"] == "AAPL"
    assert actions["trades"][0]["status"] == "executed"


async def test_history_is_loaded_into_context(service, fresh_db):
    # Prior turns exist; a later call should still succeed and see them.
    await service.handle_message("buy 1 AAPL")
    await service.handle_message("buy 1 AAPL")
    resp = await service.handle_message("how am I doing?")
    assert resp["message"]
    # 3 turns * 2 messages each recorded.
    assert len(fresh_db.list_recent_chat_messages(limit=20)) == 6
