import pytest
from fastapi.testclient import TestClient

from app.models.user import User
from app.ml.lexical_matcher import lexical_matcher
from app.ml.semantic_matcher import semantic_matcher
from app.ml.skill_matcher import skill_matcher
from app.ml.hybrid_scorer import hybrid_scorer, MatchingConfig
from app.ml.eval_dataset import evaluate_skill_extraction_metrics, compare_baseline_vs_hybrid
from tests.test_resumes import generate_pdf_bytes


def test_lexical_matcher_tfidf():
    text_a = "Senior Python developer experienced in FastAPI, PostgreSQL, and Docker microservices."
    text_b = "Hiring a Python engineer to build FastAPI backends using PostgreSQL and Docker."
    text_unrelated = "Chef specializing in Italian pasta, culinary baking, and kitchen management."

    res_related = lexical_matcher.compute_similarity(text_a, text_b)
    res_unrelated = lexical_matcher.compute_similarity(text_a, text_unrelated)

    assert res_related["similarity_score"] >= 18.0
    assert res_unrelated["similarity_score"] < 5.0
    assert "fastapi" in res_related["shared_terms"]
    assert "postgresql" in res_related["shared_terms"]


def test_semantic_matcher_dense():
    text_a = "Cloud infrastructure engineer orchestrating scalable distributed microservices."
    text_b = "DevOps specialist deploying Kubernetes containers and AWS server architectures."
    text_unrelated = "Gardening expert cultivating organic roses and landscaping botanical parks."

    res_related = semantic_matcher.compute_similarity(text_a, text_b)
    res_unrelated = semantic_matcher.compute_similarity(text_a, text_unrelated)

    # Dense semantic matcher recognizes shared cloud/infra conceptual cluster
    assert res_related["semantic_similarity"] > 60.0
    assert res_unrelated["semantic_similarity"] < 25.0
    assert len(res_related["embedding_a"]) == 32
    assert len(res_related["embedding_b"]) == 32


def test_skill_matcher_weighted_coverage():
    cand_skills = {
        "programming_languages": ["Python", "TypeScript"],
        "frameworks": ["FastAPI", "React"],
        "databases": ["PostgreSQL"],
        "cloud": ["Docker"],
        "machine_learning": [],
        "tools": ["Git"],
    }
    job_skills = {
        "programming_languages": ["Python", "Go"],
        "frameworks": ["FastAPI"],
        "databases": ["PostgreSQL", "Redis"],
        "cloud": ["Docker", "Kubernetes"],
        "machine_learning": [],
        "tools": ["Git", "CI/CD"],
    }

    result = skill_matcher.compare_skills(cand_skills, job_skills)
    assert result["matched_count"] == 5  # Python, FastAPI, PostgreSQL, Docker, Git
    assert result["missing_count"] == 4  # Go, Redis, Kubernetes, CI/CD
    assert 40.0 < result["weighted_coverage_score"] < 80.0

    # Go has weight 1.5 -> HIGH priority
    missing_go = next(m for m in result["missing_skills"] if m["skill"] == "Go")
    assert missing_go["priority"] == "HIGH"

    # Category breakdown is generated
    assert "programming_languages" in result["category_breakdown"]
    assert result["category_breakdown"]["frameworks"]["coverage_pct"] == 100.0


def test_hybrid_scorer_and_disclaimer():
    resume_text = (
        "Senior Python Engineer with 6 years of experience building scalable backend microservices, "
        "REST APIs, and database solutions using FastAPI, PostgreSQL, and Docker."
    )
    job_text = (
        "Seeking a Senior Python Backend Engineer to build scalable web APIs, microservices, "
        "and database systems using FastAPI, PostgreSQL, and Docker."
    )
    cand_skills = {"programming_languages": ["Python"], "frameworks": ["FastAPI"], "databases": ["PostgreSQL"], "cloud": ["Docker"]}
    job_skills = {"programming_languages": ["Python"], "frameworks": ["FastAPI"], "databases": ["PostgreSQL"], "cloud": ["Docker"]}

    report = hybrid_scorer.evaluate_compatibility(
        resume_text=resume_text,
        job_text=job_text,
        resume_skills=cand_skills,
        job_skills=job_skills,
        job_title="Backend Engineer",
    )

    assert report["overall_score"] >= 65.0
    assert report["fit_tier"] in ["Strong Alignment", "Moderate Alignment"]
    assert "disclaimer" in report
    assert "not a prediction of hiring decisions" in report["disclaimer"].lower()


