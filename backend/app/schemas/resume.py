from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CategorizedSkills(BaseModel):
    programming_languages: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    databases: list[str] = Field(default_factory=list)
    cloud: list[str] = Field(default_factory=list)
    machine_learning: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)


class ResumeMetadata(BaseModel):
    page_count: int
    word_count: int
    character_count: int
    total_skills_count: int = 0


class ResumeSummary(BaseModel):
    id: str
    user_id: str
    file_name: str
    file_size_bytes: int
    total_skills_count: int
    page_count: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResumeDetailResponse(BaseModel):
    id: str
    user_id: str
    file_name: str
    file_size_bytes: int
    metadata: ResumeMetadata
    parsed_skills: CategorizedSkills
    flat_skills: list[str]
    raw_text: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResumeDeleteResponse(BaseModel):
    message: str
    success: bool = True
    deleted_resume_id: str
