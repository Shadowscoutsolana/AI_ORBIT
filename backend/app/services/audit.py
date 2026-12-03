from sqlalchemy.orm import Session

from app.models import AuditEvent


def record(db: Session, *, actor_id: int | None, action: str, entity: str, entity_id: int | None, payload: dict | None = None) -> None:
    db.add(AuditEvent(actor_id=actor_id, action=action, entity=entity, entity_id=entity_id, payload=payload or {}))
