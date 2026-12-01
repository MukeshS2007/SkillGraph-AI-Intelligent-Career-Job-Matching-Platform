from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.resume import CategorizedSkills


class JobCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    company: str | None = Field(None, max_length=255)
    raw_text: str = Field(..., min_length=20)


class JobSummary(BaseModel):
    id: str
    user_id: str
    title: str
    company: str | None = None
    required_skills_count: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class JobDetailResponse(BaseModel):
    id: str
    user_id: str
    title: str
    company: str | None = None
    raw_text: str
    required_skills: CategorizedSkills
    flat_skills: list[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
