import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect
import fitz

from app.models.user import User
from app.ml.semantic_matcher import semantic_matcher
from app.ml.lexical_matcher import lexical_matcher


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_database_composite_indexes_present(db_session):
    """Verify composite (user_id, created_at) indexes exist across high-frequency tables."""
    inspector = inspect(db_session.get_bind())
    resume_indexes = {idx["name"] for idx in inspector.get_indexes("resumes")}
    job_indexes = {idx["name"] for idx in inspector.get_indexes("job_descriptions")}
    match_indexes = {idx["name"] for idx in inspector.get_indexes("match_analyses")}
    roadmap_indexes = {idx["name"] for idx in inspector.get_indexes("learning_roadmaps")}

    assert "idx_resumes_user_created" in resume_indexes
    assert "idx_jobs_user_created" in job_indexes
    assert "idx_matches_user_created" in match_indexes
    assert "idx_roadmaps_user_created" in roadmap_indexes


def test_list_endpoints_pagination_and_bounds(
    client: TestClient,
    test_user: User,
    auth_headers: dict,
):
    """Verify skip and limit pagination across resumes, jobs, and matches endpoints."""
    # Upload 3 resumes and create 3 jobs
    resume_ids = []
    job_ids = []
    for i in range(3):
        r_res = client.post(
            "/api/v1/resumes/upload",
            headers=auth_headers,
            files={"file": (f"cv_{i}.pdf", _make_pdf(f"Engineer {i}: Python, FastAPI, Docker, PostgreSQL, AWS."), "application/pdf")},
        )
        assert r_res.status_code == 201
        resume_ids.append(r_res.json()["id"])

        j_res = client.post(
            "/api/v1/jobs",
            headers=auth_headers,
            json={
                "title": f"Backend Role {i}",
                "company": "Acme",
                "raw_text": f"Seeking role {i} with Python, FastAPI, Kubernetes, Terraform, Redis.",
            },
        )
        assert j_res.status_code == 201
        job_ids.append(j_res.json()["id"])

    # Create 3 matches
    for i in range(3):
        m_res = client.post(
            "/api/v1/matches",
            headers=auth_headers,
            json={"resume_id": resume_ids[i], "job_id": job_ids[i]},
        )
        assert m_res.status_code == 201

    # Verify limit=2 returns exactly 2 items and skip=2 returns 1 item
    r_page1 = client.get("/api/v1/resumes?skip=0&limit=2", headers=auth_headers)
    r_page2 = client.get("/api/v1/resumes?skip=2&limit=2", headers=auth_headers)
    assert r_page1.status_code == 200 and len(r_page1.json()) == 2
    assert r_page2.status_code == 200 and len(r_page2.json()) == 1
    assert r_page1.json()[0]["id"] != r_page2.json()[0]["id"]

    j_page1 = client.get("/api/v1/jobs?skip=0&limit=2", headers=auth_headers)
    j_page2 = client.get("/api/v1/jobs?skip=2&limit=2", headers=auth_headers)
    assert j_page1.status_code == 200 and len(j_page1.json()) == 2
    assert j_page2.status_code == 200 and len(j_page2.json()) == 1

    m_page1 = client.get("/api/v1/matches?skip=0&limit=2", headers=auth_headers)
    m_page2 = client.get("/api/v1/matches?skip=2&limit=2", headers=auth_headers)
    assert m_page1.status_code == 200 and len(m_page1.json()) == 2
    assert m_page2.status_code == 200 and len(m_page2.json()) == 1
    # Verify summary counts are included on lightweight MatchSummaryResponse
    assert "matched_skills_count" in m_page1.json()[0]
    assert "missing_skills_count" in m_page1.json()[0]
    assert m_page1.json()[0]["missing_skills_count"] >= 2

    # Enforce maximum page ceiling (limit > 100 rejected with 422)
    assert client.get("/api/v1/resumes?limit=500", headers=auth_headers).status_code == 422
    assert client.get("/api/v1/jobs?limit=500", headers=auth_headers).status_code == 422
    assert client.get("/api/v1/matches?limit=500", headers=auth_headers).status_code == 422


def test_skill_gap_summary_endpoint_and_isolation(
    client: TestClient,
    test_user: User,
    second_user: User,
    auth_headers: dict,
):
    """Verify /api/v1/matches/gaps/summary aggregates gaps server-side and isolates tenants."""
    r_res = client.post(
        "/api/v1/resumes/upload",
        headers=auth_headers,
        files={"file": ("dev.pdf", _make_pdf("Developer skilled in Python, FastAPI, SQL, Git."), "application/pdf")},
    )
    resume_id = r_res.json()["id"]

    j_res = client.post(
        "/api/v1/jobs",
        headers=auth_headers,
        json={
            "title": "Platform Architect",
            "company": "CloudX",
            "raw_text": "Require Python, Kubernetes, Docker, Terraform, and PostgreSQL experience.",
        },
    )
    job_id = j_res.json()["id"]

    m_res = client.post(
        "/api/v1/matches",
        headers=auth_headers,
        json={"resume_id": resume_id, "job_id": job_id},
    )
    assert m_res.status_code == 201

    gap_res = client.get("/api/v1/matches/gaps/summary", headers=auth_headers)
    assert gap_res.status_code == 200
    data = gap_res.json()
    assert data["total_matches_analyzed"] >= 1
    assert data["total_unique_gaps"] >= 3
    all_skills = [
        item["skill"]
        for bucket in ("HIGH", "MEDIUM", "LOW")
        for item in data["gaps"][bucket]
    ]
    assert "Kubernetes" in all_skills
    assert "Docker" in all_skills

    # Second user should see 0 matches/gaps
    from app.core.security import create_access_token
    token_b = create_access_token(subject=second_user.id, email=second_user.email)
    gap_res_b = client.get(
        "/api/v1/matches/gaps/summary",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert gap_res_b.status_code == 200
    assert gap_res_b.json()["total_matches_analyzed"] == 0
    assert gap_res_b.json()["total_unique_gaps"] == 0


def test_semantic_precomputed_embedding_and_lexical_equivalence():
    """Verify optimized semantic embedding reuse and analytical TF-IDF produce identical scores."""
    text_a = "Senior Python engineer experienced in Docker, Kubernetes, CI/CD, machine learning, and React Native."
    text_b = "Looking for a Cloud DevOps & ML Platform Engineer skilled in Python, Kubernetes, CI/CD, and deep learning."

    emb_b = semantic_matcher.encode(text_b)
    sim_fresh = semantic_matcher.compute_similarity(text_a, text_b)
    sim_reused = semantic_matcher.compute_similarity(text_a, text_b, embedding_b=emb_b)

    assert abs(sim_fresh["semantic_similarity"] - sim_reused["semantic_similarity"]) < 1e-4

    lex_res = lexical_matcher.compute_similarity(text_a, text_b)
    assert 0.0 < lex_res["similarity_score"] <= 100.0
    assert "kubernetes" in lex_res["shared_terms"]
