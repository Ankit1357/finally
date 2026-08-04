"""Tests for the portfolio_snapshots repository functions."""

from app.db import list_snapshots, record_snapshot


class TestSnapshots:
    def test_record_snapshot(self, db):
        snap = record_snapshot(10000.0)
        assert snap.total_value == 10000.0
        assert snap.recorded_at

    def test_list_ascending_by_time(self, db):
        record_snapshot(10000.0)
        record_snapshot(10100.0)
        record_snapshot(9900.0)
        values = [s.total_value for s in list_snapshots()]
        assert values == [10000.0, 10100.0, 9900.0]

    def test_list_empty(self, db):
        assert list_snapshots() == []

    def test_limit_returns_recent_in_ascending_order(self, db):
        for v in (100.0, 200.0, 300.0, 400.0):
            record_snapshot(v)
        # Most recent 2, still ascending by time.
        values = [s.total_value for s in list_snapshots(limit=2)]
        assert values == [300.0, 400.0]
