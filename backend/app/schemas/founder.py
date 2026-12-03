from datetime import datetime

from pydantic import BaseModel, ConfigDict


class FounderCreate(BaseModel):
    name: str
    role: str | None = None
    linkedin_url: str | None = None
    company_id: int | None = None
    company_domain: str | None = None
    location: str | None = None
    source: str = "manual"
    source_reference: str | None = None
    tags: list[str] = []
    notes: str | None = None


class FounderRead(FounderCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    dedupe_key: str
    review_status: str
    created_at: datetime
    updated_at: datetime


class ImportResult(BaseModel):
    created: int
    duplicates_blocked: list[str]
    co_founder_flags: list[str]
    errors: list[str]
