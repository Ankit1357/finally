"""Chat REST endpoint (BUILD_DECISIONS API contract).

``POST /api/chat`` accepts ``{"message": str}``, runs the full chat turn through
:class:`app.llm.ChatService`, and returns the message plus any executed trades /
watchlist changes (each with a status) and the updated portfolio.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import get_app_state
from app.llm import ChatService
from app.state import AppState

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    """Body for POST /api/chat."""

    message: str


@router.post("")
async def post_chat(
    body: ChatRequest,
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    """Send a message to FinAlly; auto-execute any actions and return the result."""
    message = (body.message or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="message must not be empty")
    service = ChatService(state)
    return await service.handle_message(message)
