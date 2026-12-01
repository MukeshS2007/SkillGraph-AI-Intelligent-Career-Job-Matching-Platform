import os
import re
from typing import Any

try:
    import fitz  # PyMuPDF
except (ImportError, OSError, RuntimeError):
    try:
        import pymupdf as fitz
    except (ImportError, OSError, RuntimeError):
        fitz = None

from app.core.config import settings
from fastapi import HTTPException, status

# Common PDF unicode ligatures to clean
UNICODE_LIGATURES = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\ufb05": "ft",
    "\ufb06": "st",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "-",
    "\u00a0": " ",
}

# Precompiled translation table and regex patterns for high-speed cleaning
_LIGATURE_TRANS = str.maketrans(UNICODE_LIGATURES)
_CONTROL_CHARS_RE = re.compile(r"[\x01-\x08\x0b\x0c\x0e-\x1f]")
_MULTI_NEWLINES_RE = re.compile(r"\n{3,}")


class PDFParserError(HTTPException):
    def __init__(self, status_code: int, detail: str):
        super().__init__(status_code=status_code, detail=detail)


class PDFParser:
    @staticmethod
    def validate_file_content(file_bytes: bytes, original_filename: str, content_type: str) -> None:
        """
        Validates PDF extension, MIME type, magic bytes, and file size.
        Raises clear HTTPException if validation fails.
        """
        if not file_bytes or len(file_bytes) == 0:
            raise PDFParserError(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty (0 bytes).",
            )

        # 1. Size verification
        if len(file_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
            max_mb = settings.MAX_UPLOAD_SIZE_BYTES / (1024 * 1024)
            raise PDFParserError(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File exceeds maximum allowed size of {max_mb:.0f} MB.",
            )

        # 2. Extension verification
        _, ext = os.path.splitext(original_filename.lower())
        if ext not in settings.ALLOWED_EXTENSIONS:
            raise PDFParserError(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file extension '{ext}'. Only PDF documents (.pdf) are accepted.",
            )

        # 3. MIME type verification
        if content_type and content_type.lower() not in settings.ALLOWED_MIME_TYPES:
            raise PDFParserError(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid MIME type '{content_type}'. Expected 'application/pdf'.",
            )

        # 4. Magic bytes inspection (Must start with %PDF-)
        if not file_bytes[:1024].lstrip().startswith(b"%PDF-"):
            raise PDFParserError(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File content does not match a valid PDF header. The file may be corrupted or disguised.",
            )

    @staticmethod
    def clean_extracted_text(raw_text: str) -> str:
        """
        Cleans and normalizes raw text extracted from PDF:
        - Resolves unicode ligatures (fi, fl, ffi, etc.)
        - Strips null bytes
        - Standardizes line breaks
        - Removes redundant blank lines while preserving paragraph boundaries
        """
        if not raw_text:
            return ""

        # Single-pass C-level ligature & null-byte translation
        text = raw_text.translate(_LIGATURE_TRANS).replace("\x00", "")
        text = _CONTROL_CHARS_RE.sub("", text)

        # Standardize newlines
        if "\r" in text:
            text = text.replace("\r\n", "\n").replace("\r", "\n")

        # Clean trailing/leading whitespace per line
        text = "\n".join(line.strip() for line in text.split("\n"))

        # Collapse more than 2 consecutive newlines into 2
        text = _MULTI_NEWLINES_RE.sub("\n\n", text)

        return text.strip()

    @staticmethod
    def extract_text_from_bytes(file_bytes: bytes) -> tuple[str, dict[str, Any]]:
        """
        Extracts and normalizes text from PDF bytes using PyMuPDF (fitz).
        Detects malformed, empty, and scanned PDFs.
        Returns cleaned text and metadata dictionary.
        """
        if fitz is None:
            raise PDFParserError(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="PyMuPDF parsing engine is not initialized.",
            )

        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
        except (RuntimeError, ValueError, OSError, TypeError) as e:
            raise PDFParserError(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Corrupted or malformed PDF file: {e!s}",
            )

        try:
            # Check for password protection / encryption
            if getattr(doc, "needs_pass", False):
                raise PDFParserError(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="The uploaded PDF is password-protected or encrypted. Please remove password protection before uploading.",
                )

            page_count = doc.page_count
            if page_count == 0:
                raise PDFParserError(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="The PDF document contains no pages.",
                )

            MAX_RESUME_PAGES = 50
            if page_count > MAX_RESUME_PAGES:
                raise PDFParserError(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"The uploaded document contains {page_count} pages, which exceeds the maximum allowable limit of {MAX_RESUME_PAGES} pages for a resume/CV.",
                )

            extracted_pages = []
            for page_index in range(page_count):
                page = doc.load_page(page_index)
                page_text = page.get_text("text") or ""
                extracted_pages.append(page_text)

            full_raw_text = "\n\n".join(extracted_pages)
            cleaned_text = PDFParser.clean_extracted_text(full_raw_text)

            # Check if document is scanned or textless
            # (threshold: < 30 characters or < 5 words across all pages indicates non-searchable image)
            word_count = len(cleaned_text.split())
            char_count = len(cleaned_text)

            if char_count < 30 or word_count < 5:
                raise PDFParserError(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="The uploaded PDF appears to be a scanned image or contains no extractable text. Please upload a searchable, text-based PDF.",
                )

            metadata = {
                "page_count": page_count,
                "word_count": word_count,
                "character_count": char_count,
            }

            return cleaned_text, metadata

        finally:
            doc.close()
