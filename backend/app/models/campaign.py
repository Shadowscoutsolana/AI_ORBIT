from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin

CAMPAIGN_STATUSES = ("draft", "approval", "active", "paused", "completed")
ALLOWED_TRANSITIONS = {
    "draft": {"approval"},
    "approval": {"active", "draft"},
    "active": {"paused", "completed"},
    "paused": {"active", "completed"},
    "completed": set(),
}


class Campaign(TimestampMixin, Base):
    __tablename__ = "campaigns"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    audience_rules: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="draft")
    sequence: Mapped[list] = mapped_column(JSON, default=list)
    limits: Mapped[dict] = mapped_column(JSON, default=dict)  # {"daily": int, "total": int}
    co_founder_guard_policy: Mapped[str] = mapped_column(String(20), default="warn")  # warn | block
    approval_state: Mapped[str] = mapped_column(String(20), default="pending")
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
