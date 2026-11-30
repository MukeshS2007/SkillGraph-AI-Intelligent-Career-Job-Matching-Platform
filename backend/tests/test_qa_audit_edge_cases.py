import io
import pytest
from fastapi.testclient import TestClient
import fitz

from app.models.user import User


def generate_valid_resume_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Alex Mercer - Senior Software Engineer\nSkills: Python, FastAPI, React, PostgreSQL, Docker, Kubernetes")
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def generate_encrypted_pdf_bytes(password: str = "secret") -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Encrypted Resume Content - Confidential")
    pdf_bytes = doc.tobytes(
        deflate=True,
        encryption=fitz.PDF_ENCRYPT_AES_256,
        owner_pw="master123",
        user_pw=password,
    )
    doc.close()
    return pdf_bytes


def generate_oversized_page_pdf_bytes(num_pages: int = 51) -> bytes:
    doc = fitz.open()
    for i in range(num_pages):
        page = doc.new_page()
        page.insert_text((72, 72), f"Page {i + 1} content: Python, FastAPI, Docker development experience.")
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_matching_weights_auto_normalization(
    client: TestClient,
    test_user: User,
    auth_headers: dict,
):
    """
    Verify custom matching weights:
    1. Proportional auto-normalization when weights sum != 1.0 (e.g. 1.2 or 0.5)
    2. HTTP 422 validation failure when weights are all zero or negative
    """
    # 1. Upload a resume
    res = client.post(
        "/api/v1/resumes/upload",
        headers=auth_headers,
        files={"file": ("resume.pdf", generate_valid_resume_bytes(), "application/pdf")},
    )
    assert res.status_code == 201
    resume_id = res.json()["id"]

    # 2. Create a job description
    job_payload = {
        "title": "Backend Lead",
        "company": "Cloud Corp",
        "raw_text": "Looking for Backend Lead with Python, FastAPI, PostgreSQL, Docker.",
    }
    job_res = client.post("/api/v1/jobs", json=job_payload, headers=auth_headers)
    assert job_res.status_code == 201
    job_id = job_res.json()["id"]

    # 3. Test weights sum > 1.0 (e.g. 0.4 + 0.4 + 0.4 = 1.2) -> auto-normalizes
    match_payload = {
        "resume_id": resume_id,
        "job_id": job_id,
        "config": {
            "weight_skill_coverage": 0.4,
            "weight_semantic": 0.4,
            "weight_tfidf": 0.4,
        },
    }
    match_res = client.post("/api/v1/matches", json=match_payload, headers=auth_headers)
    assert match_res.status_code == 201
    weights = match_res.json()["score_breakdown"]["weights"]
    sum_weights = sum(weights.values())
    assert abs(sum_weights - 1.0) < 1e-3

    # 4. Test weights sum < 1.0 (e.g. 0.2 + 0.2 + 0.1 = 0.5) -> auto-normalizes
    match_payload["config"] = {
        "weight_skill_coverage": 0.2,
        "weight_semantic": 0.2,
        "weight_tfidf": 0.1,
    }
    match_res2 = client.post("/api/v1/matches", json=match_payload, headers=auth_headers)
    assert match_res2.status_code == 201
    weights2 = match_res2.json()["score_breakdown"]["weights"]
    assert abs(sum(weights2.values()) - 1.0) < 1e-3

    # 5. Test all zero weights -> HTTP 422 Unprocessable Entity
    match_payload["config"] = {
        "weight_skill_coverage": 0.0,
        "weight_semantic": 0.0,
        "weight_tfidf": 0.0,
    }
    match_res_zero = client.post("/api/v1/matches", json=match_payload, headers=auth_headers)
    assert match_res_zero.status_code == 422


def test_zero_skill_job_matching_schema_consistency(
    client: TestClient,
    test_user: User,
    auth_headers: dict,
):
    """
    Verify matching when a job specifies 0 recognized technical skills.
    Ensures category_breakdown matches the expected dictionary-of-dictionaries schema.
    """
    # Upload resume
    res = client.post(
        "/api/v1/resumes/upload",
        headers=auth_headers,
        files={"file": ("resume.pdf", generate_valid_resume_bytes(), "application/pdf")},
    )
    assert res.status_code == 201
    resume_id = res.json()["id"]

    # Job description with only generic text and zero recognized technical skills
    job_payload = {
        "title": "Community Manager",
        "company": "Social Circle",
        "raw_text": "We are seeking an outgoing individual with strong communication skills, empathy, enthusiasm, and a positive collaborative attitude.",
    }
    job_res = client.post("/api/v1/jobs", json=job_payload, headers=auth_headers)
    assert job_res.status_code == 201
    job_id = job_res.json()["id"]

    # Execute match
    match_res = client.post(
        "/api/v1/matches",
        json={"resume_id": resume_id, "job_id": job_id},
        headers=auth_headers,
    )
    assert match_res.status_code == 201
    data = match_res.json()
    category_breakdown = data["category_breakdown"]

    # Ensure every category has dictionary structure with coverage_pct and required_count
    for cat, stats in category_breakdown.items():
        assert isinstance(stats, dict)
        assert "coverage_pct" in stats
        assert "required_count" in stats
        assert isinstance(stats["coverage_pct"], (int, float))
        assert stats["required_count"] == 0


