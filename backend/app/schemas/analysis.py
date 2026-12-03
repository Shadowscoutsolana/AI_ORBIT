from pydantic import BaseModel, ConfigDict, Field


class TalkingPoint(BaseModel):
    text: str
    evidence_snippet: str = Field(description="Verbatim snippet from a stored verified fact")
    source_ref: str


class ProspectAnalysisOut(BaseModel):
    """Shape returned by the LLM (structured output) and stored."""
    summary: str
    relevance_rationale: str
    talking_points: list[TalkingPoint]
    relevance_score: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)


class ProspectAnalysisRead(ProspectAnalysisOut):
    model_config = ConfigDict(from_attributes=True)
    id: int
    founder_id: int
    model_prompt_version: str
