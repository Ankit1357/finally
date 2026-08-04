"""Fixtures for the database tests.

Every test runs against a fresh, seeded SQLite file in a temp directory. We point
``FINALLY_DB_PATH`` at the temp file via monkeypatch so ``resolve_db_path`` picks
it up, then run ``init_db`` to create the schema and seed defaults.
"""

import pytest

from app.db import init_db


@pytest.fixture
def db(tmp_path, monkeypatch):
    """A fresh, initialized database at a temp path.

    Yields the Path to the SQLite file. The env var is set before init so all
    ``get_connection`` calls in the repository functions target this file.
    """
    db_path = tmp_path / "finally.db"
    monkeypatch.setenv("FINALLY_DB_PATH", str(db_path))
    init_db()
    return db_path


@pytest.fixture
def empty_db(tmp_path, monkeypatch):
    """A temp DB path with the env var set but NOT initialized (no schema yet)."""
    db_path = tmp_path / "finally.db"
    monkeypatch.setenv("FINALLY_DB_PATH", str(db_path))
    return db_path
