from datetime import datetime
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class MatchingConfigSchema(BaseModel):
    weight_skill_coverage: float = Field(0.50, ge=0.0, le=1.0)
    weight_semantic: float = Field(0.35, ge=0.0, le=1.0)
    weight_tfidf: float = Field(0.15, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_weights(self) -> "MatchingConfigSchema":
        total = self.weight_skill_coverage + self.weight_semantic + self.weight_tfidf
        if total <= 0:
            raise ValueError("Matching weights sum must be strictly positive (at least one weight > 0).")
        return self


class MatchRequest(BaseModel):
    resume_id: str
    job_id: str
    config: Optional[MatchingConfigSchema] = None


class MatchSummaryResponse(BaseModel):
    id: str
    user_id: str
    resume_id: str
    job_id: str
    job_title: str
    company: Optional[str] = None
    overall_score: float
    fit_tier: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScoreBreakdown(BaseModel):
    skill_coverage_score: float
    semantic_similarity_score: float
    tfidf_similarity_score: float
    weights: Dict[str, float]


class MatchDetailResponse(BaseModel):
    id: str
    user_id: str
    resume_id: str
    job_id: str
    job_title: str
    company: Optional[str] = None
    overall_score: float
    fit_tier: str
    score_breakdown: ScoreBreakdown
    matched_skills: List[Dict[str, Any]]
    missing_skills: List[Dict[str, Any]]
    bonus_skills: List[str]
    category_breakdown: Dict[str, Any]
    shared_keywords: List[str]
    executive_summary: str
    action_recommendations: List[str]
    disclaimer: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
