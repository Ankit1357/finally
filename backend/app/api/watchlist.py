"""Watchlist REST endpoints (BUILD_DECISIONS API contract)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import get_app_state
from app.services import watchlist_service
from app.state import AppState

router = APIRouter(prefix="/api/watchlist", tags=["watchlist"])


class AddTickerRequest(BaseModel):
    """Body for POST /api/watchlist."""

    ticker: str


@router.get("")
async def get_watchlist(state: AppState = Depends(get_app_state)) -> dict[str, Any]:
    """Current watchlist tickers with their latest prices from the cache."""
    return watchlist_service.build_watchlist(state.price_cache)


@router.post("")
async def add_ticker(
    body: AddTickerRequest,
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    """Add a ticker to the watchlist. Returns the full updated watchlist."""
    return await watchlist_service.add_ticker(body.ticker, state.price_cache, state)


@router.delete("/{ticker}")
async def remove_ticker(
    ticker: str,
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    """Remove a ticker from the watchlist (idempotent). Returns the full list."""
    return await watchlist_service.remove_ticker(ticker, state.price_cache, state)
