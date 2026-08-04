"""Shared FastAPI dependencies for the API routers."""

from __future__ import annotations

from fastapi import Request

from app.state import AppState


def get_app_state(request: Request) -> AppState:
    """Return the process-wide AppState set on the FastAPI app in the lifespan."""
    return request.app.state.app_state
