"""Review & Dispatch queue (Phase 5). v1 = human-assisted dispatch; no automated LinkedIn sends."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Activity, Founder, MessageDraft
from app.services import audit
from app.services.dedupe import co_founder_conflicts
from app.services.suppression import assert_not_suppressed


class DispatchBlocked(Exception):
    pass


def queue(db: Session) -> list[tuple[MessageDraft, Founder, list[str]]]:
    rows = db.execute(
        select(MessageDraft, Founder)
        .join(Founder, Founder.id == MessageDraft.founder_id)
        .where(MessageDraft.approval_status == "approved", MessageDraft.grounding_check_status == "passed")
    ).all()
    out = []
    for draft, founder in rows:
        warnings = [f"Co-founder already contacted: {f.name}" for f in co_founder_conflicts(db, founder)]
        out.append((draft, founder, warnings))
    return out


def confirm_human_assisted_send(db: Session, *, draft_id: int, actor_id: int | None, idempotency_key: str) -> Activity:
    if settings.dispatch_kill_switch:
        raise DispatchBlocked("Global kill switch is ON")

    existing = db.scalar(select(Activity).where(Activity.idempotency_key == idempotency_key))
    if existing:
        return existing  # idempotent replay

    draft = db.get(MessageDraft, draft_id)
    if not draft or draft.approval_status != "approved" or draft.grounding_check_status != "passed":
        raise DispatchBlocked("Draft must be approved and grounding-checked")
    founder = db.get(Founder, draft.founder_id)
    assert_not_suppressed(db, founder)

    # TODO(M2): per-user daily limit (settings.daily_send_limit_per_user) and campaign limits
    _ = db.scalar(select(func.count(Activity.id)).where(Activity.event_type == "sent"))

    activity = Activity(
        founder_id=founder.id, campaign_id=draft.campaign_id, event_type="sent",
        dispatch_mode="human_assisted", send_status="confirmed_by_operator",
        message_reference=draft.id, idempotency_key=idempotency_key,
    )
    draft.approval_status = "sent"
    db.add(activity)
    audit.record(db, actor_id=actor_id, action="dispatch.confirm", entity="message_draft", entity_id=draft.id)
    db.commit()
    return activity
