from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.analysis import analyzer
from app.ai.llm_client import LLMError
from app.api.deps import get_current_user, get_db
from app.models import Company, Founder, ProspectAnalysis, User
from app.schemas.analysis import ProspectAnalysisRead

router = APIRouter(tags=["analysis"])


@router.post("/founders/{founder_id}/analysis", response_model=ProspectAnalysisRead)
def run_analysis(
    founder_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    founder = db.get(Founder, founder_id)
    if not founder or founder.deleted_at is not None:
        raise HTTPException(404)
    company = db.get(Company, founder.company_id) if founder.company_id else None
    facts = company.verified_facts if company else []
    if not facts:
        raise HTTPException(422, "No verified facts stored; analysis would be ungrounded")
    try:
        out = analyzer.analyze(
            {"name": founder.name, "role": founder.role, "location": founder.location},
            {"name": company.name, "sector": company.sector, "stage": company.stage},
            facts,
        )
    except LLMError as e:
        raise HTTPException(502, str(e))
    row = ProspectAnalysis(
        founder_id=founder.id,
        model_prompt_version=analyzer.PROMPT_VERSION,
        **out.model_dump(mode="json"),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/founders/{founder_id}/analysis", response_model=ProspectAnalysisRead)
def latest_analysis(
    founder_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    row = db.scalar(
        select(ProspectAnalysis)
        .where(ProspectAnalysis.founder_id == founder_id)
        .order_by(ProspectAnalysis.id.desc())
    )
    if not row:
        raise HTTPException(404)
    return row