"""Permitted data-source adapter interface (owner: M6). Only sources classified
`permitted` or `licensed` in docs/data-sources.md may be implemented here."""
from abc import ABC, abstractmethod
from collections.abc import Iterable

from pydantic import BaseModel


class RawProspect(BaseModel):
    name: str
    role: str | None = None
    linkedin_url: str | None = None
    company_name: str
    company_website: str | None = None
    location: str | None = None
    facts: list[dict] = []  # [{"fact", "snippet", "source_ref"}]
    source_reference: str


class SourceAdapter(ABC):
    name: str
    classification: str  # permitted | licensed

    @abstractmethod
    def fetch(self, query: dict) -> Iterable[RawProspect]: ...
