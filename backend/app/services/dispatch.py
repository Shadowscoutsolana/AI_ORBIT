"""Review & Dispatch queue (Phase 5). v1 = human-assisted dispatch; no automated LinkedIn sends."""
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Activity, AuditEvent, Campaign, Founder, MessageDraft
from app.services import audit
from app.services.dedupe import co_founder_conflicts
from app.services.suppression import assert_not_suppressed


class DispatchBlocked(Exception):
    pass


def queue(db: Session) -> list[tuple[MessageDraft, Founder, list[str]]]:
    rows = db.execute(
        select(MessageDraft, Founder)
        .join(Founder, Founder.id == MessageDraft.founder_id)
        .where(
            Founder.deleted_at.is_(None),
            MessageDraft.approval_status == "approved",
            MessageDraft.grounding_check_status == "passed",
        )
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
        if existing.message_reference != draft_id:
            raise DispatchBlocked("Idempotency key already used for a different draft")
        return existing  # idempotent replay

    draft = db.get(MessageDraft, draft_id)
    if not draft or draft.approval_status != "approved" or draft.grounding_check_status != "passed":
        raise DispatchBlocked("Draft must be approved and grounding-checked")
    founder = db.get(Founder, draft.founder_id)
    if not founder or founder.deleted_at is not None:
        raise DispatchBlocked("Founder not found")
    assert_not_suppressed(db, founder)

    day_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    if actor_id is not None:
        user_sent_today = db.scalar(
            select(func.count(AuditEvent.id)).where(
                AuditEvent.actor_id == actor_id,
                AuditEvent.action == "dispatch.confirm",
                AuditEvent.timestamp >= day_start,
            )
        ) or 0
        if user_sent_today >= settings.daily_send_limit_per_user:
            raise DispatchBlocked(f"Daily send limit reached ({settings.daily_send_limit_per_user})")

    if draft.campaign_id:
        campaign = db.get(Campaign, draft.campaign_id)
        limits = campaign.limits if (campaign and isinstance(campaign.limits, dict)) else {}
        daily_limit = limits.get("daily")
        total_limit = limits.get("total")
        if daily_limit is not None:
            campaign_sent_today = db.scalar(
                select(func.count(Activity.id)).where(
                    Activity.event_type == "sent",
                    Activity.campaign_id == draft.campaign_id,
                    Activity.timestamp >= day_start,
                )
            ) or 0
            if campaign_sent_today >= daily_limit:
                raise DispatchBlocked(f"Campaign daily limit reached ({daily_limit})")
        if total_limit is not None:
            campaign_sent_total = db.scalar(
                select(func.count(Activity.id)).where(
                    Activity.event_type == "sent",
                    Activity.campaign_id == draft.campaign_id,
                )
            ) or 0
            if campaign_sent_total >= total_limit:
                raise DispatchBlocked(f"Campaign total limit reached ({total_limit})")

    activity = Activity(
        founder_id=founder.id,
        campaign_id=draft.campaign_id,
        event_type="sent",
        dispatch_mode="human_assisted",
        send_status="confirmed_by_operator",
        message_reference=draft.id,
        idempotency_key=idempotency_key,
    )
    draft.approval_status = "sent"
    db.add(activity)
    audit.record(db, actor_id=actor_id, action="dispatch.confirm", entity="message_draft", entity_id=draft.id)
    db.commit()
    return activity