def test_encrypted_password_protected_pdf_rejection(
    client: TestClient,
    auth_headers: dict,
):
    """
    Verify password-protected / encrypted PDFs are rejected with clear HTTP 400 Bad Request.
    """
    encrypted_pdf = generate_encrypted_pdf_bytes(password="secret123")
    res = client.post(
        "/api/v1/resumes/upload",
        headers=auth_headers,
        files={"file": ("confidential.pdf", encrypted_pdf, "application/pdf")},
    )
    assert res.status_code == 400
    assert "password-protected" in res.json()["detail"].lower() or "encrypted" in res.json()["detail"].lower()


def test_oversized_page_count_pdf_rejection(
    client: TestClient,
    auth_headers: dict,
):
    """
    Verify PDFs exceeding maximum page limit (50 pages) are rejected with HTTP 400 Bad Request.
    """
    oversized_pdf = generate_oversized_page_pdf_bytes(num_pages=51)
    res = client.post(
        "/api/v1/resumes/upload",
        headers=auth_headers,
        files={"file": ("too_long.pdf", oversized_pdf, "application/pdf")},
    )
    assert res.status_code == 400
    assert "exceeds the maximum allowable limit" in res.json()["detail"].lower()


def test_cross_tenant_enumeration_and_tampering_resistance(
    client: TestClient,
    test_user: User,
    auth_headers: dict,
):
    """
    Verify strict multi-tenant isolation:
    User B cannot inspect, match, or delete User A's resumes or job postings.
    All cross-tenant access attempts must return HTTP 404 (preventing ID enumeration).
    """
    # 1. User A creates resources
    resume_res = client.post(
        "/api/v1/resumes/upload",
        headers=auth_headers,
        files={"file": ("user_a_resume.pdf", generate_valid_resume_bytes(), "application/pdf")},
    )
    assert resume_res.status_code == 201
    user_a_resume_id = resume_res.json()["id"]

    job_res = client.post(
        "/api/v1/jobs",
        json={"title": "DevOps Engineer", "company": "Alpha Corp", "raw_text": "Need experienced DevOps engineer with Docker and Kubernetes infrastructure expertise."},
        headers=auth_headers,
    )
    assert job_res.status_code == 201
    user_a_job_id = job_res.json()["id"]

    # 2. Register User B
    user_b_payload = {
        "email": "user_b_tenant@example.com",
        "password": "Password123!",
        "full_name": "Tenant B User",
    }
    reg_res = client.post("/api/v1/auth/register", json=user_b_payload)
    assert reg_res.status_code == 201

    login_res = client.post("/api/v1/auth/login", json={
        "email": user_b_payload["email"],
        "password": user_b_payload["password"],
    })
    assert login_res.status_code == 200
    token_b = login_res.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # 3. User B tries to view User A's resume -> 404 Not Found
    get_res = client.get(f"/api/v1/resumes/{user_a_resume_id}", headers=headers_b)
    assert get_res.status_code == 404

    # 4. User B tries to view User A's job -> 404 Not Found
    job_get_res = client.get(f"/api/v1/jobs/{user_a_job_id}", headers=headers_b)
    assert job_get_res.status_code == 404

    # 5. User B tries to run a match on User A's resume -> 404 Not Found
    # First User B creates their own job
    b_job = client.post(
        "/api/v1/jobs",
        json={"title": "QA Lead", "company": "Beta Corp", "raw_text": "Python testing and automated quality assurance engineering."},
        headers=headers_b,
    ).json()

    match_attempt = client.post(
        "/api/v1/matches",
        json={"resume_id": user_a_resume_id, "job_id": b_job["id"]},
        headers=headers_b,
    )
    assert match_attempt.status_code == 404

    # 6. User B tries to delete User A's resume -> 404 Not Found
    del_res = client.delete(f"/api/v1/resumes/{user_a_resume_id}", headers=headers_b)
    assert del_res.status_code == 404

    # 7. Confirm User A's resume still exists and is intact for User A
    check_a = client.get(f"/api/v1/resumes/{user_a_resume_id}", headers=auth_headers)
    assert check_a.status_code == 200


