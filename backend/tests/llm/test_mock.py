"""Tests for the deterministic offline mock LLM (LLM_MOCK=true).

The E2E chat test depends on these intents parsing the same way every run with no
network access.
"""

from __future__ import annotations

import os
from unittest import mock as umock

from app.llm.client import generate_chat_response
from app.llm.mock import mock_response


def test_buy_intent():
    r = mock_response("buy 10 AAPL")
    assert len(r.trades) == 1
    t = r.trades[0]
    assert (t.side, t.quantity, t.ticker) == ("buy", 10.0, "AAPL")
    assert r.watchlist_changes == []
    assert "AAPL" in r.message


def test_sell_intent_case_insensitive():
    r = mock_response("SELL 5 tsla")
    assert (r.trades[0].side, r.trades[0].quantity, r.trades[0].ticker) == (
        "sell",
        5.0,
        "TSLA",
    )


def test_fractional_quantity_and_shares_of_phrasing():
    r = mock_response("buy 2.5 shares of NVDA")
    assert (r.trades[0].quantity, r.trades[0].ticker) == (2.5, "NVDA")


def test_company_name_alias():
    r = mock_response("buy 3 apple")
    assert r.trades[0].ticker == "AAPL"


def test_add_watchlist_intent():
    r = mock_response("add PYPL to watchlist")
    assert r.trades == []
    assert (r.watchlist_changes[0].action, r.watchlist_changes[0].ticker) == (
        "add",
        "PYPL",
    )


def test_remove_watchlist_intent():
    r = mock_response("remove NFLX")
    assert (r.watchlist_changes[0].action, r.watchlist_changes[0].ticker) == (
        "remove",
        "NFLX",
    )


def test_no_intent_gives_actionless_reply():
    r = mock_response("what does my portfolio look like?")
    assert r.trades == []
    assert r.watchlist_changes == []
    assert r.message  # non-empty canned reply


def test_empty_message_greeting():
    r = mock_response("")
    assert r.trades == []
    assert r.watchlist_changes == []
    assert "FinAlly" in r.message


def test_deterministic_repeatable():
    a = mock_response("buy 10 AAPL")
    b = mock_response("buy 10 AAPL")
    assert a.model_dump() == b.model_dump()


def test_generate_chat_response_uses_mock_when_enabled():
    """With LLM_MOCK=true, generate_chat_response must not touch the network."""
    with umock.patch.dict(os.environ, {"LLM_MOCK": "true"}):
        r = generate_chat_response(
            [{"role": "user", "content": "buy 4 MSFT"}]
        )
    assert (r.trades[0].side, r.trades[0].quantity, r.trades[0].ticker) == (
        "buy",
        4.0,
        "MSFT",
    )
