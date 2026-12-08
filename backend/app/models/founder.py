from datetime import datetime

from sqlalchemy import DateTime, JSON, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Founder(TimestampMixin, Base):
    __tablename__ = "founders"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    role: Mapped[str | None] = mapped_column(String(100))
    linkedin_url: Mapped[str | None] = mapped_column(String(500))
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id"), index=True)
    location: Mapped[str | None] = mapped_column(String(255))
    source: Mapped[str] = mapped_column(String(50))  # manual | csv | <permitted source>
    source_reference: Mapped[str | None] = mapped_column(String(500))
    dedupe_key: Mapped[str] = mapped_column(String(300), unique=True, index=True)
    review_status: Mapped[str] = mapped_column(String(20), default="new")  # new | in_review | approved | rejected
    tags: Mapped[list] = mapped_column(JSON, default=list)
    notes: Mapped[str | None] = mapped_column(Text)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, default=None)
    