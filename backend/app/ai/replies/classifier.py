"""Reply classification (Phase 6, owner: M4)."""
from typing import Literal

from pydantic import BaseModel, Field

from app.ai import llm_client, prompts

PROMPT_VERSION = "reply_classifier_v1"


class ReplyClassification(BaseModel):
    category: Literal["interested", "defer", "referral", "objection", "opt_out"]
    confidence: float = Field(ge=0, le=1)
    reasoning: str


def classify(reply_text: str) -> ReplyClassification:
    return llm_client.structured(
        system=prompts.load("reply_classifier", "v1"),
        user=f"<reply>{reply_text}</reply>",
        schema=ReplyClassification,
        effort="low",
        max_tokens=1024,
    )
