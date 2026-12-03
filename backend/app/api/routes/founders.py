from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import Founder
from app.schemas.founder import FounderCreate, FounderRead, ImportResult
from app.services import importer
from app.services.dedupe import build_dedupe_key, find_duplicate

router = APIRouter(prefix="/founders", tags=["founders"])


@router.get("", response_model=list[FounderRead])
def list_founders(q: str | None = None, status: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Founder)
    if q:
        stmt = stmt.where(Founder.name.ilike(f"%{q}%"))
    if status:
        stmt = stmt.where(Founder.review_status == status)
    return db.scalars(stmt.limit(200)).all()


@router.post("", response_model=FounderRead, status_code=201)
def create_founder(body: FounderCreate, db: Session = Depends(get_db)):
    key = build_dedupe_key(body.name, body.linkedin_url, body.company_domain)
    if find_duplicate(db, key):
        raise HTTPException(409, f"Duplicate founder ({key})")
    founder = Founder(**body.model_dump(exclude={"company_domain"}), dedupe_key=key)
    db.add(founder)
    db.commit()
    db.refresh(founder)
    return founder


@router.get("/{founder_id}", response_model=FounderRead)
def get_founder(founder_id: int, db: Session = Depends(get_db)):
    founder = db.get(Founder, founder_id)
    if not founder:
        raise HTTPException(404)
    return founder


@router.post("/import", response_model=ImportResult)
async def import_founders(file: UploadFile, db: Session = Depends(get_db)):
    return importer.import_csv(db, await file.read(), source_reference=f"csv:{file.filename}")
