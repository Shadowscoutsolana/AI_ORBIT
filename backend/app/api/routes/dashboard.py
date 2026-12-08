from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models import Activity, Founder, MessageDraft, User

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/metrics")
def metrics(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    count = lambda stmt: db.scalar(stmt) or 0  # noqa: E731
    return {
        "founders": count(select(func.count(Founder.id)).where(Founder.deleted_at.is_(None))),
        "drafts_pending_review": count(select(func.count(MessageDraft.id)).where(MessageDraft.approval_status == "draft")),
        "drafts_failed_grounding": count(select(func.count(MessageDraft.id)).where(MessageDraft.grounding_check_status == "failed")),
        "sent": count(select(func.count(Activity.id)).where(Activity.event_type == "sent")),
        "opt_outs": count(select(func.count(Activity.id)).where(Activity.event_type == "opt_out")),
    }