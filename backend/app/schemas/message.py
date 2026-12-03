from pydantic import BaseModel, ConfigDict


class DraftRequest(BaseModel):
    campaign_id: int | None = None
    tone: str = "warm"          # warm | formal | concise
    max_chars: int = 600        # LinkedIn note/message budget
    variants: int = 2


class GeneratedDraft(BaseModel):
    body: str
    rationale: str
    cited_source_refs: list[str]


class GeneratedDrafts(BaseModel):
    drafts: list[GeneratedDraft]


class MessageDraftRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    founder_id: int
    campaign_id: int | None
    body: str
    variant: str
    rationale: str | None
    grounding_check_status: str
    approval_status: str
    prompt_version: str


class ApproveRequest(BaseModel):
    edited_body: str | None = None
