from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.ml.skill_graph import skill_graph_engine
from app.models.job_description import JobDescription
from app.models.learning_roadmap import LearningRoadmap, RoadmapMilestone
from app.models.match_analysis import MatchAnalysis
from app.models.resume import Resume
from app.schemas.roadmap import RoadmapCreateManual


def utc_now() -> datetime:
    return datetime.now(UTC)


class RoadmapService:
    @staticmethod
    def generate_roadmap_from_match(
        db: Session,
        user_id: str,
        match_id: str,
        custom_title: str | None = None,
    ) -> LearningRoadmap:
        """
        Generates a personalized, dependency-ordered learning roadmap directly from
        a verified MatchAnalysis record.
        """
        match = db.query(MatchAnalysis).filter(
            MatchAnalysis.id == match_id,
            MatchAnalysis.user_id == user_id,
        ).first()

        if not match:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Match analysis record not found or access denied.",
            )

        resume = db.query(Resume).filter(
            Resume.id == match.resume_id,
            Resume.user_id == user_id,
        ).first()
        job = db.query(JobDescription).filter(JobDescription.id == match.job_id).first()

        job_title = job.title if job else "Target Position"
        candidate_skills = resume.parsed_skills if resume else {}
        missing_skills = match.missing_skills_json or []

        if not missing_skills:
            # If candidate matches 100%, create a maintenance/deepening milestone roadmap
            missing_skills = [
                {"skill": s["skill"], "priority": "LOW", "category": s.get("category", "tools")}
                for s in (match.matched_skills_json or [])[:3]
            ]

        roadmap_data = skill_graph_engine.generate_roadmap(
            missing_skills=missing_skills,
            candidate_skills=candidate_skills,
            target_role=job_title,
        )

        title = custom_title or f"Learning Roadmap: {job_title}"

        roadmap = LearningRoadmap(
            user_id=user_id,
            match_id=match.id,
            title=title,
            target_role=job_title,
            total_skills=roadmap_data["total_skills"],
            completed_skills=0,
            total_estimated_hours=roadmap_data["total_estimated_hours"],
            completed_hours=0.0,
            completion_percentage=0.0,
            status="NOT_STARTED",
        )
        db.add(roadmap)
        db.flush()

        for m_data in roadmap_data["milestones"]:
            milestone = RoadmapMilestone(
                roadmap_id=roadmap.id,
                order_index=m_data["order_index"],
                skill_name=m_data["skill_name"],
                category=m_data["category"],
                priority=m_data["priority"],
                difficulty_level=m_data["difficulty_level"],
                estimated_hours=m_data["estimated_hours"],
                why_recommended=m_data["why_recommended"],
                prerequisites_json=m_data["prerequisites"],
                resources_json=m_data["resources"],
                project_json=m_data["project"],
                status="NOT_STARTED",
            )
            db.add(milestone)

        db.commit()
        db.refresh(roadmap)
        return roadmap

    @staticmethod
    def generate_roadmap_manual(
        db: Session,
        user_id: str,
        data: RoadmapCreateManual,
    ) -> LearningRoadmap:
        """
        Generates a custom learning roadmap for an explicit list of target skills and priorities.
        """
        missing_skills = [
            {"skill": s.skill, "priority": s.priority, "category": s.category}
            for s in data.skills
        ]
        candidate_skills = {"custom": data.known_skills} if data.known_skills else {}

        roadmap_data = skill_graph_engine.generate_roadmap(
            missing_skills=missing_skills,
            candidate_skills=candidate_skills,
            target_role=data.target_role,
        )

        title = data.title or f"Custom Roadmap: {data.target_role}"

        roadmap = LearningRoadmap(
            user_id=user_id,
            match_id=None,
            title=title,
            target_role=data.target_role,
            total_skills=roadmap_data["total_skills"],
            completed_skills=0,
            total_estimated_hours=roadmap_data["total_estimated_hours"],
            completed_hours=0.0,
            completion_percentage=0.0,
            status="NOT_STARTED",
        )
        db.add(roadmap)
        db.flush()

        for m_data in roadmap_data["milestones"]:
            milestone = RoadmapMilestone(
                roadmap_id=roadmap.id,
                order_index=m_data["order_index"],
                skill_name=m_data["skill_name"],
                category=m_data["category"],
                priority=m_data["priority"],
                difficulty_level=m_data["difficulty_level"],
                estimated_hours=m_data["estimated_hours"],
                why_recommended=m_data["why_recommended"],
                prerequisites_json=m_data["prerequisites"],
                resources_json=m_data["resources"],
                project_json=m_data["project"],
                status="NOT_STARTED",
            )
            db.add(milestone)

        db.commit()
        db.refresh(roadmap)
        return roadmap

    @staticmethod
    def list_user_roadmaps(
        db: Session,
        user_id: str,
        skip: int = 0,
        limit: int = 20,
    ) -> list[LearningRoadmap]:
        return (
            db.query(LearningRoadmap)
            .filter(LearningRoadmap.user_id == user_id)
            .order_by(LearningRoadmap.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_roadmap_by_id(
        db: Session,
        user_id: str,
        roadmap_id: str,
        include_milestones: bool = True,
    ) -> LearningRoadmap:
        query = db.query(LearningRoadmap).filter(
            LearningRoadmap.id == roadmap_id,
            LearningRoadmap.user_id == user_id,
        )
        if include_milestones:
            query = query.options(selectinload(LearningRoadmap.milestones))
        roadmap = query.first()
        if not roadmap:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Roadmap not found or access denied.",
            )
        return roadmap

    @staticmethod
    def update_milestone_status(
        db: Session,
        user_id: str,
        roadmap_id: str,
        milestone_id: str,
        new_status: str,
    ) -> RoadmapMilestone:
        """
        Updates a milestone status (NOT_STARTED, IN_PROGRESS, COMPLETED), updates completed_at,
        and recalculates the roadmap's completion statistics using minimal column projection.
        """
        roadmap = RoadmapService.get_roadmap_by_id(
            db, user_id, roadmap_id, include_milestones=False
        )

        milestone = (
            db.query(RoadmapMilestone)
            .filter(
                RoadmapMilestone.id == milestone_id,
                RoadmapMilestone.roadmap_id == roadmap.id,
            )
            .first()
        )

        if not milestone:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Milestone not found in specified roadmap.",
            )

        clean_status = new_status.strip().upper()
        milestone.status = clean_status
        if clean_status == "COMPLETED":
            milestone.completed_at = utc_now()
        else:
            milestone.completed_at = None

        db.flush()

        # Recalculate roadmap statistics projecting only status and estimated_hours
        milestone_stats = (
            db.query(RoadmapMilestone.status, RoadmapMilestone.estimated_hours)
            .filter(RoadmapMilestone.roadmap_id == roadmap.id)
            .all()
        )
        total_skills = len(milestone_stats)
        completed_skills = 0
        completed_hours = 0.0
        total_hours = 0.0
        has_in_progress = False
        for m_status, est_hrs in milestone_stats:
            hrs = float(est_hrs or 0.0)
            total_hours += hrs
            if m_status == "COMPLETED":
                completed_skills += 1
                completed_hours += hrs
            elif m_status == "IN_PROGRESS":
                has_in_progress = True

        roadmap.total_skills = total_skills
        roadmap.completed_skills = completed_skills
        roadmap.completed_hours = round(completed_hours, 1)
        roadmap.total_estimated_hours = round(total_hours, 1)
        roadmap.completion_percentage = (
            round((completed_skills / total_skills) * 100.0, 1)
            if total_skills > 0
            else 0.0
        )

        if completed_skills == total_skills and total_skills > 0:
            roadmap.status = "COMPLETED"
        elif completed_skills > 0 or has_in_progress:
            roadmap.status = "IN_PROGRESS"
        else:
            roadmap.status = "NOT_STARTED"

        db.commit()
        db.refresh(milestone)
        db.refresh(roadmap)
        return milestone

    @staticmethod
    def get_roadmap_progress(
        db: Session,
        user_id: str,
        roadmap_id: str,
    ) -> dict[str, Any]:
        """
        Computes roadmap progress statistics via SQL GROUP BY aggregation,
        avoiding deserializing milestone JSON payloads.
        """
        roadmap_row = db.execute(
            select(
                LearningRoadmap.id,
                LearningRoadmap.title,
                LearningRoadmap.target_role,
                LearningRoadmap.status,
                LearningRoadmap.total_skills,
                LearningRoadmap.completion_percentage,
                LearningRoadmap.total_estimated_hours,
                LearningRoadmap.completed_hours,
            ).where(
                LearningRoadmap.id == roadmap_id,
                LearningRoadmap.user_id == user_id,
            )
        ).first()

        if not roadmap_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Roadmap not found or access denied.",
            )

        status_counts_rows = db.execute(
            select(RoadmapMilestone.status, func.count(RoadmapMilestone.id))
            .where(RoadmapMilestone.roadmap_id == roadmap_row.id)
            .group_by(RoadmapMilestone.status)
        ).all()

        counts = {s: cnt for s, cnt in status_counts_rows}
        completed = counts.get("COMPLETED", 0)
        in_progress = counts.get("IN_PROGRESS", 0)
        not_started = counts.get("NOT_STARTED", 0)

        return {
            "id": roadmap_row.id,
            "title": roadmap_row.title,
            "target_role": roadmap_row.target_role,
            "status": roadmap_row.status,
            "total_skills": roadmap_row.total_skills,
            "completed_skills": completed,
            "in_progress_skills": in_progress,
            "not_started_skills": not_started,
            "completion_percentage": roadmap_row.completion_percentage,
            "total_estimated_hours": roadmap_row.total_estimated_hours,
            "completed_hours": roadmap_row.completed_hours,
            "remaining_hours": round(
                max(0.0, roadmap_row.total_estimated_hours - roadmap_row.completed_hours), 1
            ),
        }

    @staticmethod
    def delete_roadmap(
        db: Session,
        user_id: str,
        roadmap_id: str,
    ) -> None:
        roadmap = RoadmapService.get_roadmap_by_id(db, user_id, roadmap_id)
        db.delete(roadmap)
        db.commit()
