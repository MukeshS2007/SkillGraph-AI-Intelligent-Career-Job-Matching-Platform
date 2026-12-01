from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import check_resource_ownership
from app.ml.semantic_matcher import semantic_matcher
from app.ml.skill_extractor import skill_extractor
from app.models.job_description import JobDescription
from app.schemas.job import JobCreate, JobDetailResponse, JobSummary
from app.schemas.resume import CategorizedSkills


class JobService:
    @staticmethod
    def create_job(db: Session, user_id: str, job_in: JobCreate) -> JobDescription:
        """
        Parses raw job description, extracts required technical skills,
        generates dense embedding, and persists to database.
        """
        skill_analysis = skill_extractor.extract_skills(job_in.raw_text)
        categorized_skills = skill_analysis["categories"]
        dense_vec = semantic_matcher.encode(job_in.raw_text)

        job_record = JobDescription(
            user_id=str(user_id),
            title=job_in.title,
            company=job_in.company,
            raw_text=job_in.raw_text,
            required_skills=categorized_skills,
            dense_embedding=dense_vec,
        )

        db.add(job_record)
        db.commit()
        db.refresh(job_record)
        return job_record

    @staticmethod
    def get_user_jobs(
        db: Session,
        user_id: str,
        skip: int = 0,
        limit: int = 20,
    ) -> list[JobSummary]:
        """
        Fetches paginated job summaries using column projection to skip large raw_text and dense_embedding blobs.
        """
        statement = (
            select(
                JobDescription.id,
                JobDescription.user_id,
                JobDescription.title,
                JobDescription.company,
                JobDescription.required_skills,
                JobDescription.created_at,
            )
            .where(JobDescription.user_id == str(user_id))
            .order_by(JobDescription.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        rows = db.execute(statement).all()

        summaries = []
        for row in rows:
            skills_dict = row.required_skills or {}
            count = sum(len(v) for v in skills_dict.values() if isinstance(v, list))
            summaries.append(
                JobSummary(
                    id=row.id,
                    user_id=row.user_id,
                    title=row.title,
                    company=row.company,
                    required_skills_count=count,
                    created_at=row.created_at,
                )
            )
        return summaries

    @staticmethod
    def get_job_by_id(db: Session, job_id: str, user_id: str) -> JobDescription:
        statement = select(JobDescription).where(JobDescription.id == str(job_id))
        job = db.scalars(statement).first()

        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job description not found.",
            )

        check_resource_ownership(job.user_id, user_id)
        return job

    @staticmethod
    def to_detail_response(job: JobDescription) -> JobDetailResponse:
        skills_dict = job.required_skills or {}
        flat = []
        for cat_list in skills_dict.values():
            if isinstance(cat_list, list):
                flat.extend(cat_list)
        flat = sorted(set(flat))

        return JobDetailResponse(
            id=job.id,
            user_id=job.user_id,
            title=job.title,
            company=job.company,
            raw_text=job.raw_text,
            required_skills=CategorizedSkills(
                programming_languages=skills_dict.get("programming_languages", []),
                frameworks=skills_dict.get("frameworks", []),
                databases=skills_dict.get("databases", []),
                cloud=skills_dict.get("cloud", []),
                machine_learning=skills_dict.get("machine_learning", []),
                tools=skills_dict.get("tools", []),
            ),
            flat_skills=flat,
            created_at=job.created_at,
            updated_at=job.updated_at,
        )

    @staticmethod
    def delete_job(db: Session, job_id: str, user_id: str) -> None:
        job = JobService.get_job_by_id(db, job_id, user_id)
        db.delete(job)
        db.commit()
