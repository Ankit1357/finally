"""Tests for the atomic commit_trade transaction helper."""

import pytest

from app.db import (
    commit_trade,
    get_cash_balance,
    get_position,
    list_snapshots,
    list_trades,
    upsert_position,
)


class TestCommitTrade:
    def test_buy_updates_all_tables_atomically(self, db):
        trade = commit_trade(
            ticker="AAPL",
            side="buy",
            quantity=5,
            price=190.0,
            new_cash_balance=10000.0 - 5 * 190.0,
            new_position_quantity=5,
            new_position_avg_cost=190.0,
            snapshot_total_value=10000.0,
        )
        assert trade.ticker == "AAPL"
        assert get_cash_balance() == 10000.0 - 5 * 190.0
        pos = get_position("AAPL")
        assert pos is not None and pos.quantity == 5 and pos.avg_cost == 190.0
        assert len(list_trades()) == 1
        assert [s.total_value for s in list_snapshots()] == [10000.0]

    def test_sell_to_zero_deletes_position(self, db):
        upsert_position("AAPL", quantity=5, avg_cost=190.0)
        commit_trade(
            ticker="AAPL",
            side="sell",
            quantity=5,
            price=200.0,
            new_cash_balance=10000.0 + 5 * 200.0,
            new_position_quantity=0.0,
            new_position_avg_cost=190.0,
            snapshot_total_value=11000.0,
        )
        assert get_position("AAPL") is None
        assert get_cash_balance() == 10000.0 + 5 * 200.0

    def test_partial_sell_keeps_position(self, db):
        upsert_position("AAPL", quantity=5, avg_cost=190.0)
        commit_trade(
            ticker="AAPL",
            side="sell",
            quantity=2,
            price=200.0,
            new_cash_balance=10400.0,
            new_position_quantity=3,
            new_position_avg_cost=190.0,
        )
        pos = get_position("AAPL")
        assert pos is not None and pos.quantity == 3

    def test_snapshot_optional(self, db):
        commit_trade(
            ticker="AAPL",
            side="buy",
            quantity=1,
            price=190.0,
            new_cash_balance=9810.0,
            new_position_quantity=1,
            new_position_avg_cost=190.0,
            snapshot_total_value=None,
        )
        assert list_snapshots() == []

    def test_rollback_leaves_no_partial_writes(self, db, monkeypatch):
        # Force the trades INSERT to fail after the cash UPDATE has run, and
        # confirm nothing was persisted (cash unchanged, no position, no trade).
        import app.db.transactions as tx

        original = tx.get_connection

        class FailingConn:
            def __init__(self, real):
                self._real = real
                self._calls = 0

            def execute(self, sql, params=()):
                # Let the UPDATE + position write through, blow up on trades.
                if sql.strip().startswith("INSERT INTO trades"):
                    raise RuntimeError("boom")
                return self._real.execute(sql, params)

            def commit(self):
                self._real.commit()

            def rollback(self):
                self._real.rollback()

            def close(self):
                self._real.close()

        def fake_get_connection():
            return FailingConn(original())

        monkeypatch.setattr(tx, "get_connection", fake_get_connection)

        with pytest.raises(RuntimeError):
            commit_trade(
                ticker="AAPL",
                side="buy",
                quantity=5,
                price=190.0,
                new_cash_balance=1.0,
                new_position_quantity=5,
                new_position_avg_cost=190.0,
            )

        # Everything rolled back.
        assert get_cash_balance() == 10000.0
        assert get_position("AAPL") is None
        assert list_trades() == []
