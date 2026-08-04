"""Tests for the trades repository functions."""

from app.db import list_trades, record_trade


class TestTrades:
    def test_record_trade_returns_row(self, db):
        trade = record_trade("AAPL", "buy", 5, 195.2)
        assert trade.ticker == "AAPL"
        assert trade.side == "buy"
        assert trade.quantity == 5
        assert trade.price == 195.2
        assert trade.id
        assert trade.executed_at

    def test_trades_are_append_only(self, db):
        record_trade("AAPL", "buy", 5, 195.2)
        record_trade("AAPL", "sell", 2, 200.0)
        trades = list_trades()
        assert len(trades) == 2

    def test_list_trades_most_recent_first(self, db):
        record_trade("AAPL", "buy", 5, 195.2)
        record_trade("TSLA", "buy", 1, 250.0)
        trades = list_trades()
        # Most recent (TSLA) first.
        assert trades[0].ticker == "TSLA"

    def test_list_trades_respects_limit(self, db):
        for _ in range(5):
            record_trade("AAPL", "buy", 1, 100.0)
        assert len(list_trades(limit=3)) == 3

    def test_fractional_quantity(self, db):
        trade = record_trade("NVDA", "buy", 0.25, 800.0)
        assert trade.quantity == 0.25
