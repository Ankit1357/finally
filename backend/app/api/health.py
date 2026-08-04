"""Health-check endpoint (for Docker/deployment)."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
async def health() -> dict[str, str]:
    """Liveness probe. Always 200 once the app is serving."""
    return {"status": "ok"}
