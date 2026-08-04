"""Ticker validation and price lookup helpers.

Small, dependency-light helpers shared by the portfolio and watchlist services.
Ticker validation follows BUILD_DECISIONS §4: uppercase A-Z, 1-5 chars, letters
only. Input is upper-cased before validation.
"""

from __future__ import annotations

import re

from fastapi import HTTPException

from app.market import PriceCache

_TICKER_RE = re.compile(r"^[A-Z]{1,5}$")


def normalize_ticker(raw: str) -> str:
    """Upper-case and validate a ticker symbol.

    Returns the normalized (upper-cased, stripped) symbol. Raises
    ``HTTPException(400, "Invalid ticker")`` if the format is invalid.
    """
    ticker = (raw or "").strip().upper()
    if not _TICKER_RE.match(ticker):
        raise HTTPException(status_code=400, detail="Invalid ticker")
    return ticker


def require_price(cache: PriceCache, ticker: str) -> float:
    """Return the current cache price for ``ticker`` or raise 400.

    Used at trade time — a trade cannot fill without a live price
    (BUILD_DECISIONS money rules).
    """
    price = cache.get_price(ticker)
    if price is None:
        raise HTTPException(status_code=400, detail=f"No price for {ticker}")
    return price
