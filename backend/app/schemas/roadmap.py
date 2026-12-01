from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ResourceItem(BaseModel):
    title: str
    type: str  # "documentation", "course", "tutorial"
    url: str
    description: str
    is_free: bool = True


class ProjectSpec(BaseModel):
    title: str
    description: str
    deliverable: str
    tech_stack: list[str] = Field(default_factory=list)


class PrerequisiteItem(BaseModel):
    skill: str
    already_mastered: bool = False


class MilestoneResponse(BaseModel):
    id: str
    roadmap_id: str
    order_index: int
    skill_name: str
    category: str
    priority: str
    difficulty_level: str
    estimated_hours: float
    why_recommended: str
    prerequisites: list[dict[str, Any]] = Field(default_factory=list)
    resources: list[dict[str, Any]] = Field(default_factory=list)
    project: dict[str, Any] = Field(default_factory=dict)
    status: str
    completed_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MilestoneStatusUpdate(BaseModel):
    status: str = Field(..., description="Target status: NOT_STARTED, IN_PROGRESS, or COMPLETED")

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        clean = v.strip().upper()
        allowed = {"NOT_STARTED", "IN_PROGRESS", "COMPLETED"}
        if clean not in allowed:
            raise ValueError(f"Invalid status '{v}'. Allowed statuses: {', '.join(sorted(allowed))}")
        return clean


class RoadmapCreateFromMatch(BaseModel):
    match_id: str
    title: str | None = None


class TargetSkillInput(BaseModel):
    skill: str
    priority: str = "MEDIUM"
    category: str | None = "tools"


class RoadmapCreateManual(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=150)
    skills: list[TargetSkillInput] = Field(..., min_length=1)
    known_skills: list[str] | None = Field(default_factory=list)
    title: str | None = None


class RoadmapSummaryResponse(BaseModel):
    id: str
    user_id: str
    match_id: str | None = None
    title: str
    target_role: str
    total_skills: int
    completed_skills: int
    total_estimated_hours: float
    completed_hours: float
    completion_percentage: float
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RoadmapDetailResponse(RoadmapSummaryResponse):
    milestones: list[MilestoneResponse] = Field(default_factory=list)


class RoadmapProgressResponse(BaseModel):
    id: str
    title: str
    target_role: str
    status: str
    total_skills: int
    completed_skills: int
    in_progress_skills: int
    not_started_skills: int
    completion_percentage: float
    total_estimated_hours: float
    completed_hours: float
    remaining_hours: float
