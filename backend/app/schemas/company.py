from pydantic import BaseModel, ConfigDict


class VerifiedFact(BaseModel):
    fact: str
    snippet: str
    source_ref: str


class CompanyCreate(BaseModel):
    name: str
    website: str | None = None
    sector: str | None = None
    stage: str | None = None
    location: str | None = None
    source: str = "manual"
    verified_facts: list[VerifiedFact] = []


class CompanyRead(CompanyCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    canonical_domain: str | None
