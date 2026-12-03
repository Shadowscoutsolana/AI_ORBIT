from sqlalchemy import JSON, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class ProspectAnalysis(TimestampMixin, Base):
    __tablename__ = "prospect_analyses"
    id: Mapped[int] = mapped_column(primary_key=True)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id"), index=True)
    summary: Mapped[str] = mapped_column(Text)
    relevance_rationale: Mapped[str] = mapped_column(Text)
    # [{"text": str, "evidence_snippet": str, "source_ref": str}]
    talking_points: Mapped[list] = mapped_column(JSON, default=list)
    relevance_score: Mapped[float | None] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float)
    model_prompt_version: Mapped[str] = mapped_column(String(50))
