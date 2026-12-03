"""Prospect analysis (owner: M3). Evidence-grounded: every talking point must cite a stored fact."""
import json

from app.ai import llm_client, prompts
from app.ai.messaging.guardrails import validate_talking_points
from app.schemas.analysis import ProspectAnalysisOut

PROMPT_VERSION = "analysis_v1"
DEFAULT_THESIS = "TODO(M1): Belvo investment / partnership thesis"


def analyze(founder: dict, company: dict, facts: list[dict], thesis: str = DEFAULT_THESIS) -> ProspectAnalysisOut:
    system = prompts.load("analysis", "v1").format(thesis=thesis)
    user = (
        f"<founder>{json.dumps(founder, default=str)}</founder>\n"
        f"<company>{json.dumps(company, default=str)}</company>\n"
        f"<facts>{json.dumps(facts, default=str)}</facts>"
    )
    result = llm_client.structured(system=system, user=user, schema=ProspectAnalysisOut, effort="medium")
    # Drop any talking point whose evidence is not verbatim in a stored fact.
    result.talking_points = validate_talking_points(result.talking_points, facts)
    return result
