import pytest
from urllib.parse import urlparse
from fastapi.testclient import TestClient

from app.models.user import User
from app.core.security import create_access_token
from app.ml.skill_graph import skill_graph_engine, SKILL_METADATA
from tests.test_resumes import generate_pdf_bytes


TRUSTED_RESOURCE_DOMAINS = {
    "docs.python.org",
    "fastapi.tiangolo.com",
    "docs.docker.com",
    "kubernetes.io",
    "minikube.sigs.k8s.io",
    "www.postgresql.org",
    "pgexercises.com",
    "www.w3schools.com",
    "sqlbolt.com",
    "react.dev",
    "www.typescriptlang.org",
    "www.totaltypescript.com",
    "developer.mozilla.org",
    "javascript.info",
    "go.dev",
    "redis.io",
    "university.redis.com",
    "git-scm.com",
    "docs.github.com",
    "scikit-learn.org",
    "developers.google.com",
    "pytorch.org",
    "course.fast.ai",
    "huggingface.co",
    "aws.amazon.com",
    "ubuntu.com",
    "linuxjourney.com",
    "www.freecodecamp.org",
    "devdocs.io",
}


def test_skill_graph_prerequisites_and_dag_ordering():
    """
    Verifies that the skill graph topological scheduler strictly enforces prerequisite order:
    Linux -> Docker -> Kubernetes
    Python -> FastAPI
    """
    missing = [
        {"skill": "Kubernetes", "priority": "HIGH", "category": "cloud"},
        {"skill": "Docker", "priority": "HIGH", "category": "cloud"},
        {"skill": "Linux", "priority": "MEDIUM", "category": "cloud"},
        {"skill": "FastAPI", "priority": "HIGH", "category": "frameworks"},
        {"skill": "Python", "priority": "HIGH", "category": "programming_languages"},
    ]

    roadmap = skill_graph_engine.generate_roadmap(missing_skills=missing, target_role="DevOps & Backend Lead")
    ordered_skills = [m["skill_name"] for m in roadmap["milestones"]]

    # Linux must precede Docker, and Docker must precede Kubernetes
    idx_linux = ordered_skills.index("Linux")
    idx_docker = ordered_skills.index("Docker")
    idx_k8s = ordered_skills.index("Kubernetes")
    assert idx_linux < idx_docker < idx_k8s

    # Python must precede FastAPI
    idx_python = ordered_skills.index("Python")
    idx_fastapi = ordered_skills.index("FastAPI")
    assert idx_python < idx_fastapi


def test_candidate_known_skills_satisfaction():
    """
    If candidate already has Python, the engine recognizes the prerequisite as fulfilled
    and doesn't block FastAPI.
    """
    missing = [
        {"skill": "FastAPI", "priority": "HIGH", "category": "frameworks"},
        {"skill": "PostgreSQL", "priority": "HIGH", "category": "databases"},
    ]
    candidate_skills = {
        "programming_languages": ["Python", "SQL"],
    }

    roadmap = skill_graph_engine.generate_roadmap(
        missing_skills=missing,
        candidate_skills=candidate_skills,
        target_role="Backend Developer",
    )

    milestones = roadmap["milestones"]
    fastapi_m = next(m for m in milestones if m["skill_name"] == "FastAPI")

    # Python prerequisite should be marked as already mastered
    py_prereq = next(p for p in fastapi_m["prerequisites"] if p["skill"] == "Python")
    assert py_prereq["already_mastered"] is True

    # PostgreSQL prerequisite SQL should be marked as already mastered
    psql_m = next(m for m in milestones if m["skill_name"] == "PostgreSQL")
    sql_prereq = next(p for p in psql_m["prerequisites"] if p["skill"] == "SQL")
    assert sql_prereq["already_mastered"] is True


def test_priority_ranking_impact():
    """
    Among independent skills with zero prerequisites, a HIGH priority skill
    should be scheduled ahead of a LOW priority skill.
    """
    missing = [
        {"skill": "Git", "priority": "LOW", "category": "tools"},
        {"skill": "Go", "priority": "HIGH", "category": "programming_languages"},
    ]

    roadmap = skill_graph_engine.generate_roadmap(missing_skills=missing, target_role="Systems Engineer")
    ordered_skills = [m["skill_name"] for m in roadmap["milestones"]]

    assert ordered_skills.index("Go") < ordered_skills.index("Git")


