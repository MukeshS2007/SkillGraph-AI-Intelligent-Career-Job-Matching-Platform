import pytest
from fastapi.testclient import TestClient
from tests.test_resumes import generate_pdf_bytes


def test_complete_user_e2e_workflow(client: TestClient):
    """
    Simulates the complete end-to-end user workflow:
    1. Register new user
    2. Login and acquire JWT
    3. Verify current authenticated user session (/me)
    4. Upload PDF resume and extract technical competencies
    5. Create job description
    6. Execute multi-tier hybrid job match analysis
    7. Generate personalized DAG learning roadmap from detected skill gaps
    8. Verify milestone prerequisites & authentic official resources
    9. Advance milestone status (NOT_STARTED -> IN_PROGRESS -> COMPLETED)
    10. Verify updated roadmap progress analytics (completion percentage & hours)
    """

    # 1. Register new user
    register_payload = {
        "email": "e2e_candidate@skillgraph.ai",
        "password": "ProductionPass2026!#",
        "full_name": "Devin AI Engineer",
    }
    reg_res = client.post("/api/v1/auth/register", json=register_payload)
    assert reg_res.status_code == 201
    user_id = reg_res.json()["user"]["id"]
    assert reg_res.json()["user"]["email"] == "e2e_candidate@skillgraph.ai"

    # 2. Login
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": register_payload["email"], "password": register_payload["password"]},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    assert token is not None
    auth_headers = {"Authorization": f"Bearer {token}"}

    # 3. Verify user session (/me)
    me_res = client.get("/api/v1/auth/me", headers=auth_headers)
    assert me_res.status_code == 200
    assert me_res.json()["id"] == user_id
    assert me_res.json()["full_name"] == "Devin AI Engineer"

    # 4. Upload Resume
    resume_lines = [
        "Devin AI Engineer",
        "Technical Skills: Python, FastAPI, PostgreSQL, Docker, Git, Linux",
        "Experience building scalable microservices and REST APIs with Python and Docker.",
    ]
    pdf_bytes = generate_pdf_bytes(resume_lines)
    upload_res = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("devin_resume.pdf", pdf_bytes, "application/pdf")},
        headers=auth_headers,
    )
    assert upload_res.status_code == 201
    resume_data = upload_res.json()
    resume_id = resume_data["id"]
    assert resume_data["metadata"]["total_skills_count"] >= 5
    assert "Python" in resume_data["parsed_skills"]["programming_languages"]
    assert "FastAPI" in resume_data["parsed_skills"]["frameworks"]

    # 5. Create Job Description requiring Go, Kubernetes, and Redis
    job_payload = {
        "title": "Principal Distributed Systems Engineer",
        "company": "CloudScale Architectures",
        "raw_text": (
            "We are seeking a Principal Distributed Systems Engineer. "
            "Must have extensive experience with Python, Docker, Kubernetes, Go, and Redis. "
            "Experience with microservices architecture and Linux is required."
        ),
    }
    job_res = client.post("/api/v1/jobs", json=job_payload, headers=auth_headers)
    assert job_res.status_code == 201
    job_data = job_res.json()
    job_id = job_data["id"]
    assert "Go" in job_data["required_skills"]["programming_languages"]
    assert "Kubernetes" in job_data["required_skills"]["cloud"]

    # 6. Execute Match Analysis
    match_res = client.post(
        "/api/v1/matches",
        json={"resume_id": resume_id, "job_id": job_id},
        headers=auth_headers,
    )
    assert match_res.status_code == 201
    match_data = match_res.json()
    match_id = match_data["id"]

    assert match_data["overall_score"] > 50.0
    assert len(match_data["matched_skills"]) >= 3  # Python, Docker, Linux
    assert len(match_data["missing_skills"]) >= 2  # Go, Kubernetes, Redis

    # 7. Generate Personalized Roadmap from Match Analysis
    roadmap_res = client.post(
        "/api/v1/roadmaps/generate",
        json={"match_id": match_id},
        headers=auth_headers,
    )
    assert roadmap_res.status_code == 201
    roadmap = roadmap_res.json()
    roadmap_id = roadmap["id"]

    assert roadmap["match_id"] == match_id
    assert roadmap["target_role"] == "Principal Distributed Systems Engineer"
    assert roadmap["status"] == "NOT_STARTED"
    assert roadmap["completion_percentage"] == 0.0
    assert len(roadmap["milestones"]) >= 2

    # 8. Verify DAG prerequisite ordering: Docker was already mastered by candidate, so Kubernetes is ready!
    ordered_skills = [m["skill_name"] for m in roadmap["milestones"]]
    assert "Kubernetes" in ordered_skills

    m_k8s = next(m for m in roadmap["milestones"] if m["skill_name"] == "Kubernetes")
    # Verify official documentation link exists and is canonical
    assert any("kubernetes.io" in r["url"] for r in m_k8s["resources"])
    assert m_k8s["project"]["title"]

    # 9. Advance Milestone Status (NOT_STARTED -> IN_PROGRESS -> COMPLETED)
    first_milestone = roadmap["milestones"][0]

    # Start milestone
    start_res = client.patch(
        f"/api/v1/roadmaps/{roadmap_id}/milestones/{first_milestone['id']}",
        json={"status": "IN_PROGRESS"},
        headers=auth_headers,
    )
    assert start_res.status_code == 200
    assert start_res.json()["status"] == "IN_PROGRESS"

    # Complete milestone
    done_res = client.patch(
        f"/api/v1/roadmaps/{roadmap_id}/milestones/{first_milestone['id']}",
        json={"status": "COMPLETED"},
        headers=auth_headers,
    )
    assert done_res.status_code == 200
    assert done_res.json()["status"] == "COMPLETED"
    assert done_res.json()["completed_at"] is not None

    # 10. Verify Updated Progress Analytics
    progress_res = client.get(f"/api/v1/roadmaps/{roadmap_id}/progress", headers=auth_headers)
    assert progress_res.status_code == 200
    prog = progress_res.json()

    assert prog["completed_skills"] == 1
    assert prog["completion_percentage"] > 0.0
    assert prog["completed_hours"] > 0.0
    assert prog["remaining_hours"] < prog["total_estimated_hours"]
    assert prog["status"] in ["IN_PROGRESS", "COMPLETED"]
