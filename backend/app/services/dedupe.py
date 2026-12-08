"""Canonical entity resolution (docs/dedup-rules.md). Owner: M6 rules, M2 enforcement."""
import re
import unicodedata
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Activity, Founder

_LI_SLUG = re.compile(r"linkedin\.com/in/([^/?#]+)", re.IGNORECASE)


def normalize_linkedin_slug(url: str | None) -> str | None:
    if not url:
        return None
    m = _LI_SLUG.search(url.strip())
    return m.group(1).strip().lower().rstrip("/") if m else None


def canonical_domain(url_or_domain: str | None) -> str | None:
    if not url_or_domain:
        return None
    raw = url_or_domain.strip().lower()
    host = urlparse(raw if "://" in raw else f"http://{raw}").hostname or ""
    host = host.removeprefix("www.")
    return host or None


def normalize_name(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z ]", "", s.lower())).strip()


def build_dedupe_key(name: str, linkedin_url: str | None, company_domain: str | None) -> str:
    slug = normalize_linkedin_slug(linkedin_url)
    if slug:
        return f"li:{slug}"
    return f"nm:{normalize_name(name)}|{canonical_domain(company_domain) or '-'}"


def find_duplicate(db: Session, dedupe_key: str, exclude_id: int | None = None) -> Founder | None:
    stmt = select(Founder).where(
        Founder.dedupe_key == dedupe_key,
        Founder.deleted_at.is_(None),
    )
    if exclude_id is not None:
        stmt = stmt.where(Founder.id != exclude_id)
    return db.scalar(stmt)


def co_founder_conflicts(db: Session, founder: Founder) -> list[Founder]:
    """Other founders of the same company who already have outreach activity."""
    if founder.company_id is None:
        return []
    stmt = (
        select(Founder)
        .join(Activity, Activity.founder_id == Founder.id)
        .where(
            Founder.company_id == founder.company_id,
            Founder.id != founder.id,
            Founder.deleted_at.is_(None),
            Activity.event_type == "sent",
        )
        .distinct()
    )
    return list(db.scalars(stmt))