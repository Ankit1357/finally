"""Portfolio REST endpoints (BUILD_DECISIONS API contract)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import get_app_state
from app.services import portfolio_service
from app.state import AppState

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


class TradeRequest(BaseModel):
    """Body for POST /api/portfolio/trade.

    Field-level validation (positive quantity, valid side/ticker) is enforced in
    the service so failures surface as 400 with a plain ``detail`` string, per
    the BUILD_DECISIONS contract.
    """

    ticker: str
    quantity: float
    side: str  # "buy" or "sell"


@router.get("")
async def get_portfolio(state: AppState = Depends(get_app_state)) -> dict[str, Any]:
    """Current positions, cash, total value, and unrealized P&L."""
    return portfolio_service.build_portfolio(state.price_cache)


@router.post("/trade")
async def post_trade(
    body: TradeRequest,
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    """Execute a market order. Returns the executed trade + updated portfolio."""
    return await portfolio_service.execute_trade(
        ticker=body.ticker,
        quantity=body.quantity,
        side=body.side,
        cache=state.price_cache,
        app_state=state,
    )


@router.get("/history")
async def get_portfolio_history() -> dict[str, Any]:
    """Portfolio value snapshots over time (ascending) for the P&L chart."""
    return portfolio_service.get_history()
