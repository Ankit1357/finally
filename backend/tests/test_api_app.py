"""End-to-end API tests through the FastAPI app (routing, lifespan, contracts)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A TestClient over the real app with an isolated DB and no static dir."""
    monkeypatch.setenv("FINALLY_DB_PATH", str(tmp_path / "finally_api.db"))
    monkeypatch.setenv("FINALLY_STATIC_DIR", str(tmp_path / "no_static"))

    # Import after env is set so module-level STATIC_DIR/db path resolve correctly.
    import importlib

    from app import db, main

    importlib.reload(db.connection)
    importlib.reload(db.repositories)
    importlib.reload(db)
    importlib.reload(main)

    with TestClient(main.app) as c:
        yield c


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_portfolio_initial_state(client):
    r = client.get("/api/portfolio")
    assert r.status_code == 200
    body = r.json()
    assert body["cash_balance"] == 10000.0
    assert body["positions"] == []
    assert body["total_value"] == 10000.0


def test_watchlist_seeded(client):
    r = client.get("/api/watchlist")
    assert r.status_code == 200
    tickers = [w["ticker"] for w in r.json()["watchlist"]]
    assert len(tickers) == 10
    assert "AAPL" in tickers


def test_trade_roundtrip(client):
    r = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 2, "side": "buy"})
    assert r.status_code == 200
    body = r.json()
    assert body["trade"]["side"] == "buy"
    assert body["portfolio"]["cash_balance"] < 10000.0
    # Sell it all back.
    r = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 2, "side": "sell"})
    assert r.status_code == 200
    assert r.json()["portfolio"]["positions"] == []


def test_trade_validation_returns_400(client):
    r = client.post(
        "/api/portfolio/trade", json={"ticker": "NVDA", "quantity": 99999, "side": "buy"}
    )
    assert r.status_code == 400
    assert "detail" in r.json()


def test_add_and_remove_watchlist(client):
    r = client.post("/api/watchlist", json={"ticker": "pypl"})
    assert r.status_code == 200
    assert "PYPL" in [w["ticker"] for w in r.json()["watchlist"]]

    r = client.delete("/api/watchlist/PYPL")
    assert r.status_code == 200
    assert "PYPL" not in [w["ticker"] for w in r.json()["watchlist"]]
    # Idempotent second delete.
    assert client.delete("/api/watchlist/PYPL").status_code == 200


def test_add_invalid_watchlist_ticker_400(client):
    r = client.post("/api/watchlist", json={"ticker": "toolong"})
    assert r.status_code == 400
    assert r.json()["detail"] == "Invalid ticker"


def test_unknown_api_path_is_404_not_spa(client):
    # /api/* must never fall through to the SPA catch-all.
    r = client.get("/api/does-not-exist")
    assert r.status_code == 404


@pytest.fixture
def static_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A TestClient over the app with a real static export dir present.

    Mirrors the Docker/production layout where the Next.js export exists, which
    registers the SPA catch-all route. Regression guard: that route once crashed
    the app at import (FastAPIError) because its FileResponse | JSONResponse
    return annotation was treated as a response model.
    """
    static_dir = tmp_path / "static"
    static_dir.mkdir()
    (static_dir / "index.html").write_text("<title>FinAlly</title>", encoding="utf-8")

    monkeypatch.setenv("FINALLY_DB_PATH", str(tmp_path / "finally_static.db"))
    monkeypatch.setenv("FINALLY_STATIC_DIR", str(static_dir))

    import importlib

    from app import db, main

    importlib.reload(db.connection)
    importlib.reload(db.repositories)
    importlib.reload(db)
    importlib.reload(main)

    with TestClient(main.app) as c:
        yield c


def test_spa_fallback_serves_index(static_client):
    # A non-API path falls through to the SPA catch-all and gets index.html.
    r = static_client.get("/some/client/route")
    assert r.status_code == 200
    assert "FinAlly" in r.text


def test_spa_does_not_shadow_api(static_client):
    # Even with the static mount active, /api/* must still 404 (not serve index).
    r = static_client.get("/api/does-not-exist")
    assert r.status_code == 404
    assert "FinAlly" not in r.text
