"""Thin wrapper around the Anthropic SDK for structured (Pydantic) outputs.

- Model: settings.llm_model (default claude-opus-5-5).
- Server-side refusal fallbacks are enabled by default.
- Callers always get a validated Pydantic object or an LLMError.
"""
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from app.core.config import settings

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    pass


_client: anthropic.Anthropic | None = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY / ant auth profile
    return _client


def structured(*, system: str, user: str, schema: type[T], effort: str = "medium", max_tokens: int = 16000) -> T:
    try:
        response = client().beta.messages.parse(
            model=settings.llm_model,
            max_tokens=max_tokens,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": effort},
            system=system,
            messages=[{"role": "user", "content": user}],
            output_format=schema,
        )
    except anthropic.RateLimitError as e:
        raise LLMError("rate limited") from e
    except anthropic.APIStatusError as e:
        raise LLMError(f"API error {e.status_code}") from e
    except anthropic.APIConnectionError as e:
        raise LLMError("connection error") from e

    if response.stop_reason == "refusal":
        raise LLMError("model declined the request")
    if response.parsed_output is None:
        raise LLMError(f"no parsed output (stop_reason={response.stop_reason})")
    return response.parsed_output
