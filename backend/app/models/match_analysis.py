import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from sqlalchemy import Boolean, DateTime, String, Float, ForeignKey, func, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class MatchAnalysis(Base):
    __tablename__ = "match_analyses"
    __table_args__ = (
        Index("idx_matches_user_created", "user_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
        index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    resume_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    overall_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    skill_coverage_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    semantic_similarity: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    tfidf_similarity: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    matched_skills_json: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    missing_skills_json: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    category_scores_json: Mapped[Dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    report_json: Mapped[Dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="match_analyses")
    resume: Mapped["Resume"] = relationship("Resume", back_populates="match_analyses")
    job: Mapped["JobDescription"] = relationship("JobDescription", back_populates="match_analyses")

    def __repr__(self) -> str:
        return f"<MatchAnalysis id={self.id} user_id={self.user_id} score={self.overall_score}>"
