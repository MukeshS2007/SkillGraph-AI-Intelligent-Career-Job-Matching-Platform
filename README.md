# SkillGraph AI — Intelligent Career & Job Matching Platform

[![CI Pipeline](https://github.com/MukeshS2007/SkillGraph-AI-Intelligent-Career-Job-Matching-Platform/actions/workflows/ci.yml/badge.svg)](https://github.com/MukeshS2007/SkillGraph-AI-Intelligent-Career-Job-Matching-Platform/actions/workflows/ci.yml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3+-61DAFB.svg?style=flat&logo=react&logoColor=black)](https://react.dev)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4+-38B2AC.svg?style=flat&logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Enabled-2496ED.svg?style=flat&logo=docker&logoColor=white)](https://www.docker.com)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**SkillGraph AI** is an enterprise-grade, full-stack, AI-powered career acceleration and intelligent job matching platform. It bridges the gap between candidate resumes and job descriptions using Natural Language Processing (NLP), hybrid lexical and semantic similarity scoring, explainable skill gap identification, and automated learning roadmap generation with directed acyclic graph (DAG) prerequisite ordering.

---

## Key Features

1. **Secure Authentication & Multi-Tenant Isolation:**
   - Argon2id password hashing and RFC 7519 compliant JSON Web Tokens (JWT).
   - Strict resource ownership checks (`check_resource_ownership`) ensuring zero cross-tenant data leakage.

2. **Resume Parsing & NLP Skill Extraction:**
   - Upload PDF resumes with magic-byte (`%PDF-`), MIME-type, and size validation.
   - Text extraction using PyMuPDF (`fitz`) with ligature cleaning and unicode normalization.
   - Rejection of scanned/textless PDFs and password-protected/encrypted files with DoS protection (>50 page cap).
   - Curated taxonomy skill extraction across 6 categories: Programming Languages, Frameworks & Libraries, Databases & Storage, Cloud & Infrastructure, Machine Learning & AI, and Tools & Methodologies.

3. **Multi-Tier Hybrid Matching Engine:**
   - **Weighted Skill Coverage:** Calculates technical competence against weighted job skill requirements.
   - **TF-IDF Lexical Cosine Similarity:** Computes exact terminology and keyword overlap.
   - **Sentence Transformers Semantic Similarity:** Captures contextual semantics beyond exact keyword matching.
   - **Configurable Dynamic Weights:** Proportional auto-normalization for custom scoring weights.
   - **Non-Hiring Disclaimer:** Transparent, explainable scoring that objectively measures competency overlap rather than predicting subjective hiring outcomes.

4. **Personalized Skill Gap & Learning Roadmap Engine:**
   - Identifies missing skills categorized and prioritized by impact (`HIGH`, `MEDIUM`, `LOW`).
   - Resolves dependencies between skills using DAG topological sorting (e.g. Docker before Kubernetes, Python before Django).
   - Recommends authentic, curated documentation, courses, and real-world capstone projects (no fabricated URLs).
   - Interactive milestone progress tracking with state transitions (`NOT_STARTED`, `IN_PROGRESS`, `COMPLETED`).

5. **Modern SaaS Frontend:**
   - Built with React 18, Vite, and Tailwind CSS.
   - Responsive layouts across desktop, tablet, and mobile.
   - SVG fit score gauge, category breakdown progress bars, skill comparison matrix, interactive dashboard, and user profile settings.

---

## Architecture Overview

```
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/    # REST endpoints: auth, resumes, jobs, matches, roadmaps
│   │   ├── core/                # Security, JWT, config, dependencies
│   │   ├── db/                  # SQLAlchemy 2.0 session and declarative base
│   │   ├── ml/                  # Lexical matcher, semantic matcher, skill extractor, skill graph
│   │   ├── models/              # User, Resume, JobDescription, MatchAnalysis, LearningRoadmap
│   │   ├── schemas/             # Pydantic v2 validation models
│   │   └── services/            # Business logic and tenancy enforcement
│   ├── alembic/                 # Database schema migrations
│   ├── tests/                   # 53 automated unit, integration, and e2e tests
│   └── Dockerfile               # Multi-stage production container
├── frontend/
│   ├── src/
│   │   ├── api/                 # Axios client layer with JWT interceptor
│   │   ├── components/          # Reusable UI components, gauges, layout
│   │   ├── context/             # AuthContext state management
│   │   └── pages/               # Dashboard, Upload, Matching, Gap Analysis, Roadmap, History
│   ├── nginx.conf               # Hardened SPA routing & reverse proxy
│   └── Dockerfile               # Multi-stage Node 20 builder + Nginx runner
├── docker-compose.yml           # PostgreSQL 16 + FastAPI + Nginx/React orchestration
└── .github/workflows/ci.yml     # Automated CI pipeline
```

---

## Quick Start (Docker Compose)

The easiest way to run the full application locally:

### 1. Clone the repository
```bash
git clone https://github.com/MukeshS2007/SkillGraph-AI-Intelligent-Career-Job-Matching-Platform.git
cd SkillGraph-AI-Intelligent-Career-Job-Matching-Platform
```

### 2. Configure Environment Variables
```bash
cp .env.example .env
```
*(Optionally adjust `SECRET_KEY`, `POSTGRES_PASSWORD`, etc.)*

### 3. Launch Services
```bash
docker compose up -d --build
```

### 4. Access the Application
- **Frontend App:** [http://localhost:3000](http://localhost:3000) (or [http://localhost](http://localhost))
- **FastAPI Backend & Interactive Swagger Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check:** [http://localhost:8000/health](http://localhost:8000/health)

---

## Local Development Setup

### Backend (FastAPI)
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --port 8000
```

### Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```

---

## Automated Testing

SkillGraph AI includes a comprehensive test suite covering authentication, multi-tenancy isolation, PDF processing edge cases, ML matching algorithms, and DAG learning roadmap generators.

```bash
# Run all 53 automated tests
python -m pytest backend/tests -v
```

All 53 tests pass with 100% success rate across:
- `test_auth.py` (20 tests)
- `test_resumes.py` (10 tests)
- `test_ml_matching.py` (7 tests)
- `test_qa_audit_edge_cases.py` (8 tests)
- `test_roadmap_recommender.py` (7 tests)
- `test_e2e_workflow.py` (1 complete user workflow)

---

## Deployment & Operations

For complete production deployment documentation including VPS setups, Nginx SSL/TLS configuration with Let's Encrypt, automated PostgreSQL backups, and disaster recovery procedures, please consult:

- [DEPLOYMENT.md](DEPLOYMENT.md) — Fast-Track Deployment Guide

---

## License

This project is licensed under the [MIT License](LICENSE).
