from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.resume import (
    ResumeDeleteResponse,
    ResumeDetailResponse,
    ResumeSummary,
)
from app.services.resume_service import ResumeService

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post(
    "/upload",
    response_model=ResumeDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and parse a resume PDF",
)
async def upload_resume(
    file: Annotated[UploadFile, File(description="PDF resume file (max 5MB)")],
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> ResumeDetailResponse:
    """
    Ingests a PDF resume document:
    - Validates file type, MIME type, size, and header magic bytes.
    - Extracts clean text with PyMuPDF.
    - Identifies and categorizes technical skills using spaCy PhraseMatcher.
    - Persists file securely to disk and records metadata in database.
    """
    file_bytes = await file.read()
    original_filename = file.filename or "uploaded_resume.pdf"
    content_type = file.content_type or "application/pdf"

    resume_record = ResumeService.process_and_create_resume(
        db=db,
        user_id=current_user.id,
        file_bytes=file_bytes,
        original_filename=original_filename,
        content_type=content_type,
    )
    return ResumeService.to_detail_response(resume_record)


@router.get(
    "",
    response_model=list[ResumeSummary],
    status_code=status.HTTP_200_OK,
    summary="List paginated resumes for the authenticated user",
)
def list_resumes(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[ResumeSummary]:
    """
    Returns a paginated inventory summary of resumes uploaded by the current user.
    """
    return ResumeService.get_user_resumes(db=db, user_id=current_user.id, skip=skip, limit=limit)


@router.get(
    "/{resume_id}",
    response_model=ResumeDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get resume details by ID",
)
def get_resume(
    resume_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> ResumeDetailResponse:
    """
    Retrieves full details, extracted text, and categorized skills for a specific resume.
    Enforces user data isolation.
    """
    resume_record = ResumeService.get_resume_by_id(
        db=db,
        resume_id=resume_id,
        user_id=current_user.id,
    )
    return ResumeService.to_detail_response(resume_record)


@router.delete(
    "/{resume_id}",
    response_model=ResumeDeleteResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a resume",
)
def delete_resume(
    resume_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> ResumeDeleteResponse:
    """
    Deletes a resume record from the database and removes the associated PDF file from storage.
    Enforces user data isolation.
    """
    ResumeService.delete_resume(
        db=db,
        resume_id=resume_id,
        user_id=current_user.id,
    )
    return ResumeDeleteResponse(
        message="Resume successfully deleted.",
        success=True,
        deleted_resume_id=resume_id,
    )
