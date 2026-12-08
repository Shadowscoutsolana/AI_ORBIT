from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.llm_client import LLMError
from app.ai.messaging import generator
from app.ai.messaging.guardrails import check_message
from app.api.deps import get_current_user, get_db
from app.models import Company, Founder, MessageDraft, ProspectAnalysis, User
from app.schemas.message import ApproveRequest, DraftRequest, MessageDraftRead
from app.services import audit
from app.services.suppression import is_suppressed

router = APIRouter(tags=["messages"])


@router.post("/founders/{founder_id}/drafts", response_model=list[MessageDraftRead])
def create_drafts(
    founder_id: int,
    req: DraftRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    founder = db.get(Founder, founder_id)
    if not founder or founder.deleted_at is not None:
        raise HTTPException(404)
    if is_suppressed(db, founder):
        raise HTTPException(403, "Founder has opted out")
    analysis = db.scalar(
        select(ProspectAnalysis)
        .where(ProspectAnalysis.founder_id == founder_id)
        .order_by(ProspectAnalysis.id.desc())
    )
    if not analysis:
        raise HTTPException(409, "Run prospect analysis first")
    company = db.get(Company, founder.company_id) if founder.company_id else None
    try:
        drafts = generator.generate(
            {"name": founder.name, "role": founder.role},
            analysis.talking_points,
            company.verified_facts if company else [],
            req,
        )
    except LLMError as e:
        raise HTTPException(502, str(e))
    rows = [
        MessageDraft(
            founder_id=founder_id,
            campaign_id=req.campaign_id,
            body=d["body"],
            variant=d["variant"],
            rationale=d["rationale"],
            grounding_check_status=d["grounding_check_status"],
            prompt_version=generator.PROMPT_VERSION,
        )
        for d in drafts
    ]
    db.add_all(rows)
    db.commit()
    return rows


@router.post("/drafts/{draft_id}/approve", response_model=MessageDraftRead)
def approve(
    draft_id: int,
    body: ApproveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    draft = db.get(MessageDraft, draft_id)
    if not draft:
        raise HTTPException(404)
    if body.edited_body:
        founder = db.get(Founder, draft.founder_id)
        company = db.get(Company, founder.company_id) if (founder and founder.company_id) else None
        facts = company.verified_facts if company else []
        all_refs = [f["source_ref"] for f in facts if isinstance(f, dict) and f.get("source_ref")]
        passed, problems = check_message(body.edited_body, facts, all_refs)
        if not passed:
            raise HTTPException(422, f"Edited draft failed grounding check: {', '.join(problems)}")
        draft.body = body.edited_body
        draft.grounding_check_status = "passed"
    if draft.grounding_check_status != "passed":
        raise HTTPException(422, "Draft failed or has not passed grounding check")
    draft.approval_status = "approved"
    audit.record(
        db,
        actor_id=current_user.id,
        action="draft.approve",
        entity="message_draft",
        entity_id=draft.id,
    )
    db.commit()
    return draft