def test_authentic_resources_and_no_fabricated_urls():
    """
    Validates that recommendations avoid fabricated or dead links, utilizing canonical
    official documentation and reputable platforms.
    """
    for skill_name, data in SKILL_METADATA.items():
        resources = data.get("resources", [])
        assert len(resources) >= 1, f"Skill {skill_name} must have at least 1 curated resource"

        for r in resources:
            url = r["url"]
            assert url.startswith("https://"), f"URL {url} for skill {skill_name} must use HTTPS"
            parsed = urlparse(url)
            assert parsed.netloc in TRUSTED_RESOURCE_DOMAINS, f"Resource URL {url} uses untrusted domain: {parsed.netloc}"
            assert r["title"] and r["description"]

        project = data.get("project")
        assert project is not None
        assert project["title"]
        assert project["description"]
        assert project["deliverable"]
        assert len(project["tech_stack"]) >= 1


def test_roadmap_creation_and_state_machine_progress(client: TestClient, test_user: User, auth_headers: dict):
    """
    Tests roadmap creation, status transitions, hours tracking, and milestone completion.
    """
    create_payload = {
        "target_role": "Full Stack Engineer",
        "skills": [
            {"skill": "Python", "priority": "HIGH", "category": "programming_languages"},
            {"skill": "FastAPI", "priority": "HIGH", "category": "frameworks"},
            {"skill": "Docker", "priority": "MEDIUM", "category": "cloud"},
        ],
        "known_skills": ["Linux"],
        "title": "My Backend Mastery Path",
    }

    res = client.post("/api/v1/roadmaps/custom", json=create_payload, headers=auth_headers)
    assert res.status_code == 201
    data = res.json()

    roadmap_id = data["id"]
    assert data["title"] == "My Backend Mastery Path"
    assert data["status"] == "NOT_STARTED"
    assert data["completion_percentage"] == 0.0
    assert len(data["milestones"]) == 3

    m_python = next(m for m in data["milestones"] if m["skill_name"] == "Python")
    m_fastapi = next(m for m in data["milestones"] if m["skill_name"] == "FastAPI")
    m_docker = next(m for m in data["milestones"] if m["skill_name"] == "Docker")

    # 1. Update Python to IN_PROGRESS
    res_prog = client.patch(
        f"/api/v1/roadmaps/{roadmap_id}/milestones/{m_python['id']}",
        json={"status": "IN_PROGRESS"},
        headers=auth_headers,
    )
    assert res_prog.status_code == 200
    assert res_prog.json()["status"] == "IN_PROGRESS"

    # Check roadmap progress endpoint
    prog_res = client.get(f"/api/v1/roadmaps/{roadmap_id}/progress", headers=auth_headers)
    assert prog_res.status_code == 200
    p_data = prog_res.json()
    assert p_data["status"] == "IN_PROGRESS"
    assert p_data["in_progress_skills"] == 1
    assert p_data["completed_skills"] == 0
    assert p_data["completion_percentage"] == 0.0

    # 2. Complete Python
    res_done_py = client.patch(
        f"/api/v1/roadmaps/{roadmap_id}/milestones/{m_python['id']}",
        json={"status": "COMPLETED"},
        headers=auth_headers,
    )
    assert res_done_py.status_code == 200
    assert res_done_py.json()["completed_at"] is not None

    prog_res = client.get(f"/api/v1/roadmaps/{roadmap_id}/progress", headers=auth_headers)
    p_data = prog_res.json()
    assert p_data["completed_skills"] == 1
    assert p_data["completion_percentage"] == round((1 / 3) * 100.0, 1)
    assert p_data["completed_hours"] == 25.0
    assert p_data["remaining_hours"] > 0.0

    # 3. Complete remaining milestones (FastAPI and Docker)
    client.patch(
        f"/api/v1/roadmaps/{roadmap_id}/milestones/{m_fastapi['id']}",
        json={"status": "COMPLETED"},
        headers=auth_headers,
    )
    client.patch(
        f"/api/v1/roadmaps/{roadmap_id}/milestones/{m_docker['id']}",
        json={"status": "COMPLETED"},
        headers=auth_headers,
    )

    final_prog = client.get(f"/api/v1/roadmaps/{roadmap_id}/progress", headers=auth_headers)
    f_data = final_prog.json()
    assert f_data["status"] == "COMPLETED"
    assert f_data["completed_skills"] == 3
    assert f_data["completion_percentage"] == 100.0
    assert f_data["remaining_hours"] == 0.0