def test_cascade_delete_integrity_resume_and_matches(
    client: TestClient,
    test_user: User,
    auth_headers: dict,
):
    """
    Verify database cascade behavior:
    Deleting a resume cleanly cascades and removes associated MatchAnalysis records
    without integrity violations or leaving orphaned rows.
    """
    # 1. Upload resume
    resume_res = client.post(
        "/api/v1/resumes/upload",
        headers=auth_headers,
        files={"file": ("to_cascade.pdf", generate_valid_resume_bytes(), "application/pdf")},
    )
    assert resume_res.status_code == 201
    resume_id = resume_res.json()["id"]

    # 2. Create job
    job_res = client.post(
        "/api/v1/jobs",
        json={"title": "Cloud Architect", "company": "Nebula", "raw_text": "Requires Python, Docker, Kubernetes."},
        headers=auth_headers,
    )
    assert job_res.status_code == 201
    job_id = job_res.json()["id"]

    # 3. Create match
    match_res = client.post(
        "/api/v1/matches",
        json={"resume_id": resume_id, "job_id": job_id},
        headers=auth_headers,
    )
    assert match_res.status_code == 201
    match_id = match_res.json()["id"]

    # 4. Generate learning roadmap from match
    roadmap_res = client.post(
        "/api/v1/roadmaps/generate",
        json={"match_id": match_id},
        headers=auth_headers,
    )
    assert roadmap_res.status_code == 201
    roadmap_id = roadmap_res.json()["id"]

    # 5. Delete the resume
    del_res = client.delete(f"/api/v1/resumes/{resume_id}", headers=auth_headers)
    assert del_res.status_code == 200

    # 6. Verify resume is 404
    assert client.get(f"/api/v1/resumes/{resume_id}", headers=auth_headers).status_code == 404

    # 7. Verify match analysis is also 404 (cascaded)
    assert client.get(f"/api/v1/matches/{match_id}", headers=auth_headers).status_code == 404

    # 8. Verify roadmap is still accessible
    roadmap_check = client.get(f"/api/v1/roadmaps/{roadmap_id}", headers=auth_headers)
    assert roadmap_check.status_code == 200


def test_skill_extractor_punctuation_and_term_boundaries():
    """
    Verify skill extraction precision for technical terms containing punctuation
    such as C++, C#, .NET, Node.js, and context-dependent words like Go.
    """
    from app.ml.skill_extractor import skill_extractor

    # 1. Punctuation-rich tech terms
    tech_text = (
        "Experienced software developer skilled in C++, C#, .NET, Node.js, Docker, and PostgreSQL. "
        "Also built frontends with React."
    )
    result = skill_extractor.extract_skills(tech_text)
    flat = result["flat_skills"]

    assert "C++" in flat
    assert "C#" in flat
    assert "ASP.NET" in flat
    assert "Node.js" in flat
    assert "Docker" in flat
    assert "PostgreSQL" in flat
    assert "React" in flat

    # 2. English verb 'go' should not match programming language Go
    verb_text = "We go to work every day and go through the list of project tasks."
    verb_result = skill_extractor.extract_skills(verb_text)
    assert "Go" not in verb_result["flat_skills"]

    # 3. Programming language 'Go' in technical context
    go_text = "Senior Golang backend engineer developing microservices in Go developer role."
    go_result = skill_extractor.extract_skills(go_text)
    assert "Go" in go_result["flat_skills"]


def test_tampered_and_malformed_jwt_tokens(client: TestClient, auth_headers: dict):
    """
    Verify that tampered, malformed, or missing JWT tokens return clean HTTP 401 Unauthorized
    and do not throw unhandled 500 exceptions.
    """
    valid_token = auth_headers["Authorization"].split(" ")[1]

    # 1. Tampered signature
    tampered_headers = {"Authorization": f"Bearer {valid_token[:-6]}abcdef"}
    res1 = client.get("/api/v1/auth/me", headers=tampered_headers)
    assert res1.status_code == 401

    # 2. Non-bearer scheme
    basic_headers = {"Authorization": f"Basic {valid_token}"}
    res2 = client.get("/api/v1/auth/me", headers=basic_headers)
    assert res2.status_code == 401

    # 3. Empty token
    empty_headers = {"Authorization": "Bearer "}
    res3 = client.get("/api/v1/auth/me", headers=empty_headers)
    assert res3.status_code == 401

    # 4. Garbage JWT string
    garbage_headers = {"Authorization": "Bearer not.a.valid.jwt.payload"}
    res4 = client.get("/api/v1/auth/me", headers=garbage_headers)
    assert res4.status_code == 401

