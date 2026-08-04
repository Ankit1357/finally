"""FinAlly FastAPI application entrypoint.

Wires together:
  * lifespan startup — lazy DB init/seed, PriceCache + market source, and a 30s
    background task recording portfolio snapshots;
  * the SSE price stream (from ``app.market``);
  * the REST routers under ``/api`` (health, portfolio, watchlist, and chat when
    the LLM subsystem is present);
  * static serving of the Next.js export at ``/`` with SPA fallback, never
    shadowing ``/api/*``.

Run locally with::

    cd backend && uv run uvicorn app.main:app
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from starlette.requests import Request

from app import db
from app.api import health, portfolio, watchlist
from app.market import PriceCache, create_market_data_source, create_stream_router
from app.services import portfolio_service
from app.state import AppState

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Directory holding the built Next.js static export. Overridable for tests/dev.
STATIC_DIR = Path(os.environ.get("FINALLY_STATIC_DIR", Path(__file__).resolve().parent / "static"))

# Portfolio snapshot cadence (PLAN.md §7 / BUILD_DECISIONS).
SNAPSHOT_INTERVAL_SECONDS = 30.0


async def _snapshot_loop(app_state: AppState) -> None:
    """Record a portfolio-value snapshot every 30 seconds until cancelled."""
    while True:
        try:
            await asyncio.sleep(SNAPSHOT_INTERVAL_SECONDS)
            total = portfolio_service.compute_total_value(app_state.price_cache)
            db.record_snapshot(total)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Snapshot task iteration failed")


def _initial_tracked_tickers() -> list[str]:
    """Union of watchlist + open-position tickers to seed the market source."""
    tickers = set(db.list_watchlist_tickers())
    tickers.update(p.ticker for p in db.list_positions())
    return sorted(tickers)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """App startup/shutdown: DB init, market source, snapshot task."""
    # 1. Lazy DB init + seed (idempotent).
    db.init_db()

    # 2. Market source over the shared price cache, subscribed to
    #    union(watchlist, positions).
    price_cache: PriceCache = app.state.price_cache
    market_source = create_market_data_source(price_cache)
    await market_source.start(_initial_tracked_tickers())

    app_state = AppState(price_cache=price_cache, market_source=market_source)
    app.state.app_state = app_state

    # 3. Background portfolio-snapshot task.
    snapshot_task = asyncio.create_task(_snapshot_loop(app_state), name="snapshot-loop")

    logger.info("FinAlly backend ready")
    try:
        yield
    finally:
        snapshot_task.cancel()
        try:
            await snapshot_task
        except asyncio.CancelledError:
            pass
        await market_source.stop()
        logger.info("FinAlly backend stopped")


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    app = FastAPI(title="FinAlly", version="0.1.0", lifespan=lifespan)

    # The PriceCache is created up front (not in the lifespan) so the SSE stream
    # router — which binds a cache at construction — shares the same instance the
    # lifespan hands to the market source.
    app.state.price_cache = PriceCache()

    # --- API routers (all prefixed /api) ---
    app.include_router(health.router)
    app.include_router(portfolio.router)
    app.include_router(watchlist.router)

    # SSE price stream — router already carries the /api/stream prefix.
    app.include_router(create_stream_router(app.state.price_cache))

    # Chat router is owned by the LLM engineer; include it if present so the app
    # still boots before that module lands.
    try:
        from app.api.chat import router as chat_router

        app.include_router(chat_router)
        logger.info("Chat router mounted")
    except ImportError:
        logger.info("Chat router not present yet; /api/chat unavailable")

    _mount_static(app)
    return app


def _mount_static(app: FastAPI) -> None:
    """Serve the Next.js static export with SPA fallback, never over /api/*."""
    if not STATIC_DIR.is_dir():
        logger.warning("Static dir %s not found; skipping static mount", STATIC_DIR)
        return

    index_file = STATIC_DIR / "index.html"

    @app.get("/{full_path:path}", include_in_schema=False, response_model=None)
    async def spa_fallback(full_path: str, request: Request) -> FileResponse | JSONResponse:
        """Serve a static file if it exists, else fall back to index.html.

        ``/api/*`` is handled by the API routers registered above; this catch-all
        only runs for unmatched paths, so it never shadows the API. As a
        defensive measure we still 404 anything under ``api/``.
        """
        if full_path.startswith("api/") or full_path.startswith("api"):
            return JSONResponse({"detail": "Not Found"}, status_code=404)

        candidate = (STATIC_DIR / full_path).resolve()
        # Prevent path traversal outside the static dir.
        if STATIC_DIR.resolve() in candidate.parents and candidate.is_file():
            return FileResponse(candidate)

        if index_file.is_file():
            return FileResponse(index_file)
        return JSONResponse({"detail": "Not Found"}, status_code=404)

    logger.info("Serving static export from %s", STATIC_DIR)


app = create_app()
