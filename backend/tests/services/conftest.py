"""Fixtures for service-layer tests: an isolated DB and a primed price cache."""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest

from app.market import PriceCache
from app.state import AppState


@pytest.fixture
def fresh_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Point the DB at a temp file, reset connection module state, init + seed.

    Each test gets a clean, seeded database (default user + 10 watchlist tickers).
    """
    db_file = tmp_path / "finally_test.db"
    monkeypatch.setenv("FINALLY_DB_PATH", str(db_file))

    # Re-import to pick up the env var in resolve_db_path (it's read per-call, so
    # a fresh import isn't strictly required, but keeps the module state clean).
    from app import db

    importlib.reload(db.connection)
    importlib.reload(db.repositories)
    importlib.reload(db)

    db.init_db()
    return db


@pytest.fixture
def cache() -> PriceCache:
    """A price cache primed with a few known prices."""
    c = PriceCache()
    c.update("AAPL", 100.0)
    c.update("NVDA", 500.0)
    c.update("TSLA", 250.0)
    return c


class _FakeSource:
    """Minimal MarketDataSource stand-in that records add/remove calls.

    Seeds a synthetic price into the cache for unknown tickers on add, mirroring
    the simulator's behavior, so trade/watchlist tests don't need the real GBM
    background task.
    """

    def __init__(self, cache: PriceCache) -> None:
        self._cache = cache
        self._tickers: list[str] = list(cache.get_all().keys())
        self.added: list[str] = []
        self.removed: list[str] = []

    def get_tickers(self) -> list[str]:
        return list(self._tickers)

    async def add_ticker(self, ticker: str) -> None:
        self.added.append(ticker)
        if ticker not in self._tickers:
            self._tickers.append(ticker)
        if self._cache.get(ticker) is None:
            self._cache.update(ticker, 123.45)  # synthesized seed

    async def remove_ticker(self, ticker: str) -> None:
        self.removed.append(ticker)
        if ticker in self._tickers:
            self._tickers.remove(ticker)
        self._cache.remove(ticker)


@pytest.fixture
def app_state(cache: PriceCache) -> AppState:
    """An AppState backed by the fake market source over the primed cache."""
    return AppState(price_cache=cache, market_source=_FakeSource(cache))
