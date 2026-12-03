from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import Company
from app.schemas.company import CompanyCreate, CompanyRead
from app.services.dedupe import canonical_domain

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("", response_model=list[CompanyRead])
def list_companies(db: Session = Depends(get_db)):
    return db.scalars(select(Company).limit(200)).all()


@router.post("", response_model=CompanyRead, status_code=201)
def create_company(body: CompanyCreate, db: Session = Depends(get_db)):
    data = body.model_dump()
    company = Company(**data, canonical_domain=canonical_domain(body.website))
    db.add(company)
    db.commit()
    db.refresh(company)
    return company
