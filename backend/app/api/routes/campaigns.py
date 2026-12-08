from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.security import Role
from app.models import Campaign, User
from app.models.campaign import ALLOWED_TRANSITIONS, CAMPAIGN_STATUSES
from app.schemas.campaign import CampaignCreate, CampaignRead, CampaignTransition
from app.services import audit

router = APIRouter(prefix="/campaigns", tags=["campaigns"])


@router.get("", response_model=list[CampaignRead])
def list_campaigns(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return db.scalars(select(Campaign)).all()


@router.post("", response_model=CampaignRead, status_code=201)
def create_campaign(
    body: CampaignCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    c = Campaign(**body.model_dump())
    db.add(c)
    db.flush()
    audit.record(
        db,
        actor_id=current_user.id,
        action="campaign.create",
        entity="campaign",
        entity_id=c.id,
        payload={"name": c.name},
    )
    db.commit()
    db.refresh(c)
    return c


@router.post("/{campaign_id}/transition", response_model=CampaignRead)
def transition(
    campaign_id: int,
    body: CampaignTransition,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    c = db.get(Campaign, campaign_id)
    if not c:
        raise HTTPException(404, "Campaign not found")
    if body.to_status not in CAMPAIGN_STATUSES:
        raise HTTPException(422, f"Unknown campaign status: {body.to_status}")
    if body.to_status == "active" and current_user.role != Role.admin.value:
        raise HTTPException(403, "Only admins can activate a campaign")
    allowed = ALLOWED_TRANSITIONS.get(c.status, set())
    if body.to_status not in allowed:
        raise HTTPException(409, f"Cannot move {c.status} -> {body.to_status}")

    if body.to_status == "active":
        c.approval_state = "approved"
    elif body.to_status == "draft":
        c.approval_state = "pending"

    audit.record(
        db,
        actor_id=current_user.id,
        action="campaign.transition",
        entity="campaign",
        entity_id=c.id,
        payload={"from": c.status, "to": body.to_status, "approval_state": c.approval_state},
    )
    c.status = body.to_status
    db.commit()
    db.refresh(c)
    return c