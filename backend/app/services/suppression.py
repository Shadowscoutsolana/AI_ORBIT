"""Opt-out / suppression. MUST be checked before every draft, dispatch and follow-up."""
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Company, Founder, Suppression


class SuppressedError(Exception):
    pass


def is_suppressed(db: Session, founder: Founder) -> bool:
    domain = None
    if founder.company_id:
        company = db.get(Company, founder.company_id)
        domain = company.canonical_domain if company else None
    conds = [Suppression.dedupe_key == founder.dedupe_key]
    if domain:
        conds.append(Suppression.company_domain == domain)
    return db.scalar(select(Suppression.id).where(or_(*conds))) is not None


def assert_not_suppressed(db: Session, founder: Founder) -> None:
    if is_suppressed(db, founder):
        raise SuppressedError(f"Founder {founder.id} is suppressed (opt-out)")
