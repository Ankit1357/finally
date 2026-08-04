"""Tests for the positions repository functions."""

from app.db import (
    delete_position,
    get_position,
    list_positions,
    upsert_position,
)


class TestPositions:
    def test_no_positions_initially(self, db):
        assert list_positions() == []
        assert get_position("AAPL") is None

    def test_upsert_creates_position(self, db):
        pos = upsert_position("AAPL", quantity=5, avg_cost=190.1)
        assert pos is not None
        assert pos.ticker == "AAPL"
        assert pos.quantity == 5
        assert pos.avg_cost == 190.1
        assert get_position("AAPL") == pos

    def test_upsert_updates_existing(self, db):
        upsert_position("AAPL", quantity=5, avg_cost=190.1)
        updated = upsert_position("AAPL", quantity=10, avg_cost=192.0)
        assert updated.quantity == 10
        assert updated.avg_cost == 192.0
        # Still a single row.
        assert len(list_positions()) == 1

    def test_upsert_to_zero_deletes_row(self, db):
        upsert_position("AAPL", quantity=5, avg_cost=190.1)
        result = upsert_position("AAPL", quantity=0.0, avg_cost=190.1)
        assert result is None
        assert get_position("AAPL") is None
        assert list_positions() == []

    def test_upsert_near_zero_deletes_row(self, db):
        upsert_position("AAPL", quantity=5, avg_cost=190.1)
        result = upsert_position("AAPL", quantity=1e-12, avg_cost=190.1)
        assert result is None
        assert get_position("AAPL") is None

    def test_fractional_quantity(self, db):
        pos = upsert_position("NVDA", quantity=2.5, avg_cost=800.0)
        assert pos.quantity == 2.5

    def test_delete_position(self, db):
        upsert_position("AAPL", quantity=5, avg_cost=190.1)
        assert delete_position("AAPL") is True
        assert delete_position("AAPL") is False

    def test_list_positions_sorted_by_ticker(self, db):
        upsert_position("TSLA", quantity=1, avg_cost=250.0)
        upsert_position("AAPL", quantity=1, avg_cost=190.0)
        tickers = [p.ticker for p in list_positions()]
        assert tickers == ["AAPL", "TSLA"]