def test_benchmark_dataset_metrics():
    # Evaluate NLP extraction metrics on gold-standard benchmark
    metrics = evaluate_skill_extraction_metrics()
    assert metrics["precision"] >= 0.85
    assert metrics["recall"] >= 0.85
    assert metrics["f1_score"] >= 0.85

    # Evaluate Baseline vs Hybrid comparison
    comparisons = compare_baseline_vs_hybrid()
    assert len(comparisons) > 0

    for comp in comparisons:
        if comp["expected_tier"] == "HIGH":
            # Hybrid model accurately reflects strong match
            assert comp["hybrid_overall_score"] >= 75.0
        elif comp["expected_tier"] == "LOW":
            # Hybrid model accurately penalizes mismatched profiles
            assert comp["hybrid_overall_score"] <= 45.0


def test_job_and_matching_api_flow(
    client: TestClient, test_user: User, second_user: User, auth_headers: dict
):
    # 1. User A creates a target job description
    job_payload = {
        "title": "Senior Python Backend Engineer",
        "company": "Nexus AI",
        "raw_text": (
            "We are hiring a Senior Python Engineer. Must be expert in Python, FastAPI, "
            "PostgreSQL, Redis, and Docker. Experience with AWS and Git required."
        ),
    }
    job_res = client.post("/api/v1/jobs", json=job_payload, headers=auth_headers)
    assert job_res.status_code == 201
    job_id = job_res.json()["id"]
    assert "Python" in job_res.json()["required_skills"]["programming_languages"]
    assert "FastAPI" in job_res.json()["required_skills"]["frameworks"]

    # 2. User A uploads a resume
    resume_lines = [
        "Alex Mercer - Backend Specialist",
        "SKILLS: Python, FastAPI, PostgreSQL, Docker, Git, AWS, Redis",
        "EXPERIENCE: 5 years developing scalable backend APIs and database schemas.",
    ]
    files = {"file": ("Backend_Resume.pdf", generate_pdf_bytes(resume_lines), "application/pdf")}
    resume_res = client.post("/api/v1/resumes/upload", files=files, headers=auth_headers)
    assert resume_res.status_code == 201
    resume_id = resume_res.json()["id"]

    # 3. User A triggers match evaluation
    match_payload = {
        "resume_id": resume_id,
        "job_id": job_id,
        "config": {
            "weight_skill_coverage": 0.50,
            "weight_semantic": 0.35,
            "weight_tfidf": 0.15,
        },
    }
    match_res = client.post("/api/v1/matches", json=match_payload, headers=auth_headers)
    assert match_res.status_code == 201
    match_data = match_res.json()

    assert match_data["overall_score"] > 75.0
    assert match_data["job_title"] == "Senior Python Backend Engineer"
    assert match_data["company"] == "Nexus AI"
    assert len(match_data["matched_skills"]) >= 5
    assert "disclaimer" in match_data
    assert "not a prediction of hiring decisions" in match_data["disclaimer"].lower()
    match_id = match_data["id"]

    # 4. User A lists matches -> 1 entry
    list_res = client.get("/api/v1/matches", headers=auth_headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # 5. User A retrieves single match detail -> 200 OK
    detail_res = client.get(f"/api/v1/matches/{match_id}", headers=auth_headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == match_id

    # 6. User B attempts cross-user access -> 404 Isolated
    from app.core.security import create_access_token
    token_b = create_access_token(subject=second_user.id, email=second_user.email)
    headers_b = {"Authorization": f"Bearer {token_b}"}

    unauthorized_match = client.get(f"/api/v1/matches/{match_id}", headers=headers_b)
    assert unauthorized_match.status_code == 404

    unauthorized_job = client.get(f"/api/v1/jobs/{job_id}", headers=headers_b)
    assert unauthorized_job.status_code == 404


def test_benchmark_metrics_endpoint(client: TestClient, auth_headers: dict):
    res = client.get("/api/v1/matches/evaluation/metrics")
    assert res.status_code == 200
    data = res.json()
    assert "nlp_extraction_metrics" in data
    assert data["nlp_extraction_metrics"]["f1_score"] >= 0.85
    assert "benchmark_comparisons" in data
    assert len(data["benchmark_comparisons"]) > 0
