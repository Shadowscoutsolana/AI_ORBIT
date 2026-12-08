from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.security import Role
from app.models import Activity, Company, Founder, MessageDraft, ProspectAnalysis, User
from app.schemas.founder import FounderCreate, FounderRead, ImportResult
from app.services import audit, importer
from app.services.dedupe import build_dedupe_key, find_duplicate

router = APIRouter(prefix="/founders", tags=["founders"])

ReviewStatus = Literal["new", "in_review", "approved", "rejected"]


class FounderUpdate(BaseModel):
    name: str | None = None
    role: str | None = None
    linkedin_url: str | None = None
    company_id: int | None = None
    location: str | None = None
    review_status: ReviewStatus | None = None
    tags: list[str] | None = None
    notes: str | None = None


@router.get("", response_model=list[FounderRead])
def list_founders(
    q: str | None = None,
    status: ReviewStatus | None = None,
    location: str | None = None,
    sector: str | None = None,
    stage: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Founder).where(Founder.deleted_at.is_(None))
    if sector or stage:
        stmt = stmt.join(Company, Founder.company_id == Company.id)
        if sector:
            stmt = stmt.where(Company.sector.ilike(f"%{sector}%"))
        if stage:
            stmt = stmt.where(Company.stage.ilike(f"%{stage}%"))
    if q:
        stmt = stmt.where(Founder.name.ilike(f"%{q}%"))
    if status:
        stmt = stmt.where(Founder.review_status == status)
    if location:
        stmt = stmt.where(Founder.location.ilike(f"%{location}%"))
    return db.scalars(stmt.limit(200)).all()


@router.post("", response_model=FounderRead, status_code=201)
def create_founder(
    body: FounderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    key = build_dedupe_key(body.name, body.linkedin_url, body.company_domain)
    if find_duplicate(db, key):
        raise HTTPException(409, f"Duplicate founder ({key})")
    founder = Founder(**body.model_dump(exclude={"company_domain"}), dedupe_key=key)
    db.add(founder)
    db.flush()
    audit.record(
        db,
        actor_id=current_user.id,
        action="create",
        entity="founder",
        entity_id=founder.id,
        payload={"name": founder.name},
    )
    db.commit()
    db.refresh(founder)
    return founder


@router.get("/{founder_id}", response_model=FounderRead)
def get_founder(
    founder_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    founder = db.get(Founder, founder_id)
    if not founder or founder.deleted_at is not None:
        raise HTTPException(404, "Founder not found")
    return founder


@router.patch("/{founder_id}", response_model=FounderRead)
def update_founder(
    founder_id: int,
    body: FounderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    founder = db.get(Founder, founder_id)
    if not founder or founder.deleted_at is not None:
        raise HTTPException(404, "Founder not found")
    updates = body.model_dump(exclude_unset=True)

    if any(k in updates for k in ("name", "linkedin_url", "company_id")):
        new_name = updates.get("name", founder.name)
        new_li = updates.get("linkedin_url", founder.linkedin_url)
        new_company_id = updates.get("company_id", founder.company_id)
        company = db.get(Company, new_company_id) if new_company_id else None
        new_key = build_dedupe_key(new_name, new_li, company.canonical_domain if company else None)
        if find_duplicate(db, new_key, exclude_id=founder.id):
            raise HTTPException(409, f"Duplicate founder ({new_key})")
        founder.dedupe_key = new_key

    for field, value in updates.items():
        setattr(founder, field, value)
    audit.record(
        db,
        actor_id=current_user.id,
        action="update",
        entity="founder",
        entity_id=founder.id,
        payload=updates,
    )
    db.commit()
    db.refresh(founder)
    return founder


@router.delete("/{founder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_founder(
    founder_id: int,
    hard: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    founder = db.get(Founder, founder_id)
    if not founder:
        raise HTTPException(404, "Founder not found")
    if hard:
        if current_user.role != Role.admin.value:
            raise HTTPException(403, "Admin role required for hard delete")
        db.execute(delete(Activity).where(Activity.founder_id == founder_id))
        db.execute(delete(MessageDraft).where(MessageDraft.founder_id == founder_id))
        db.execute(delete(ProspectAnalysis).where(ProspectAnalysis.founder_id == founder_id))
        db.delete(founder)
        action = "hard_delete"
    else:
        if founder.deleted_at is not None:
            raise HTTPException(404, "Founder already deleted")
        founder.deleted_at = datetime.now(timezone.utc)
        founder.dedupe_key = f"deleted:{founder.id}:{founder.dedupe_key}"
        action = "soft_delete"

    audit.record(
        db,
        actor_id=current_user.id,
        action=action,
        entity="founder",
        entity_id=founder_id,
    )
    db.commit()


@router.post("/import", response_model=ImportResult)
async def import_founders(
    file: UploadFile,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = importer.import_csv(
        db, await file.read(), source_reference=f"csv:{file.filename}"
    )
    audit.record(
        db,
        actor_id=current_user.id,
        action="import_csv",
        entity="founder",
        entity_id=None,
        payload={"filename": file.filename},
    )
    db.commit()
    return result