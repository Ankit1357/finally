"""Tests for the chat structured-output schema and the client's JSON repair."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.llm.client import _extract_json, _parse
from app.llm.schema import ChatResponse, TradeInstruction, WatchlistChange


def test_minimal_message_only():
    r = ChatResponse.model_validate_json('{"message": "hello"}')
    assert r.message == "hello"
    assert r.trades == []
    assert r.watchlist_changes == []


def test_full_response_parses():
    raw = (
        '{"message": "done", '
        '"trades": [{"ticker": "aapl", "side": "buy", "quantity": 10}], '
        '"watchlist_changes": [{"ticker": "pypl", "action": "add"}]}'
    )
    r = ChatResponse.model_validate_json(raw)
    assert r.trades[0].ticker == "AAPL"  # normalized to upper-case
    assert r.trades[0].side == "buy"
    assert r.trades[0].quantity == 10
    assert r.watchlist_changes[0].ticker == "PYPL"
    assert r.watchlist_changes[0].action == "add"


def test_ticker_is_uppercased_and_stripped():
    assert TradeInstruction(ticker=" tsla ", side="sell", quantity=1).ticker == "TSLA"
    assert WatchlistChange(ticker="nvda", action="remove").ticker == "NVDA"


def test_rejects_bad_side():
    with pytest.raises(ValidationError):
        TradeInstruction(ticker="AAPL", side="hold", quantity=1)


def test_rejects_nonpositive_quantity():
    with pytest.raises(ValidationError):
        TradeInstruction(ticker="AAPL", side="buy", quantity=0)


def test_rejects_bad_action():
    with pytest.raises(ValidationError):
        WatchlistChange(ticker="AAPL", action="star")


def test_extract_json_from_fenced_block():
    text = 'Sure!\n```json\n{"message": "hi"}\n```\nThanks'
    assert _extract_json(text) == '{"message": "hi"}'


def test_extract_json_from_prose():
    text = 'Here you go: {"message": "hi", "trades": []} — enjoy'
    assert '{"message": "hi", "trades": []}' == _extract_json(text)


def test_parse_repairs_loose_json():
    # Model wrapped JSON in prose; _parse should still recover it.
    r = _parse('Absolutely. {"message": "ok", "trades": []} Let me know!')
    assert r.message == "ok"


def test_parse_clean_json():
    r = _parse('{"message": "clean"}')
    assert r.message == "clean"
