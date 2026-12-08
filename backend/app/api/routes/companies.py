from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.security import Role
from app.models import Company, User
from app.schemas.company import CompanyCreate, CompanyRead
from app.services import audit
from app.services.dedupe import canonical_domain

router = APIRouter(prefix="/companies", tags=["companies"])


class CompanyUpdate(BaseModel):
    name: str | None = None
    website: str | None = None
    sector: str | None = None
    stage: str | None = None
    location: str | None = None
    verified_facts: list | None = None


@router.get("", response_model=list[CompanyRead])
def list_companies(
    q: str | None = None,
    sector: str | None = None,
    stage: str | None = None,
    location: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Company).where(Company.deleted_at.is_(None))
    if q:
        stmt = stmt.where(Company.name.ilike(f"%{q}%"))
    if sector:
        stmt = stmt.where(Company.sector.ilike(f"%{sector}%"))
    if stage:
        stmt = stmt.where(Company.stage.ilike(f"%{stage}%"))
    if location:
        stmt = stmt.where(Company.location.ilike(f"%{location}%"))
    return db.scalars(stmt.limit(200)).all()


@router.post("", response_model=CompanyRead, status_code=201)
def create_company(
    body: CompanyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    domain = canonical_domain(body.website)
    if domain:
        existing = db.scalar(
            select(Company).where(
                Company.canonical_domain == domain,
                Company.deleted_at.is_(None),
            )
        )
        if existing:
            raise HTTPException(409, f"Duplicate company domain ({domain})")

    company = Company(**body.model_dump(), canonical_domain=domain)
    db.add(company)
    db.flush()
    audit.record(
        db,
        actor_id=current_user.id,
        action="create",
        entity="company",
        entity_id=company.id,
        payload={"name": company.name, "domain": domain},
    )
    db.commit()
    db.refresh(company)
    return company


@router.get("/{company_id}", response_model=CompanyRead)
def get_company(
    company_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    company = db.get(Company, company_id)
    if not company or company.deleted_at is not None:
        raise HTTPException(404, "Company not found")
    return company


@router.patch("/{company_id}", response_model=CompanyRead)
def update_company(
    company_id: int,
    body: CompanyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    company = db.get(Company, company_id)
    if not company or company.deleted_at is not None:
        raise HTTPException(404, "Company not found")
    updates = body.model_dump(exclude_unset=True)
    if "website" in updates:
        new_domain = canonical_domain(updates["website"])
        if new_domain:
            conflict = db.scalar(
                select(Company).where(
                    Company.canonical_domain == new_domain,
                    Company.id != company.id,
                    Company.deleted_at.is_(None),
                )
            )
            if conflict:
                raise HTTPException(409, f"Duplicate company domain ({new_domain})")
        company.canonical_domain = new_domain
    for field, value in updates.items():
        setattr(company, field, value)
    audit.record(
        db,
        actor_id=current_user.id,
        action="update",
        entity="company",
        entity_id=company.id,
        payload=updates,
    )
    db.commit()
    db.refresh(company)
    return company


@router.delete("/{company_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company(
    company_id: int,
    hard: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(404, "Company not found")
    if hard:
        if current_user.role != Role.admin.value:
            raise HTTPException(403, "Admin role required for hard delete")
        db.delete(company)
        action = "hard_delete"
    else:
        if company.deleted_at is not None:
            raise HTTPException(404, "Company already deleted")
        company.deleted_at = datetime.now(timezone.utc)
        company.canonical_domain = None
        action = "soft_delete"

    audit.record(
        db,
        actor_id=current_user.id,
        action=action,
        entity="company",
        entity_id=company_id,
    )
    db.commit()