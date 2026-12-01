import os
import uuid
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import check_resource_ownership
from app.ml.pdf_parser import PDFParser
from app.ml.skill_extractor import skill_extractor
from app.models.resume import Resume
from app.schemas.resume import (
    CategorizedSkills,
    ResumeDetailResponse,
    ResumeMetadata,
    ResumeSummary,
)


class ResumeService:
    @staticmethod
    def _save_file_securely(user_id: str, file_bytes: bytes) -> str:
        """
        Stores PDF file on disk under storage/resumes/{user_id}/{uuid}.pdf.
        Prevents directory traversal by never using client-provided filenames on disk.
        """
        storage_base = Path(settings.STORAGE_DIR) / str(user_id)
        storage_base.mkdir(parents=True, exist_ok=True)

        secure_filename = f"{uuid.uuid4()}.pdf"
        file_path = storage_base / secure_filename

        with open(file_path, "wb") as f:
            f.write(file_bytes)

        return str(file_path)

    @staticmethod
    def process_and_create_resume(
        db: Session,
        user_id: str,
        file_bytes: bytes,
        original_filename: str,
        content_type: str,
    ) -> Resume:
        """
        Orchestrates resume ingestion:
        1. Validates file integrity, extension, MIME type, and magic bytes.
        2. Extracts and normalizes text with PyMuPDF.
        3. Identifies and categorizes technical skills using spaCy PhraseMatcher.
        4. Saves file to isolated storage using sanitized UUID path.
        5. Persists metadata and parsed results in the database.
        """
        # 1. Validation
        PDFParser.validate_file_content(
            file_bytes=file_bytes,
            original_filename=original_filename,
            content_type=content_type,
        )

        # 2. Text Extraction & Normalization
        cleaned_text, doc_metadata = PDFParser.extract_text_from_bytes(file_bytes)

        # 3. Technical Skill Extraction
        skill_analysis = skill_extractor.extract_skills(cleaned_text)
        categorized_skills = skill_analysis["categories"]
        total_skills_count = skill_analysis["total_skills_count"]

        # 4. Secure File Storage
        saved_file_path = ResumeService._save_file_securely(
            user_id=user_id,
            file_bytes=file_bytes,
        )

        # 5. Database Record Creation
        full_metadata = {
            "page_count": doc_metadata["page_count"],
            "word_count": doc_metadata["word_count"],
            "character_count": doc_metadata["character_count"],
            "total_skills_count": total_skills_count,
        }

        resume_record = Resume(
            user_id=str(user_id),
            file_name=original_filename,
            file_path=saved_file_path,
            file_size_bytes=len(file_bytes),
            raw_text=cleaned_text,
            parsed_skills=categorized_skills,
            metadata_json=full_metadata,
        )

        db.add(resume_record)
        db.commit()
        db.refresh(resume_record)
        return resume_record

    @staticmethod
    def get_user_resumes(
        db: Session,
        user_id: str,
        skip: int = 0,
        limit: int = 20,
    ) -> list[ResumeSummary]:
        """
        Fetches paginated resume summaries belonging strictly to the authenticated user.
        Uses explicit column projection to avoid loading large raw_text and parsed_skills blobs.
        """
        statement = (
            select(
                Resume.id,
                Resume.user_id,
                Resume.file_name,
                Resume.file_size_bytes,
                Resume.metadata_json,
                Resume.created_at,
                Resume.updated_at,
            )
            .where(Resume.user_id == str(user_id))
            .order_by(Resume.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        rows = db.execute(statement).all()

        summaries = []
        for row in rows:
            meta = row.metadata_json or {}
            summaries.append(
                ResumeSummary(
                    id=row.id,
                    user_id=row.user_id,
                    file_name=row.file_name,
                    file_size_bytes=row.file_size_bytes,
                    total_skills_count=meta.get("total_skills_count", 0),
                    page_count=meta.get("page_count", 1),
                    created_at=row.created_at,
                    updated_at=row.updated_at,
                )
            )
        return summaries

    @staticmethod
    def get_resume_by_id(db: Session, resume_id: str, user_id: str) -> Resume:
        """
        Retrieves a single resume by ID, ensuring ownership.
        Raises 404 if not found or if owned by another user.
        """
        statement = select(Resume).where(Resume.id == str(resume_id))
        resume = db.scalars(statement).first()

        if not resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume not found.",
            )

        check_resource_ownership(resume.user_id, user_id)
        return resume

    @staticmethod
    def to_detail_response(resume: Resume) -> ResumeDetailResponse:
        """
        Maps a Resume ORM entity to the detailed response schema.
        """
        meta = resume.metadata_json or {}
        skills_dict = resume.parsed_skills or {}

        # Flatten skills
        flat = []
        for cat_list in skills_dict.values():
            if isinstance(cat_list, list):
                flat.extend(cat_list)
        flat = sorted(set(flat))

        return ResumeDetailResponse(
            id=resume.id,
            user_id=resume.user_id,
            file_name=resume.file_name,
            file_size_bytes=resume.file_size_bytes,
            metadata=ResumeMetadata(
                page_count=meta.get("page_count", 1),
                word_count=meta.get("word_count", 0),
                character_count=meta.get("character_count", 0),
                total_skills_count=meta.get("total_skills_count", len(flat)),
            ),
            parsed_skills=CategorizedSkills(
                programming_languages=skills_dict.get("programming_languages", []),
                frameworks=skills_dict.get("frameworks", []),
                databases=skills_dict.get("databases", []),
                cloud=skills_dict.get("cloud", []),
                machine_learning=skills_dict.get("machine_learning", []),
                tools=skills_dict.get("tools", []),
            ),
            flat_skills=flat,
            raw_text=resume.raw_text,
            created_at=resume.created_at,
            updated_at=resume.updated_at,
        )

    @staticmethod
    def delete_resume(db: Session, resume_id: str, user_id: str) -> None:
        """
        Deletes a resume record and cleans up the stored file from disk.
        """
        resume = ResumeService.get_resume_by_id(db, resume_id, user_id)

        # Remove file from storage
        if resume.file_path and os.path.exists(resume.file_path):
            try:
                os.remove(resume.file_path)
            except OSError:
                pass

        db.delete(resume)
        db.commit()
