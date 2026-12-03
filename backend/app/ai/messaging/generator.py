"""Message draft generation (owner: M4)."""
import json

from app.ai import llm_client, prompts
from app.ai.messaging.guardrails import check_message
from app.schemas.message import DraftRequest, GeneratedDrafts

PROMPT_VERSION = "message_v1"


def generate(founder: dict, talking_points: list[dict], facts: list[dict], req: DraftRequest) -> list[dict]:
    system = prompts.load("message", "v1").format(tone=req.tone, max_chars=req.max_chars, variants=req.variants)
    user = f"<founder>{json.dumps(founder, default=str)}</founder>\n<talking_points>{json.dumps(talking_points)}</talking_points>"
    out = llm_client.structured(system=system, user=user, schema=GeneratedDrafts, effort="medium")

    results = []
    for i, d in enumerate(out.drafts[: req.variants]):
        passed, problems = check_message(d.body, facts, d.cited_source_refs)
        if len(d.body) > req.max_chars:
            passed, problems = False, problems + [f"too long ({len(d.body)} > {req.max_chars})"]
        results.append({
            "body": d.body, "rationale": d.rationale, "variant": chr(ord("A") + i),
            "grounding_check_status": "passed" if passed else "failed", "problems": problems,
        })
    return results
