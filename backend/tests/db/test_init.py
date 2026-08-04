"""Tests for lazy init, seeding, and path resolution."""

import os

from app.db import (
    DEFAULT_CASH_BALANCE,
    DEFAULT_TICKERS,
    DEFAULT_USER_ID,
    get_user_profile,
    init_db,
    list_watchlist_tickers,
    resolve_db_path,
)


class TestInitAndSeed:
    def test_creates_file(self, db):
        assert db.exists()

    def test_seeds_user_profile(self, db):
        profile = get_user_profile()
        assert profile is not None
        assert profile.id == DEFAULT_USER_ID
        assert profile.cash_balance == DEFAULT_CASH_BALANCE
        assert profile.created_at

    def test_seeds_default_watchlist(self, db):
        tickers = list_watchlist_tickers()
        assert tickers == DEFAULT_TICKERS

    def test_init_is_idempotent(self, db):
        # Running init again must not duplicate seed data or error.
        init_db()
        init_db()
        assert list_watchlist_tickers() == DEFAULT_TICKERS
        assert get_user_profile().cash_balance == DEFAULT_CASH_BALANCE

    def test_seed_preserved_across_reinit(self, db, monkeypatch):
        # Mutate state, re-init, and confirm the seed step did not clobber it.
        from app.db import set_cash_balance

        set_cash_balance(500.0)
        init_db()
        assert get_user_profile().cash_balance == 500.0


class TestResolvePath:
    def test_env_var_wins(self, tmp_path, monkeypatch):
        target = tmp_path / "custom" / "mydb.db"
        monkeypatch.setenv("FINALLY_DB_PATH", str(target))
        resolved = resolve_db_path()
        assert resolved == target
        # Parent dir is created eagerly.
        assert resolved.parent.is_dir()

    def test_local_fallback_when_no_env(self, monkeypatch):
        monkeypatch.delenv("FINALLY_DB_PATH", raising=False)
        resolved = resolve_db_path()
        # Outside a container, falls back to backend/db/finally.db.
        assert resolved.name == "finally.db"
        assert not str(resolved).startswith(os.sep + "app")