def test_generate_roadmap_from_match_analysis_flow(client: TestClient, test_user: User, auth_headers: dict):
    """
    Tests end-to-end integration:
    Upload Resume -> Create Job -> Run Match Analysis -> Generate Personalized Roadmap
    """
    # 1. Upload Resume
    resume_text = "Junior Python Developer with experience in SQL, HTML, CSS, and Git."
    pdf_bytes = generate_pdf_bytes(resume_text)
    upload_res = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("candidate_profile.pdf", pdf_bytes, "application/pdf")},
        headers=auth_headers,
    )
    assert upload_res.status_code == 201
    resume_id = upload_res.json()["id"]

    # 2. Create Job
    job_payload = {
        "title": "Full Stack Web Engineer",
        "company": "TechFlow Innovations",
        "raw_text": "Looking for a full stack engineer proficient in Python, FastAPI, React, and PostgreSQL.",
    }
    job_res = client.post("/api/v1/jobs", json=job_payload, headers=auth_headers)
    assert job_res.status_code == 201
    job_id = job_res.json()["id"]

    # 3. Run Match Analysis
    match_res = client.post(
        "/api/v1/matches",
        json={"resume_id": resume_id, "job_id": job_id},
        headers=auth_headers,
    )
    assert match_res.status_code == 201
    match_id = match_res.json()["id"]
    missing_skills = match_res.json()["missing_skills"]
    assert len(missing_skills) >= 1  # FastAPI, React, PostgreSQL missing

    # 4. Generate Personalized Roadmap from Match
    roadmap_res = client.post(
        "/api/v1/roadmaps/generate",
        json={"match_id": match_id},
        headers=auth_headers,
    )
    assert roadmap_res.status_code == 201
    roadmap_data = roadmap_res.json()
    assert roadmap_data["match_id"] == match_id
    assert roadmap_data["target_role"] == "Full Stack Web Engineer"
    assert len(roadmap_data["milestones"]) >= 1

    # Verify roadmap in user's roadmap list
    list_res = client.get("/api/v1/roadmaps", headers=auth_headers)
    assert list_res.status_code == 200
    assert any(r["id"] == roadmap_data["id"] for r in list_res.json())


def test_roadmap_multi_tenant_isolation(
    client: TestClient,
    test_user: User,
    second_user: User,
    auth_headers: dict,
):
    """
    Verifies strict multi-tenant isolation:
    User B cannot read, update, or delete User A's learning roadmap.
    """
    token_b = create_access_token(subject=second_user.id, email=second_user.email)
    headers_b = {"Authorization": f"Bearer {token_b}"}

    create_res = client.post(
        "/api/v1/roadmaps/custom",
        json={
            "target_role": "Data Scientist",
            "skills": [{"skill": "Python", "priority": "HIGH", "category": "programming_languages"}],
        },
        headers=auth_headers,
    )
    assert create_res.status_code == 201
    roadmap_a = create_res.json()
    roadmap_id = roadmap_a["id"]
    milestone_id = roadmap_a["milestones"][0]["id"]

    # User B attempts to read User A's roadmap
    get_res = client.get(f"/api/v1/roadmaps/{roadmap_id}", headers=headers_b)
    assert get_res.status_code == 404

    # User B attempts to update milestone
    patch_res = client.patch(
        f"/api/v1/roadmaps/{roadmap_id}/milestones/{milestone_id}",
        json={"status": "COMPLETED"},
        headers=headers_b,
    )
    assert patch_res.status_code == 404

    # User B attempts to read progress
    prog_res = client.get(f"/api/v1/roadmaps/{roadmap_id}/progress", headers=headers_b)
    assert prog_res.status_code == 404

    # User B attempts to delete User A's roadmap
    del_res = client.delete(f"/api/v1/roadmaps/{roadmap_id}", headers=headers_b)
    assert del_res.status_code == 404

    # User A successfully deletes their own roadmap
    del_res_a = client.delete(f"/api/v1/roadmaps/{roadmap_id}", headers=auth_headers)
    assert del_res_a.status_code == 204
