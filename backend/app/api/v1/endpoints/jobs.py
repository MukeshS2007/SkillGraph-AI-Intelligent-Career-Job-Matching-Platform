from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.job import JobCreate, JobDetailResponse, JobSummary
from app.services.job_service import JobService

router = APIRouter(prefix="/jobs", tags=["Job Descriptions"])


@router.post(
    "",
    response_model=JobDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit and parse a new job description",
)
def create_job(
    job_in: JobCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> JobDetailResponse:
    """
    Submits a job description, extracts categorized technical requirements,
    computes dense embeddings, and stores the record.
    """
    job_record = JobService.create_job(db=db, user_id=current_user.id, job_in=job_in)
    return JobService.to_detail_response(job_record)


@router.get(
    "",
    response_model=list[JobSummary],
    status_code=status.HTTP_200_OK,
    summary="List paginated job descriptions for current user",
)
def list_jobs(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[JobSummary]:
    return JobService.get_user_jobs(db=db, user_id=current_user.id, skip=skip, limit=limit)


@router.get(
    "/{job_id}",
    response_model=JobDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get job description details by ID",
)
def get_job(
    job_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> JobDetailResponse:
    job_record = JobService.get_job_by_id(db=db, job_id=job_id, user_id=current_user.id)
    return JobService.to_detail_response(job_record)


@router.delete(
    "/{job_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a job description",
)
def delete_job(
    job_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    JobService.delete_job(db=db, job_id=job_id, user_id=current_user.id)
    return {"message": "Job description successfully deleted.", "success": True}
