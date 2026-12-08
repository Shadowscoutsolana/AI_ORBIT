from typing import Literal

from pydantic import BaseModel, ConfigDict

CampaignStatus = Literal["draft", "approval", "active", "paused", "completed"]


class CampaignCreate(BaseModel):
    name: str
    audience_rules: dict = {}
    sequence: list = []
    limits: dict = {"daily": 25, "total": 200}
    co_founder_guard_policy: str = "warn"


class CampaignRead(CampaignCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str
    approval_state: str


class CampaignTransition(BaseModel):
    to_status: CampaignStatus