"""LLM client: calls the model via LiteLLM -> OpenRouter (Cerebras), or returns a
deterministic mock response when ``LLM_MOCK=true``.

Strategy (BUILD_DECISIONS #10):
  1. Try a strict Structured Outputs call (``response_format=ChatResponse``).
  2. If the provider rejects the JSON schema, fall back to JSON mode
     (``response_format={"type": "json_object"}``) and validate/repair with Pydantic.
  3. If parsing still fails, return a safe empty-action response so the endpoint
     never 500s on a bad model reply.
"""

from __future__ import annotations

import json
import logging
import os
import re

from pydantic import ValidationError

from .mock import mock_response
from .schema import ChatResponse

logger = logging.getLogger(__name__)

MODEL = "openrouter/openai/gpt-oss-120b"
EXTRA_BODY = {"provider": {"order": ["cerebras"]}}


def _is_mock_enabled() -> bool:
    return os.getenv("LLM_MOCK", "false").strip().lower() == "true"


def _extract_json(text: str) -> str:
    """Best-effort extraction of the first JSON object from a text blob.

    Handles models that wrap JSON in prose or ```json fences.
    """
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced:
        return fenced.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


def _parse(content: str) -> ChatResponse:
    """Validate raw model content into a ChatResponse, repairing loose JSON if needed."""
    try:
        return ChatResponse.model_validate_json(content)
    except ValidationError:
        pass
    # Repair: pull the JSON object out of surrounding text and retry.
    candidate = _extract_json(content)
    return ChatResponse.model_validate(json.loads(candidate))


def generate_chat_response(messages: list[dict]) -> ChatResponse:
    """Return a validated :class:`ChatResponse` for the given prompt messages.

    In mock mode, parses the last user message deterministically (no network). The
    caller (ChatService) still performs real validation/execution of any actions.
    """
    if _is_mock_enabled():
        user_message = _last_user_message(messages)
        return mock_response(user_message)

    from litellm import completion  # Imported lazily so mock mode needs no litellm at all.

    try:
        response = completion(
            model=MODEL,
            messages=messages,
            response_format=ChatResponse,
            reasoning_effort="low",
            extra_body=EXTRA_BODY,
        )
        return _parse(response.choices[0].message.content)
    except Exception as exc:  # noqa: BLE001 - fall back on any provider/schema error
        logger.warning("Structured-output call failed (%s); retrying in JSON mode", exc)

    # Fallback: JSON mode + Pydantic repair.
    try:
        response = completion(
            model=MODEL,
            messages=messages,
            response_format={"type": "json_object"},
            reasoning_effort="low",
            extra_body=EXTRA_BODY,
        )
        return _parse(response.choices[0].message.content)
    except Exception as exc:  # noqa: BLE001
        logger.error("JSON-mode fallback also failed: %s", exc)
        return ChatResponse(
            message=(
                "Sorry, I'm having trouble reaching my reasoning engine right now. "
                "Please try again in a moment."
            )
        )


def _last_user_message(messages: list[dict]) -> str:
    for msg in reversed(messages):
        if msg.get("role") == "user":
            return msg.get("content", "")
    return ""
