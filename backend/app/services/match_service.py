from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import check_resource_ownership
from app.ml.hybrid_scorer import MatchingConfig, hybrid_scorer
from app.models.job_description import JobDescription
from app.models.match_analysis import MatchAnalysis
from app.models.resume import Resume
from app.schemas.match import (
    MatchDetailResponse,
    MatchSummaryResponse,
    ScoreBreakdown,
)


def _derive_fit_tier(overall_score: float) -> str:
    if overall_score >= 80.0:
        return "Strong Alignment"
    if overall_score >= 60.0:
        return "Moderate Alignment"
    if overall_score >= 40.0:
        return "Developing Alignment"
    return "Low Alignment"


class MatchService:
    @staticmethod
    def execute_match(
        db: Session,
        user_id: str,
        resume_id: str,
        job_id: str,
        config_override: MatchingConfig | None = None,
    ) -> MatchAnalysis:
        """
        Executes full matching pipeline between candidate resume and job description:
        1. Enforces tenant ownership checks on both resources
        2. Evaluates hybrid compatibility (skills, semantic, TF-IDF), reusing precomputed job embedding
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

        # Run hybrid scoring pipeline (reusing stored job dense_embedding when available)
        report = hybrid_scorer.evaluate_compatibility(
            resume_text=resume.raw_text,
            job_text=job.raw_text,
            resume_skills=resume.parsed_skills or {},
            job_skills=job.required_skills or {},
            job_title=job.title,
            company_name=job.company or "",
            config_override=config_override,
            job_embedding=job.dense_embedding,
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
    def get_user_matches(
        db: Session,
        user_id: str,
        skip: int = 0,
        limit: int = 20,
    ) -> list[MatchSummaryResponse]:
        """
        Fetches paginated match summaries using explicit column projection,
        skipping heavy report_json and category_scores_json blobs.
        """
        statement = (
            select(
                MatchAnalysis.id,
                MatchAnalysis.user_id,
                MatchAnalysis.resume_id,
                MatchAnalysis.job_id,
                MatchAnalysis.overall_score,
                MatchAnalysis.matched_skills_json,
                MatchAnalysis.missing_skills_json,
                MatchAnalysis.created_at,
                JobDescription.title.label("job_title"),
                JobDescription.company.label("company"),
            )
            .join(JobDescription, MatchAnalysis.job_id == JobDescription.id)
            .where(MatchAnalysis.user_id == str(user_id))
            .order_by(MatchAnalysis.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        results = db.execute(statement).all()

        summaries = []
        for row in results:
            summaries.append(
                MatchSummaryResponse(
                    id=row.id,
                    user_id=row.user_id,
                    resume_id=row.resume_id,
                    job_id=row.job_id,
                    job_title=row.job_title,
                    company=row.company,
                    overall_score=row.overall_score,
                    fit_tier=_derive_fit_tier(row.overall_score),
                    matched_skills_count=len(row.matched_skills_json or []),
                    missing_skills_count=len(row.missing_skills_json or []),
                    created_at=row.created_at,
                )
            )
        return summaries

    @staticmethod
    def get_user_gap_summary(db: Session, user_id: str, limit: int = 50) -> dict[str, Any]:
        """
        Aggregates prioritized missing skill gaps server-side across recent match analyses
        without transferring full match reports over the network.
        """
        statement = (
            select(
                MatchAnalysis.missing_skills_json,
                JobDescription.title.label("job_title"),
            )
            .join(JobDescription, MatchAnalysis.job_id == JobDescription.id)
            .where(MatchAnalysis.user_id == str(user_id))
            .order_by(MatchAnalysis.created_at.desc())
            .limit(limit)
        )
        rows = db.execute(statement).all()

        gap_map: dict[str, dict[str, Any]] = {}
        for row in rows:
            for item in (row.missing_skills_json or []):
                skill_name = item.get("skill")
                if not skill_name:
                    continue
                if skill_name not in gap_map:
                    gap_map[skill_name] = {
                        "skill": skill_name,
                        "category": item.get("category", "tools"),
                        "priority": item.get("priority", "MEDIUM"),
                        "frequency": 1,
                        "jobs": [row.job_title],
                    }
                else:
                    entry = gap_map[skill_name]
                    entry["frequency"] += 1
                    if row.job_title not in entry["jobs"]:
                        entry["jobs"].append(row.job_title)

        grouped: dict[str, list[dict[str, Any]]] = {"HIGH": [], "MEDIUM": [], "LOW": []}
        for val in gap_map.values():
            bucket = val["priority"] if val["priority"] in grouped else "MEDIUM"
            grouped[bucket].append(val)

        for bucket_list in grouped.values():
            bucket_list.sort(key=lambda x: (-x["frequency"], x["skill"]))

        return {
            "total_matches_analyzed": len(rows),
            "total_unique_gaps": len(gap_map),
            "gaps": grouped,
        }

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
