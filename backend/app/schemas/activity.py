from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    founder_id: int
    campaign_id: int | None
    event_type: str
    timestamp: datetime
    channel: str
    dispatch_mode: str | None
    send_status: str | None
    message_reference: int | None
    opt_out_state: bool


class DispatchQueueItem(BaseModel):
    draft_id: int
    founder_id: int
    founder_name: str
    linkedin_url: str | None
    body: str
    warnings: list[str] = []


class OptOutRequest(BaseModel):
    founder_id: int
    reason: str = "requested"
    include_co_founders: bool = False
