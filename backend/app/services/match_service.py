from typing import List, Optional, Dict, Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.dependencies import check_resource_ownership
from app.models.resume import Resume
from app.models.job_description import JobDescription
from app.models.match_analysis import MatchAnalysis
from app.ml.hybrid_scorer import hybrid_scorer, MatchingConfig
from app.schemas.match import (
    MatchRequest,
    MatchSummaryResponse,
    MatchDetailResponse,
    ScoreBreakdown,
)


class MatchService:
    @staticmethod
    def execute_match(
        db: Session,
        user_id: str,
        resume_id: str,
        job_id: str,
        config_override: Optional[MatchingConfig] = None,
    ) -> MatchAnalysis:
        """
        Executes full matching pipeline between candidate resume and job description:
        1. Enforces tenant ownership checks on both resources
        2. Evaluates hybrid compatibility (skills, semantic, TF-IDF)
        3. Persists complete report and scores in PostgreSQL
        """
        # Fetch and verify resume
        resume = db.scalars(select(Resume).where(Resume.id == str(resume_id))).first()
        if not resume:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
        check_resource_ownership(resume.user_id, user_id)

        # Fetch and verify job description
        job = db.scalars(select(JobDescription).where(JobDescription.id == str(job_id))).first()
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
        check_resource_ownership(job.user_id, user_id)

        # Run hybrid scoring pipeline
        report = hybrid_scorer.evaluate_compatibility(
            resume_text=resume.raw_text,
            job_text=job.raw_text,
            resume_skills=resume.parsed_skills or {},
            job_skills=job.required_skills or {},
            job_title=job.title,
            company_name=job.company or "",
            config_override=config_override,
        )

        match_record = MatchAnalysis(
            user_id=str(user_id),
            resume_id=str(resume_id),
            job_id=str(job_id),
            overall_score=report["overall_score"],
            skill_coverage_score=report["score_breakdown"]["skill_coverage_score"],
            semantic_similarity=report["score_breakdown"]["semantic_similarity_score"],
            tfidf_similarity=report["score_breakdown"]["tfidf_similarity_score"],
            matched_skills_json=report["matched_skills"],
            missing_skills_json=report["missing_skills"],
            category_scores_json=report["category_breakdown"],
            report_json=report,
        )

        db.add(match_record)
        db.commit()
        db.refresh(match_record)
        return match_record

    @staticmethod
    def get_user_matches(db: Session, user_id: str) -> List[MatchSummaryResponse]:
        statement = (
            select(MatchAnalysis, JobDescription.title, JobDescription.company)
            .join(JobDescription, MatchAnalysis.job_id == JobDescription.id)
            .where(MatchAnalysis.user_id == str(user_id))
            .order_by(MatchAnalysis.created_at.desc())
        )
        results = db.execute(statement).all()

        summaries = []
        for match_item, job_title, company in results:
            rep = match_item.report_json or {}
            summaries.append(
                MatchSummaryResponse(
                    id=match_item.id,
                    user_id=match_item.user_id,
                    resume_id=match_item.resume_id,
                    job_id=match_item.job_id,
                    job_title=job_title,
                    company=company,
                    overall_score=match_item.overall_score,
                    fit_tier=rep.get("fit_tier", "Evaluation"),
                    created_at=match_item.created_at,
                )
            )
        return summaries

    @staticmethod
    def get_match_by_id(db: Session, match_id: str, user_id: str) -> MatchDetailResponse:
        statement = (
            select(MatchAnalysis, JobDescription.title, JobDescription.company)
            .join(JobDescription, MatchAnalysis.job_id == JobDescription.id)
            .where(MatchAnalysis.id == str(match_id))
        )
        result = db.execute(statement).first()

        if not result:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match analysis not found.")

        match_item, job_title, company = result
        check_resource_ownership(match_item.user_id, user_id)

        rep = match_item.report_json or {}
        score_breakdown = rep.get("score_breakdown", {
            "skill_coverage_score": match_item.skill_coverage_score,
            "semantic_similarity_score": match_item.semantic_similarity,
            "tfidf_similarity_score": match_item.tfidf_similarity,
            "weights": {"skill_coverage": 0.50, "semantic_similarity": 0.35, "tfidf_similarity": 0.15},
        })

        return MatchDetailResponse(
            id=match_item.id,
            user_id=match_item.user_id,
            resume_id=match_item.resume_id,
            job_id=match_item.job_id,
            job_title=job_title,
            company=company,
            overall_score=match_item.overall_score,
            fit_tier=rep.get("fit_tier", "Calculated Match"),
            score_breakdown=ScoreBreakdown(**score_breakdown),
            matched_skills=match_item.matched_skills_json or [],
            missing_skills=match_item.missing_skills_json or [],
            bonus_skills=rep.get("bonus_skills", []),
            category_breakdown=match_item.category_scores_json or {},
            shared_keywords=rep.get("shared_keywords", []),
            executive_summary=rep.get("executive_summary", ""),
            action_recommendations=rep.get("action_recommendations", []),
            disclaimer=rep.get("disclaimer", ""),
            created_at=match_item.created_at,
        )

    @staticmethod
    def delete_match(db: Session, match_id: str, user_id: str) -> None:
        statement = select(MatchAnalysis).where(MatchAnalysis.id == str(match_id))
        match_item = db.scalars(statement).first()

        if not match_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match analysis not found.")

        check_resource_ownership(match_item.user_id, user_id)
        db.delete(match_item)
        db.commit()
