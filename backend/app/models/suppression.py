from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Suppression(TimestampMixin, Base):
    """Global opt-out list. Checked before every draft, dispatch, follow-up."""
    __tablename__ = "suppressions"
    id: Mapped[int] = mapped_column(primary_key=True)
    dedupe_key: Mapped[str] = mapped_column(String(300), unique=True, index=True)
    company_domain: Mapped[str | None] = mapped_column(String(255), index=True)  # set when opt-out covers co-founder threads
    reason: Mapped[str] = mapped_column(String(100))
