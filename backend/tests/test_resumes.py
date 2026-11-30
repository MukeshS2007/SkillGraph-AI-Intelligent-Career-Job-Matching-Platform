import io
import os
import pytest
from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from app.models.user import User


def generate_pdf_bytes(content_lines: list[str]) -> bytes:
    """Helper to generate a real, well-formed PDF with text in memory."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    y = 750
    for line in content_lines:
        c.drawString(72, y, line)
        y -= 20
        if y < 72:
            c.showPage()
            y = 750
    c.save()
    buffer.seek(0)
    return buffer.getvalue()


def generate_empty_or_scanned_pdf_bytes() -> bytes:
    """Helper to generate a PDF with zero text (simulating an image/scanned document)."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    # Draw a line and a shape, but no text strings
    c.line(100, 100, 400, 100)
    c.rect(120, 120, 200, 200, fill=0)
    c.save()
    buffer.seek(0)
    return buffer.getvalue()


@pytest.fixture
def sample_developer_resume_bytes() -> bytes:
    lines = [
        "Alex Mercer - Senior Software Engineer",
        "Email: alex.mercer@example.com | Location: San Francisco, CA",
        "",
        "SUMMARY:",
        "Full-stack engineer with 6+ years of experience designing distributed systems.",
        "",
        "TECHNICAL SKILLS:",
        "Programming Languages: Python, TypeScript, SQL, Go, HTML, CSS",
        "Frameworks & Libraries: FastAPI, React, Node.js, Django, Tailwind CSS",
        "Databases: PostgreSQL, Redis, MongoDB",
        "Cloud & DevOps: Docker, Kubernetes, AWS, Terraform, CI/CD, Linux",
        "Machine Learning: PyTorch, NLP, Scikit-learn, LLMs, Pandas",
        "Tools & Methodologies: Git, REST API, Microservices, JIRA, Agile, Docker Compose",
        "",
        "EXPERIENCE:",
        "Senior Backend Developer at CloudCorp (2021 - Present)",
        "- Architected high-throughput microservices using FastAPI and PostgreSQL.",
        "- Deployed containerized applications with Docker and Kubernetes on AWS.",
        "- Implemented continuous deployment pipelines using GitHub Actions and CI/CD.",
        "- Built semantic search features using PyTorch and NLP transformers.",
    ]
    return generate_pdf_bytes(lines)


def test_upload_valid_resume_pdf(
    client: TestClient, test_user: User, auth_headers: dict, sample_developer_resume_bytes: bytes
):
    files = {
        "file": (
            "Alex_Mercer_Resume.pdf",
            sample_developer_resume_bytes,
            "application/pdf",
        )
    }
    response = client.post("/api/v1/resumes/upload", files=files, headers=auth_headers)
    assert response.status_code == 201

    data = response.json()
    assert data["file_name"] == "Alex_Mercer_Resume.pdf"
    assert data["user_id"] == test_user.id
    assert data["metadata"]["page_count"] >= 1
    assert data["metadata"]["word_count"] > 30

    # Verify extracted skills are categorized into all 6 categories
    cats = data["parsed_skills"]
    assert "Python" in cats["programming_languages"]
    assert "TypeScript" in cats["programming_languages"]
    assert "FastAPI" in cats["frameworks"]
    assert "React" in cats["frameworks"]
    assert "PostgreSQL" in cats["databases"]
    assert "Redis" in cats["databases"]
    assert "Docker" in cats["cloud"]
    assert "AWS" in cats["cloud"]
    assert "PyTorch" in cats["machine_learning"]
    assert "Natural Language Processing" in cats["machine_learning"]
    assert "Git" in cats["tools"]
    assert "REST API" in cats["tools"]

    assert data["metadata"]["total_skills_count"] >= 10
    assert len(data["flat_skills"]) >= 10
    assert "Alex Mercer" in data["raw_text"]


def test_upload_scanned_or_textless_pdf(
    client: TestClient, auth_headers: dict
):
    scanned_pdf = generate_empty_or_scanned_pdf_bytes()
    files = {"file": ("scanned_doc.pdf", scanned_pdf, "application/pdf")}
    response = client.post("/api/v1/resumes/upload", files=files, headers=auth_headers)

    assert response.status_code == 422
    assert "scanned image or contains no extractable text" in response.json()["detail"].lower()


def test_upload_malformed_corrupt_pdf(
    client: TestClient, auth_headers: dict
):
    corrupt_bytes = b"%PDF-1.4\nCorruptedCorruptedGarbageData1234567890..."
    files = {"file": ("corrupt.pdf", corrupt_bytes, "application/pdf")}
    response = client.post("/api/v1/resumes/upload", files=files, headers=auth_headers)

    assert response.status_code == 400
    assert "corrupt" in response.json()["detail"].lower() or "malformed" in response.json()["detail"].lower()


def test_upload_empty_zero_byte_file(
    client: TestClient, auth_headers: dict
):
    files = {"file": ("empty.pdf", b"", "application/pdf")}
    response = client.post("/api/v1/resumes/upload", files=files, headers=auth_headers)

    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_upload_invalid_extension(
    client: TestClient, auth_headers: dict
):
    files = {"file": ("resume.docx", b"%PDF-dummy", "application/pdf")}
    response = client.post("/api/v1/resumes/upload", files=files, headers=auth_headers)

    assert response.status_code == 400
    assert "invalid file extension" in response.json()["detail"].lower()


