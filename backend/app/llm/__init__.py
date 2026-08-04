"""LLM chat subsystem for FinAlly.

Public API:
    ChatResponse        - Pydantic model of the LLM's structured output
    ChatService         - Orchestrates a chat turn (context, LLM call, auto-execute)
    create_chat_router  - FastAPI router factory for POST /api/chat
"""

from .schema import ChatResponse, TradeInstruction, WatchlistChange
from .service import ChatService

__all__ = [
    "ChatResponse",
    "TradeInstruction",
    "WatchlistChange",
    "ChatService",
]
