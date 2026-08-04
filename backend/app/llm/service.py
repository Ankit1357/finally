"""Chat orchestration: context -> LLM -> auto-execute -> persist -> respond.

``ChatService.handle_message`` implements the full turn described in PLAN.md §9
and returns the ``POST /api/chat`` response shape from BUILD_DECISIONS:

    {"message", "trades"[...status], "watchlist_changes"[...status], "portfolio"}

It reuses the backend's portfolio/watchlist services for all execution — no trade
or valuation logic is duplicated here. Trades and watchlist changes are executed
in the order the model listed them; each carries a per-action ``status`` so the
frontend can render inline confirmations. Failures never abort the turn: the
error string is attached so the assistant can explain what happened.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import HTTPException

from app import db
from app.services import portfolio_service, watchlist_service
from app.state import AppState

from .client import generate_chat_response
from .prompts import build_messages
from .schema import ChatResponse, TradeInstruction, WatchlistChange

logger = logging.getLogger(__name__)

HISTORY_LIMIT = 20  # BUILD_DECISIONS #9: last 20 messages (10 turns), oldest-first.


class ChatService:
    """Stateless orchestrator bound to the process-wide :class:`AppState`."""

    def __init__(self, app_state: AppState) -> None:
        self._state = app_state

    @property
    def _cache(self):
        return self._state.price_cache

    async def handle_message(self, user_message: str) -> dict[str, Any]:
        """Process one user turn end-to-end and return the /api/chat response dict."""
        # 1. Build prompt context from live portfolio + watchlist + recent history.
        portfolio = portfolio_service.build_portfolio(self._cache)
        watchlist = watchlist_service.build_watchlist(self._cache)["watchlist"]
        history = self._load_history()
        messages = build_messages(user_message, portfolio, watchlist, history)

        # 2. Call the LLM (or the deterministic mock when LLM_MOCK=true).
        llm_result: ChatResponse = generate_chat_response(messages)

        # 3. Auto-execute actions, collecting per-action status.
        executed_trades = await self._execute_trades(llm_result.trades)
        applied_changes = await self._apply_watchlist_changes(llm_result.watchlist_changes)

        # 4. Recompute the portfolio after any executions so the reply is current.
        final_portfolio = portfolio_service.build_portfolio(self._cache)

        # 5. Persist the turn. actions JSON is display-only (BUILD_DECISIONS #14).
        self._persist_turn(user_message, llm_result.message, executed_trades, applied_changes)

        return {
            "message": llm_result.message,
            "trades": executed_trades,
            "watchlist_changes": applied_changes,
            "portfolio": final_portfolio,
        }

    # -- history ---------------------------------------------------------------

    def _load_history(self) -> list[dict[str, str]]:
        """Load the last ``HISTORY_LIMIT`` messages as role/content dicts (oldest-first)."""
        rows = db.list_recent_chat_messages(limit=HISTORY_LIMIT)
        return [{"role": r.role, "content": r.content} for r in rows]

    # -- execution -------------------------------------------------------------

    async def _execute_trades(self, trades: list[TradeInstruction]) -> list[dict[str, Any]]:
        """Execute each trade via the portfolio service, tagging success/failure."""
        results: list[dict[str, Any]] = []
        for t in trades:
            entry: dict[str, Any] = {
                "ticker": t.ticker,
                "side": t.side,
                "quantity": t.quantity,
            }
            try:
                outcome = await portfolio_service.execute_trade(
                    ticker=t.ticker,
                    quantity=t.quantity,
                    side=t.side,
                    cache=self._cache,
                    app_state=self._state,
                )
                entry["price"] = outcome["trade"]["price"]
                entry["status"] = "executed"
            except HTTPException as exc:
                entry["status"] = "failed"
                entry["error"] = str(exc.detail)
                logger.info("Chat trade failed (%s %s x%s): %s", t.side, t.ticker, t.quantity, exc.detail)
            except Exception as exc:  # noqa: BLE001 - never abort the turn on execution error
                entry["status"] = "failed"
                entry["error"] = "Trade could not be executed"
                logger.exception("Unexpected error executing chat trade: %s", exc)
            results.append(entry)
        return results

    async def _apply_watchlist_changes(
        self, changes: list[WatchlistChange]
    ) -> list[dict[str, Any]]:
        """Apply each watchlist change via the watchlist service, tagging status."""
        results: list[dict[str, Any]] = []
        for c in changes:
            entry: dict[str, Any] = {"ticker": c.ticker, "action": c.action}
            try:
                if c.action == "add":
                    await watchlist_service.add_ticker(c.ticker, self._cache, self._state)
                else:
                    await watchlist_service.remove_ticker(c.ticker, self._cache, self._state)
                entry["status"] = "applied"
            except HTTPException as exc:
                entry["status"] = "failed"
                entry["error"] = str(exc.detail)
                logger.info("Chat watchlist %s %s failed: %s", c.action, c.ticker, exc.detail)
            except Exception as exc:  # noqa: BLE001
                entry["status"] = "failed"
                entry["error"] = "Watchlist change could not be applied"
                logger.exception("Unexpected error applying watchlist change: %s", exc)
            results.append(entry)
        return results

    # -- persistence -----------------------------------------------------------

    def _persist_turn(
        self,
        user_message: str,
        assistant_message: str,
        trades: list[dict[str, Any]],
        watchlist_changes: list[dict[str, Any]],
    ) -> None:
        """Record the user turn (no actions) and the assistant turn (actions JSON)."""
        db.add_chat_message(role="user", content=user_message, actions=None)

        actions_json: str | None = None
        if trades or watchlist_changes:
            actions_json = json.dumps(
                {"trades": trades, "watchlist_changes": watchlist_changes}
            )
        db.add_chat_message(role="assistant", content=assistant_message, actions=actions_json)
