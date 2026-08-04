"""Tests for the watchlist repository functions."""

from app.db import (
    add_watchlist_ticker,
    is_watched,
    list_watchlist,
    list_watchlist_tickers,
    remove_watchlist_ticker,
)


class TestWatchlist:
    def test_add_new_ticker(self, db):
        entry = add_watchlist_ticker("PYPL")
        assert entry.ticker == "PYPL"
        assert entry.user_id == "default"
        assert "PYPL" in list_watchlist_tickers()

    def test_add_is_idempotent(self, db):
        first = add_watchlist_ticker("PYPL")
        second = add_watchlist_ticker("PYPL")
        # Same row returned, no duplicate.
        assert first.id == second.id
        assert list_watchlist_tickers().count("PYPL") == 1

    def test_remove_ticker(self, db):
        assert remove_watchlist_ticker("AAPL") is True
        assert "AAPL" not in list_watchlist_tickers()

    def test_remove_missing_is_false(self, db):
        assert remove_watchlist_ticker("ZZZZ") is False

    def test_is_watched(self, db):
        assert is_watched("AAPL") is True
        assert is_watched("PYPL") is False

    def test_order_is_added_at_ascending(self, db):
        add_watchlist_ticker("PYPL")
        entries = list_watchlist()
        # Newly added ticker comes last (oldest-first ordering).
        assert entries[-1].ticker == "PYPL"
