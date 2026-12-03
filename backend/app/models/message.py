from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class MessageDraft(TimestampMixin, Base):
    __tablename__ = "message_drafts"
    id: Mapped[int] = mapped_column(primary_key=True)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id"), index=True)
    campaign_id: Mapped[int | None] = mapped_column(ForeignKey("campaigns.id"), index=True)
    body: Mapped[str] = mapped_column(Text)
    variant: Mapped[str] = mapped_column(String(20), default="A")
    rationale: Mapped[str | None] = mapped_column(Text)
    grounding_check_status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | passed | failed
    approval_status: Mapped[str] = mapped_column(String(20), default="draft")  # draft | approved | rejected | sent
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    prompt_version: Mapped[str] = mapped_column(String(50))
