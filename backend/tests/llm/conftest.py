"""Fixtures for LLM chat_service integration tests.

Reuses the service-layer fixtures (isolated seeded DB, primed price cache, and an
AppState over a fake market source) so the chat service exercises the *real*
portfolio/watchlist services and DB — proving it reuses them rather than
duplicating trade logic.
"""

from __future__ import annotations

import pytest

# Re-export the service-layer fixtures so chat tests get the same isolated setup.
from tests.services.conftest import (  # noqa: F401
    app_state,
    cache,
    fresh_db,
)


@pytest.fixture(autouse=True)
def _mock_mode(monkeypatch: pytest.MonkeyPatch):
    """Force deterministic offline mock mode for all chat integration tests."""
    monkeypatch.setenv("LLM_MOCK", "true")
