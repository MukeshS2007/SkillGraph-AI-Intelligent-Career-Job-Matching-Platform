import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.match_analysis import MatchAnalysis
    from app.models.user import User


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(UTC)


class LearningRoadmap(Base):
    __tablename__ = "learning_roadmaps"
    __table_args__ = (
        Index("idx_roadmaps_user_created", "user_id", "created_at"),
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
    match_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("match_analyses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        default=None,
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    target_role: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    total_skills: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    completed_skills: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    total_estimated_hours: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    completed_hours: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    completion_percentage: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        default="NOT_STARTED",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        onupdate=utc_now,
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="learning_roadmaps")
    match_analysis: Mapped["MatchAnalysis"] = relationship("MatchAnalysis", foreign_keys=[match_id])
    milestones: Mapped[list["RoadmapMilestone"]] = relationship(
        "RoadmapMilestone",
        back_populates="roadmap",
        cascade="all, delete-orphan",
        order_by="RoadmapMilestone.order_index",
    )

    def __repr__(self) -> str:
        return f"<LearningRoadmap id={self.id} role={self.target_role} status={self.status} pct={self.completion_percentage}%>"


class RoadmapMilestone(Base):
    __tablename__ = "roadmap_milestones"
    __table_args__ = (
        Index("idx_milestones_roadmap_order", "roadmap_id", "order_index"),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
        index=True,
    )
    roadmap_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("learning_roadmaps.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    order_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    skill_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    category: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    priority: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    difficulty_level: Mapped[str] = mapped_column(
        String(50),
        default="Intermediate",
        nullable=False,
    )
    estimated_hours: Mapped[float] = mapped_column(
        Float,
        default=15.0,
        nullable=False,
    )
    why_recommended: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    prerequisites_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    resources_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    project_json: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        default="NOT_STARTED",
        nullable=False,
    )
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        onupdate=utc_now,
        nullable=False,
    )

    # Relationship
    roadmap: Mapped["LearningRoadmap"] = relationship("LearningRoadmap", back_populates="milestones")

    @property
    def prerequisites(self) -> list[dict[str, Any]]:
        return self.prerequisites_json

    @property
    def resources(self) -> list[dict[str, Any]]:
        return self.resources_json

    @property
    def project(self) -> dict[str, Any]:
        return self.project_json

    def __repr__(self) -> str:
        return f"<RoadmapMilestone id={self.id} skill={self.skill_name} status={self.status} order={self.order_index}>"