def test_upload_invalid_mime_type(
    client: TestClient, auth_headers: dict, sample_developer_resume_bytes: bytes
):
    files = {
        "file": (
            "resume.pdf",
            sample_developer_resume_bytes,
            "text/plain",
        )
    }
    response = client.post("/api/v1/resumes/upload", files=files, headers=auth_headers)

    assert response.status_code == 400
    assert "invalid mime type" in response.json()["detail"].lower()


def test_upload_fake_pdf_header(
    client: TestClient, auth_headers: dict
):
    # Has .pdf and application/pdf but bytes do not start with %PDF-
    files = {"file": ("fake.pdf", b"This is just a text file disguised as a PDF", "application/pdf")}
    response = client.post("/api/v1/resumes/upload", files=files, headers=auth_headers)

    assert response.status_code == 400
    assert "valid pdf header" in response.json()["detail"].lower()


def test_list_resumes_multi_tenant_isolation(
    client: TestClient,
    test_user: User,
    second_user: User,
    auth_headers: dict,
    sample_developer_resume_bytes: bytes,
):
    # 1. User A uploads 2 resumes
    files_a1 = {"file": ("Resume_A1.pdf", sample_developer_resume_bytes, "application/pdf")}
    files_a2 = {"file": ("Resume_A2.pdf", sample_developer_resume_bytes, "application/pdf")}
    res_a1 = client.post("/api/v1/resumes/upload", files=files_a1, headers=auth_headers)
    res_a2 = client.post("/api/v1/resumes/upload", files=files_a2, headers=auth_headers)
    assert res_a1.status_code == 201
    assert res_a2.status_code == 201

    # 2. User B uploads 1 resume
    from app.core.security import create_access_token
    token_b = create_access_token(subject=second_user.id, email=second_user.email)
    headers_b = {"Authorization": f"Bearer {token_b}"}

    files_b1 = {"file": ("Resume_B1.pdf", sample_developer_resume_bytes, "application/pdf")}
    res_b1 = client.post("/api/v1/resumes/upload", files=files_b1, headers=headers_b)
    assert res_b1.status_code == 201

    # 3. User A lists resumes -> Must see exactly 2 resumes
    list_a = client.get("/api/v1/resumes", headers=auth_headers)
    assert list_a.status_code == 200
    data_a = list_a.json()
    assert len(data_a) == 2
    for r in data_a:
        assert r["user_id"] == test_user.id

    # 4. User B lists resumes -> Must see exactly 1 resume
    list_b = client.get("/api/v1/resumes", headers=headers_b)
    assert list_b.status_code == 200
    data_b = list_b.json()
    assert len(data_b) == 1
    assert data_b[0]["user_id"] == second_user.id


def test_get_resume_by_id_and_cross_user_isolation(
    client: TestClient,
    test_user: User,
    second_user: User,
    auth_headers: dict,
    sample_developer_resume_bytes: bytes,
):
    # User A uploads a resume
    files = {"file": ("Private_Resume.pdf", sample_developer_resume_bytes, "application/pdf")}
    upload_res = client.post("/api/v1/resumes/upload", files=files, headers=auth_headers)
    resume_id = upload_res.json()["id"]

    # User A retrieves resume -> 200 OK
    get_res = client.get(f"/api/v1/resumes/{resume_id}", headers=auth_headers)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == resume_id

    # User B attempts to access User A's resume -> 404 Not Found (strictly isolated)
    from app.core.security import create_access_token
    token_b = create_access_token(subject=second_user.id, email=second_user.email)
    headers_b = {"Authorization": f"Bearer {token_b}"}

    forbidden_res = client.get(f"/api/v1/resumes/{resume_id}", headers=headers_b)
    assert forbidden_res.status_code == 404


def test_delete_resume_and_cleanup(
    client: TestClient,
    test_user: User,
    second_user: User,
    auth_headers: dict,
    sample_developer_resume_bytes: bytes,
):
    # Upload resume
    files = {"file": ("To_Be_Deleted.pdf", sample_developer_resume_bytes, "application/pdf")}
    upload_res = client.post("/api/v1/resumes/upload", files=files, headers=auth_headers)
    resume_id = upload_res.json()["id"]

    # User B tries to delete User A's resume -> 404
    from app.core.security import create_access_token
    token_b = create_access_token(subject=second_user.id, email=second_user.email)
    headers_b = {"Authorization": f"Bearer {token_b}"}

    unauthorized_delete = client.delete(f"/api/v1/resumes/{resume_id}", headers=headers_b)
    assert unauthorized_delete.status_code == 404

    # User A deletes their resume -> 200
    authorized_delete = client.delete(f"/api/v1/resumes/{resume_id}", headers=auth_headers)
    assert authorized_delete.status_code == 200
    assert authorized_delete.json()["deleted_resume_id"] == resume_id

    # Subsequent GET returns 404
    get_again = client.get(f"/api/v1/resumes/{resume_id}", headers=auth_headers)
    assert get_again.status_code == 404
