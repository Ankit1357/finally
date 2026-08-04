"""Deterministic, offline mock LLM (``LLM_MOCK=true``).

Integration/E2E tests run with no network and no API key, yet still need the chat
flow to execute trades and watchlist changes. This module parses a few simple,
predictable intents from the user's message and returns a :class:`ChatResponse`.

Supported intents (case-insensitive):
  - "buy N TICKER"            -> a buy trade
  - "sell N TICKER"           -> a sell trade
  - "add TICKER"              -> add to watchlist  (also "watch TICKER")
  - "remove TICKER"           -> remove from watchlist  (also "unwatch/drop TICKER")
Anything else -> a friendly, action-free canned reply.

Company-name aliases (e.g. "apple" -> AAPL) cover the default watchlist so tests can
use natural phrasing. Quantities may be integers or decimals.
"""

from __future__ import annotations

import re

from .schema import ChatResponse, TradeInstruction, WatchlistChange

# Common company-name -> ticker aliases for the default watchlist.
_ALIASES = {
    "APPLE": "AAPL",
    "GOOGLE": "GOOGL",
    "ALPHABET": "GOOGL",
    "MICROSOFT": "MSFT",
    "AMAZON": "AMZN",
    "TESLA": "TSLA",
    "NVIDIA": "NVDA",
    "META": "META",
    "FACEBOOK": "META",
    "NETFLIX": "NFLX",
    "VISA": "V",
    "JPMORGAN": "JPM",
    "PAYPAL": "PYPL",
}

_QTY = r"(\d+(?:\.\d+)?)"
_SYM = r"([A-Za-z]{1,15})"

_BUY_RE = re.compile(rf"\bbuy\s+{_QTY}\s+(?:shares?\s+of\s+)?{_SYM}", re.IGNORECASE)
_SELL_RE = re.compile(rf"\bsell\s+{_QTY}\s+(?:shares?\s+of\s+)?{_SYM}", re.IGNORECASE)
_ADD_RE = re.compile(rf"\b(?:add|watch)\s+{_SYM}", re.IGNORECASE)
_REMOVE_RE = re.compile(rf"\b(?:remove|unwatch|drop)\s+{_SYM}", re.IGNORECASE)


def _resolve(symbol: str) -> str:
    """Map a raw word to a ticker via alias table, else uppercase it."""
    upper = symbol.strip().upper()
    return _ALIASES.get(upper, upper)


def mock_response(user_message: str) -> ChatResponse:
    """Parse ``user_message`` into a deterministic ChatResponse."""
    text = user_message or ""

    trades: list[TradeInstruction] = []
    watchlist_changes: list[WatchlistChange] = []

    for qty, sym in _BUY_RE.findall(text):
        trades.append(
            TradeInstruction(ticker=_resolve(sym), side="buy", quantity=float(qty))
        )
    for qty, sym in _SELL_RE.findall(text):
        trades.append(
            TradeInstruction(ticker=_resolve(sym), side="sell", quantity=float(qty))
        )

    # Watchlist verbs — skip words that were already consumed as a "buy/sell of X".
    for sym in _ADD_RE.findall(text):
        watchlist_changes.append(WatchlistChange(ticker=_resolve(sym), action="add"))
    for sym in _REMOVE_RE.findall(text):
        watchlist_changes.append(WatchlistChange(ticker=_resolve(sym), action="remove"))

    message = _compose_message(trades, watchlist_changes, text)
    return ChatResponse(
        message=message, trades=trades, watchlist_changes=watchlist_changes
    )


def _compose_message(
    trades: list[TradeInstruction],
    watchlist_changes: list[WatchlistChange],
    original: str,
) -> str:
    """Produce a deterministic confirmation/greeting string."""
    parts: list[str] = []
    for t in trades:
        parts.append(f"{t.side.capitalize()}ing {t.quantity:g} {t.ticker}")
    for w in watchlist_changes:
        verb = "Adding" if w.action == "add" else "Removing"
        prep = "to" if w.action == "add" else "from"
        parts.append(f"{verb} {w.ticker} {prep} your watchlist")

    if parts:
        return "[mock] " + "; ".join(parts) + "."
    if original.strip():
        return (
            "[mock] I'm FinAlly running in offline mock mode. Try commands like "
            "'buy 10 AAPL', 'sell 5 TSLA', 'add PYPL', or 'remove NFLX'."
        )
    return "[mock] Hi, I'm FinAlly. How can I help with your portfolio?"
