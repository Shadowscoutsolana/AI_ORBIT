from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import Activity, Company, Founder, Suppression
from app.schemas.activity import ActivityRead, OptOutRequest
from app.services import audit

router = APIRouter(tags=["activities"])


@router.get("/activities", response_model=list[ActivityRead])
def list_activities(founder_id: int | None = None, db: Session = Depends(get_db)):
    stmt = select(Activity).order_by(Activity.timestamp.desc())
    if founder_id:
        stmt = stmt.where(Activity.founder_id == founder_id)
    return db.scalars(stmt.limit(500)).all()


@router.post("/suppression", status_code=201)
def opt_out(body: OptOutRequest, db: Session = Depends(get_db)):
    founder = db.get(Founder, body.founder_id)
    if not founder:
        raise HTTPException(404)
    domain = None
    if body.include_co_founders and founder.company_id:
        company = db.get(Company, founder.company_id)
        domain = company.canonical_domain if company else None
    db.add(Suppression(dedupe_key=founder.dedupe_key, company_domain=domain, reason=body.reason))
    db.add(Activity(founder_id=founder.id, event_type="opt_out", opt_out_state=True))
    audit.record(db, actor_id=None, action="suppression.add", entity="founder", entity_id=founder.id)
    db.commit()
    return {"status": "suppressed"}
