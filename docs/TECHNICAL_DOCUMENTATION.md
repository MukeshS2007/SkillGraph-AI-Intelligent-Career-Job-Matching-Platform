# SkillGraph AI — Comprehensive Technical Documentation

**Version:** 1.0.0  
**Repository:** [SkillGraph-AI-Intelligent-Career-Job-Matching-Platform](https://github.com/MukeshS2007/SkillGraph-AI-Intelligent-Career-Job-Matching-Platform)  

---

## 1. Project Overview

**SkillGraph AI** is a full-stack career intelligence and job matching platform designed to evaluate technical alignment between candidate resumes and target job descriptions. The system ingests searchable PDF resumes, extracts and normalizes structured technical skills across six engineering domains, scores compatibility using a multi-tier hybrid matching pipeline (Weighted Skill Coverage, Dense Semantic Similarity, and TF-IDF Lexical Similarity), identifies prioritized skill gaps, and generates dependency-ordered learning roadmaps with progress tracking.

---

## 2. Problem Statement

Candidates and technical professionals face three recurring challenges when evaluating job fit and planning upskilling:

1. **Opaque Keyword Filtering:** Simple keyword matching penalizes candidates who use valid technical synonyms (e.g., `k8s` vs. `Kubernetes`, `postgres` vs. `PostgreSQL`, `sklearn` vs. `Scikit-learn`) and fails to distinguish between core programming requirements and peripheral developer tools.
2. **Unexplainable Scores:** Conventional applicant tracking or matching tools frequently produce opaque single-number scores without explaining *why* a candidate matched or failed a requirement, or they imply predictive hiring guarantees without empirical justification.
3. **Unstructured Upskilling Paths:** Identifying a list of missing skills (e.g., `Kubernetes`, `FastAPI`) does not indicate learning order. Attempting advanced infrastructure skills without foundational prerequisites (e.g., `Docker`, `Linux`, `Python`) creates inefficient learning paths.

SkillGraph AI addresses these challenges with transparent, deterministic skill extraction, a configurable multi-tier compatibility formula with an explicit non-hiring disclaimer, and a Directed Acyclic Graph (DAG) prerequisite resolver for personalized learning roadmaps.

---

## 3. System Architecture

SkillGraph AI implements a clean, layered client–server architecture separating presentation, REST API routing, service-layer business logic, ORM persistence, and machine learning / NLP inference.

```mermaid
flowchart TD
    Browser["Client Browser (React 18 SPA)"] -->|HTTP /api/v1| Gateway["Nginx Reverse Proxy / Vite Dev Server"]
    Gateway -->|/api/v1/*| FastAPI["FastAPI Application (backend/app/main.py)"]

    subgraph Backend_Core ["Backend Application Layer"]
        FastAPI --> AuthAPI["Auth Router (/auth)"]
        FastAPI --> ResumeAPI["Resumes Router (/resumes)"]
        FastAPI --> JobAPI["Jobs Router (/jobs)"]
        FastAPI --> MatchAPI["Matches Router (/matches)"]
        FastAPI --> RoadmapAPI["Roadmaps Router (/roadmaps)"]

        AuthAPI --> Services["Service Layer (auth, resume, job, match, roadmap)"]
        ResumeAPI --> Services
        JobAPI --> Services
        MatchAPI --> Services
        RoadmapAPI --> Services
    end

    subgraph ML_NLP_Engine ["ML & NLP Processing Engine (backend/app/ml)"]
        Services --> PDF["PDFParser (PyMuPDF)"]
        Services --> Extractor["TechnicalSkillExtractor (spaCy / Trie Fallback)"]
        Services --> Hybrid["HybridScorer"]
        Hybrid --> Coverage["SkillMatcher (Weighted Coverage)"]
        Hybrid --> Lexical["LexicalMatcher (TF-IDF Cosine)"]
        Hybrid --> Semantic["DenseSemanticMatcher (MiniLM / Cluster Projection)"]
        Services --> Graph["SkillGraphEngine (Kahn's DAG Topological Sort)"]
    end

    subgraph Persistence ["Data & Storage Layer"]
        Services -->|SQLAlchemy 2.0 ORM| DB[("PostgreSQL 16 / SQLite")]
        Services -->|UUID-Sanitized Files| Disk[("Local Storage: storage/resumes/{user_id}/{uuid}.pdf")]
    end
```

### Architectural Separation
- **API Layer (`backend/app/api/v1/endpoints/`):** Request parsing, Pydantic schema validation, pagination parameter bounds (`skip`, `limit`), and HTTP status mapping.
- **Security & Tenancy (`backend/app/core/`):** Argon2id password verification, JWT creation/decoding, and `check_resource_ownership()` multi-tenant guards.
- **Service Layer (`backend/app/services/`):** Database transactions, column-projected summary queries, and orchestration between ORM models and ML components.
- **ML Engine (`backend/app/ml/`):** Stateless, framework-agnostic NLP and scoring modules decoupled from HTTP/ORM concerns.
- **Frontend SPA (`frontend/src/`):** Route-level code-split React 18 application consuming `/api/v1` via Axios interceptors.

---

## 4. Technology Stack

| Layer | Technology | Version / Specification | Purpose |
| :--- | :--- | :--- | :--- |
| **Frontend UI** | React + React Router | `^18.3.1` / `^6.28.0` | Component-driven Single Page Application with `React.lazy` route splitting |
| **Frontend Styling** | Tailwind CSS + Lucide Icons | `^3.4.16` / `^0.468.0` | Responsive SaaS layout, SVG fit gauges, and iconography |
| **Build Tool & Client** | Vite + Axios | `^6.0.1` / `^1.7.9` | Bundling (`manualChunks`) and JWT-authenticated HTTP client |
| **Web Gateway** | Nginx (`nginx:1.27-alpine`) | Production container | Static SPA serving, gzip compression, security headers, `/api/` reverse proxy |
| **Backend Framework** | FastAPI + Gunicorn + Uvicorn | `>=0.110.0` / `>=21.2.0` | Async ASGI API with OpenAPI docs (`/docs`, `/redoc`) |
| **Validation & Settings** | Pydantic v2 + `pydantic-settings` | `>=2.7.0` / `>=2.2.0` | Strict request/response schemas and environment configuration |
| **Database & ORM** | PostgreSQL 16 + SQLAlchemy + Alembic | `==2.0.38` / `>=1.13.0` | Relational persistence, composite indexing, and schema migrations |
| **Authentication** | `argon2-cffi` + `PyJWT` | `>=23.1.0` / `>=2.8.0` | Argon2id password hashing and HS256 JWT bearer tokens |
| **PDF Processing** | PyMuPDF (`fitz` / `pymupdf`) | `>=2.2.0` | Byte-stream PDF validation and page text extraction |
| **NLP & ML** | spaCy + NumPy + Sentence Transformers (optional) | `>=3.8.0` | `PhraseMatcher` / Trie skill extraction, TF-IDF cosine, dense embeddings |
| **Testing & CI** | Pytest + `httpx` + `reportlab` + GitHub Actions | `>=8.1.0` | Unit, integration, QA edge-case, and E2E API testing |

---

## 5. Database Design & ER Diagram

All primary keys are 36-character UUID strings (`String(36)`). Strict multi-tenant isolation is enforced via `user_id` foreign keys with `ondelete="CASCADE"` across user-owned tables and composite `(user_id, created_at)` indexes for paginated chronological queries.

```mermaid
erDiagram
    USERS ||--o{ RESUMES : owns
    USERS ||--o{ JOB_DESCRIPTIONS : creates
    USERS ||--o{ MATCH_ANALYSES : runs
    USERS ||--o{ LEARNING_ROADMAPS : tracks
    RESUMES ||--o{ MATCH_ANALYSES : evaluated_in
    JOB_DESCRIPTIONS ||--o{ MATCH_ANALYSES : target_of
    MATCH_ANALYSES ||--o{ LEARNING_ROADMAPS : seeds_optional
    LEARNING_ROADMAPS ||--o{ ROADMAP_MILESTONES : contains

    USERS {
        string id PK
        string email UK
        string hashed_password
        string full_name
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    RESUMES {
        string id PK
        string user_id FK
        string file_name
        string file_path
        int file_size_bytes
        text raw_text
        json parsed_skills
        json metadata_json
        datetime created_at
        datetime updated_at
    }

    JOB_DESCRIPTIONS {
        string id PK
        string user_id FK
        string title
        string company
        text raw_text
        json required_skills
        json dense_embedding
        datetime created_at
        datetime updated_at
    }

    MATCH_ANALYSES {
        string id PK
        string user_id FK
        string resume_id FK
        string job_id FK
        float overall_score
        float skill_coverage_score
        float semantic_similarity
        float tfidf_similarity
        json matched_skills_json
        json missing_skills_json
        json category_scores_json
        json report_json
        datetime created_at
    }

    LEARNING_ROADMAPS {
        string id PK
        string user_id FK
        string match_id FK
        string title
        string target_role
        int total_skills
        int completed_skills
        float total_estimated_hours
        float completed_hours
        float completion_percentage
        string status
        datetime created_at
        datetime updated_at
    }

    ROADMAP_MILESTONES {
        string id PK
        string roadmap_id FK
        int order_index
        string skill_name
        string category
        string priority
        string difficulty_level
        float estimated_hours
        text why_recommended
        json prerequisites_json
        json resources_json
        json project_json
        string status
        datetime completed_at
        datetime created_at
        datetime updated_at
    }
```

### Database Indexes
- `idx_resumes_user_created` on `resumes (user_id, created_at)`
- `idx_jobs_user_created` on `job_descriptions (user_id, created_at)`
- `idx_matches_user_created` on `match_analyses (user_id, created_at)`
- `idx_roadmaps_user_created` on `learning_roadmaps (user_id, created_at)`
- `idx_milestones_roadmap_order` on `roadmap_milestones (roadmap_id, order_index)`

---

## 6. API Documentation

Base API prefix: `/api/v1` (Interactive OpenAPI docs served at `/docs` and `/redoc`).  
Health endpoint: `GET /health` (returns `status`, `service`, `environment`).

All protected endpoints require an `Authorization: Bearer <jwt_token>` header. Cross-user access attempts return **HTTP 404 Not Found** via `check_resource_ownership()` to prevent resource ID enumeration.

### 6.1 Authentication (`/api/v1/auth`)

| Method | Endpoint | Auth | Description | Status Codes |
| :--- | :--- | :-: | :--- | :--- |
| `POST` | `/auth/register` | Public | Register user (`UserCreate`), hash password with Argon2id, return JWT `Token` | `201`, `400`, `422` |
| `POST` | `/auth/login` | Public | Authenticate via JSON `{email, password}`, return JWT `Token` | `200`, `401`, `403` |
| `POST` | `/auth/login/oauth` | Public | OAuth2 password form login (Swagger UI compatible) | `200`, `401`, `403` |
| `POST` | `/auth/logout` | Bearer | Stateless logout notification to clear client token | `200`, `401` |
| `GET` | `/auth/me` | Bearer | Return authenticated user profile (`UserResponse`) | `200`, `401` |
| `POST` | `/auth/change-password` | Bearer | Verify `current_password` and update to Argon2id-hashed `new_password` | `200`, `400`, `401` |
| `GET` | `/auth/demo-ownership/{resource_owner_id}` | Bearer | Demonstrates resource ownership enforcement (`404` on mismatch) | `200`, `401`, `404` |

### 6.2 Resumes (`/api/v1/resumes`)

| Method | Endpoint | Auth | Description | Query / Body Params |
| :--- | :--- | :-: | :--- | :--- |
| `POST` | `/resumes/upload` | Bearer | Upload `.pdf` file, extract text & skills, store UUID file (`201`) | Multipart `file` (`application/pdf`) |
| `GET` | `/resumes` | Bearer | List paginated `ResumeSummary` records (`200`) | `skip` ($\ge 0$), `limit` (`1..100`, default `20`) |
| `GET` | `/resumes/{resume_id}` | Bearer | Retrieve `ResumeDetailResponse` with text & skills (`200`, `404`) | Path `resume_id` |
| `DELETE` | `/resumes/{resume_id}` | Bearer | Delete resume record and stored PDF file (`200`, `404`) | Path `resume_id` |

### 6.3 Job Descriptions (`/api/v1/jobs`)

| Method | Endpoint | Auth | Description | Query / Body Params |
| :--- | :--- | :-: | :--- | :--- |
| `POST` | `/jobs` | Bearer | Create job, extract required skills, compute `dense_embedding` (`201`) | `JobCreate` (`title`, `company?`, `raw_text` min 20 chars) |
| `GET` | `/jobs` | Bearer | List paginated `JobSummary` records (`200`) | `skip` ($\ge 0$), `limit` (`1..100`, default `20`) |
| `GET` | `/jobs/{job_id}` | Bearer | Retrieve `JobDetailResponse` (`200`, `404`) | Path `job_id` |
| `DELETE` | `/jobs/{job_id}` | Bearer | Delete job description (`200`, `404`) | Path `job_id` |

### 6.4 Matching Engine (`/api/v1/matches`)

| Method | Endpoint | Auth | Description | Query / Body Params |
| :--- | :--- | :-: | :--- | :--- |
| `POST` | `/matches` | Bearer | Execute hybrid matching pipeline & persist `MatchAnalysis` (`201`) | `MatchRequest` (`resume_id`, `job_id`, optional `config` weights) |
| `GET` | `/matches` | Bearer | List paginated `MatchSummaryResponse` (`200`) | `skip` ($\ge 0$), `limit` (`1..100`, default `20`) |
| `GET` | `/matches/gaps/summary` | Bearer | Server-side aggregated missing skills grouped by priority (`200`) | `limit` (`1..100`, default `50`) |
| `GET` | `/matches/{match_id}` | Bearer | Retrieve full `MatchDetailResponse` report (`200`, `404`) | Path `match_id` |
| `DELETE` | `/matches/{match_id}` | Bearer | Delete match analysis record (`200`, `404`) | Path `match_id` |
| `GET` | `/matches/evaluation/metrics` | Public | Return NLP Precision/Recall/F1 & Baseline vs. Hybrid benchmark metrics (`200`) | None |

### 6.5 Learning Roadmaps (`/api/v1/roadmaps`)

| Method | Endpoint | Auth | Description | Query / Body Params |
| :--- | :--- | :-: | :--- | :--- |
| `POST` | `/roadmaps/generate` | Bearer | Generate DAG-ordered roadmap from `match_id` (`201`, `404`) | `RoadmapCreateFromMatch` (`match_id`, `title?`) |
| `POST` | `/roadmaps/custom` | Bearer | Generate DAG-ordered roadmap from explicit `skills` list (`201`) | `RoadmapCreateManual` (`target_role`, `skills`, `known_skills?`, `title?`) |
| `GET` | `/roadmaps` | Bearer | List paginated `RoadmapSummaryResponse` records (`200`) | `skip` ($\ge 0$), `limit` (`1..100`, default `20`) |
| `GET` | `/roadmaps/{roadmap_id}` | Bearer | Retrieve `RoadmapDetailResponse` with ordered milestones (`200`, `404`) | Path `roadmap_id` |
| `PATCH` | `/roadmaps/{roadmap_id}/milestones/{milestone_id}` | Bearer | Transition milestone status (`NOT_STARTED`, `IN_PROGRESS`, `COMPLETED`) (`200`, `404`, `422`) | `MilestoneStatusUpdate` (`status`) |
| `GET` | `/roadmaps/{roadmap_id}/progress` | Bearer | SQL-aggregated `RoadmapProgressResponse` metrics (`200`, `404`) | Path `roadmap_id` |
| `DELETE` | `/roadmaps/{roadmap_id}` | Bearer | Delete learning roadmap (`204`, `404`) | Path `roadmap_id` |

---

## 7. Machine Learning & NLP Methodology

### 7.1 PDF Ingestion & Security Validation (`backend/app/ml/pdf_parser.py`)
1. **Pre-parse File Validation:** Rejects 0-byte uploads, enforces `MAX_UPLOAD_SIZE_BYTES` (default 5 MB in `config.py`, 10 MB in `.env.example`), enforces `.pdf` extension and `application/pdf` MIME type, and checks for the `%PDF-` magic header within the first 1024 bytes.
2. **Structural & DoS Protections:** Rejects password-protected/encrypted PDFs (`doc.needs_pass`) and documents exceeding `MAX_RESUME_PAGES = 50` with HTTP 400. Rejects scanned/image-only PDFs (< 30 characters or < 5 words) with HTTP 422.
3. **Text Cleaning:** Normalizes Unicode ligatures (`ﬁ`, `ﬂ`, smart quotes, dashes, non-breaking spaces) via a single `str.translate` pass, strips null bytes and control characters, and collapses excessive newlines.

### 7.2 Technical Skill Extraction (`backend/app/ml/skill_extractor.py`, `taxonomy.py`)
- **Curated Taxonomy:** Contains **96 canonical technical skills** with normalized aliases across 6 categories:
  - `programming_languages` (20 skills, e.g., Python, TypeScript, Go, C++, C#, SQL)
  - `frameworks` (17 skills, e.g., FastAPI, React, Django, Next.js, ASP.NET, Node.js)
  - `databases` (12 skills, e.g., PostgreSQL, MongoDB, Redis, Elasticsearch)
  - `cloud` (15 skills, e.g., AWS, Docker, Kubernetes, Terraform, CI/CD)
  - `machine_learning` (16 skills, e.g., PyTorch, TensorFlow, Scikit-learn, LLMs, RAG)
  - `tools` (16 skills, e.g., Git, REST API, Microservices, Kafka, Celery)
- **Dual Matching Engine:** Uses `spacy.matcher.PhraseMatcher` (`attr="LOWER"`) on supported Python runtimes (`< 3.14`), and seamlessly uses a Trie-based `PurePythonPhraseMatcher` preserving punctuation tokens (`c++`, `c#`, `.net`, `ci/cd`, `node.js`) when spaCy native extensions are disabled or unavailable. Includes context disambiguation (`_GO_CONTEXT_RE`) to prevent the English verb `"go"` from falsely matching the `"Go"` programming language.

### 7.3 Hybrid Compatibility Scoring (`backend/app/ml/hybrid_scorer.py`)
The overall compatibility index $S_{\text{overall}} \in [0, 100]$ combines three complementary signals with configurable weights (auto-normalized proportionally if custom weights do not sum to `1.0`):

$$S_{\text{overall}} = w_{\text{cov}} S_{\text{cov}} + w_{\text{sem}} S_{\text{sem}} + w_{\text{lex}} S_{\text{lex}}$$

Default weights: $w_{\text{cov}} = 0.50$, $w_{\text{sem}} = 0.35$, $w_{\text{lex}} = 0.15$.

1. **Weighted Skill Coverage ($S_{\text{cov}}$, `skill_matcher.py`):**
   Computes earned weight over required job skills using category multipliers: `programming_languages: 1.5`, `frameworks: 1.3`, `databases: 1.2`, `cloud: 1.2`, `machine_learning: 1.2`, `tools: 1.0`. Assigns `HIGH` priority to gaps with weight $\ge 1.3$, `MEDIUM` to $1.1 - 1.29$, and `LOW` to $< 1.1$.
2. **Dense Semantic Similarity ($S_{\text{sem}}$, `semantic_matcher.py`):**
   Uses `SentenceTransformer("all-MiniLM-L6-v2")` when available on Python `< 3.14`, with a zero-dependency **32-dimensional harmonic projection fallback** over 8 domain `SEMANTIC_CLUSTERS` (Backend/Distributed Systems, Frontend/UI, Cloud/DevOps, Databases/Data Engineering, ML/AI, Security/Reliability, Software Engineering/Agile, Mobile). Precomputed `JobDescription.dense_embedding` vectors stored in the database are reused during matching, and repeated text encodings use a bounded `lru_cache(maxsize=256)`.
3. **TF-IDF Lexical Cosine Similarity ($S_{\text{lex}}$, `lexical_matcher.py`):**
   Computes unigram + bigram (`ngram_range=(1, 2)`) cosine similarity with sublinear term frequency ($1 + \ln(\text{tf})$) and analytical smooth IDF over $N = 2$ documents ($\text{IDF}_{\text{shared}} = 1.0$, $\text{IDF}_{\text{unique}} = \ln(1.5) + 1.0$).

**Fit Tiers & Disclaimer:**
- $\ge 80$: *Strong Alignment* | $60 - 79.99$: *Moderate Alignment* | $40 - 59.99$: *Developing Alignment* | $< 40$: *Low Alignment*.
- Every report includes `DISCLAIMER_TEXT` stating that the score measures technical competency overlap and is **not** a prediction of hiring decisions or job offer probability.

### 7.4 Prerequisite DAG Learning Roadmap Engine (`backend/app/ml/skill_graph.py`)
- Models **20 core skills** in `SKILL_METADATA` with explicit prerequisites, difficulty levels, estimated study hours, real documentation/course URLs, and practical capstone project specs.
- Injects missing transitive prerequisites not present in the candidate's parsed skills (`get_all_ancestors`) and schedules milestones via **Kahn's priority topological sort**, ordering ready skills by `(-importance_score, skill_name)` where importance combines priority weight (`HIGH: 300`, `MEDIUM: 150`, `LOW: 50`), category weight, and difficulty adjustment.

---

## 8. Evaluation & Benchmark Results

### 8.1 NLP Extraction & Matching Quality (`backend/app/ml/eval_dataset.py`)
Evaluated deterministically against gold-standard labelled profiles (`BENCHMARK_PROFILES` and `BENCHMARK_JOBS`):

- **NLP Skill Extraction Metrics:**
  - **Precision:** `0.9444` (`TP = 34`, `FP = 2`)
  - **Recall:** `1.0000` (`FN = 0`)
  - **F1 Score:** `0.9714`

- **Baseline (TF-IDF Only) vs. Hybrid Multi-Tier Model:**

| Candidate Profile | Target Job | Expected Tier | Baseline TF-IDF | Hybrid Score | Assigned Fit Tier |
| :--- | :--- | :---: | :---: | :---: | :--- |
| Senior Python Backend Engineer | Senior Python / Cloud Architect | `HIGH` | `19.80` | `85.23` | Strong Alignment |
| Lead Frontend Engineer | Senior Python / Cloud Architect | `LOW` | `2.63` | `8.57` | Low Alignment |
| ML & NLP Specialist | Senior Python / Cloud Architect | `MODERATE` | `5.90` | `42.66` | Developing Alignment |
| Senior Python Backend Engineer | Senior React / TypeScript Dev | `LOW` | `3.24` | `13.69` | Low Alignment |
| Lead Frontend Engineer | Senior React / TypeScript Dev | `HIGH` | `16.73` | `87.29` | Strong Alignment |
| ML & NLP Specialist | Senior React / TypeScript Dev | `LOW` | `0.00` | `2.18` | Low Alignment |

### 8.2 System Performance Benchmarks (Before vs. After Optimization)
Measured against a seeded database of 50 resumes, 50 jobs, 100 matches, and 10 roadmaps (10 milestones each):

| Component / Endpoint | Baseline Mean | Optimized (Cold) | Optimized (Warm Cache) |
| :--- | :---: | :---: | :---: |
| `PDFParser.extract_text_from_bytes` (3-page PDF) | `4.155 ms` | `1.882 ms` | — |
| `TechnicalSkillExtractor.extract_skills` | `0.270 ms` | `0.169 ms` | — |
| `DenseSemanticMatcher.encode` | `8.550 ms` | `0.209 ms` | `0.001 ms` |
| `LexicalMatcher.compute_similarity` | `0.909 ms` | `0.291 ms` | `0.021 ms` |
| `HybridScorer.evaluate_compatibility` | `17.183 ms` | `0.663 ms` | `0.132 ms` |
| `DB Service get_user_matches` | `17.901 ms` | `1.711 ms` | — |
| `API GET /api/v1/matches?skip=0&limit=5` | `31.309 ms` (`38,321 B`) | `11.580 ms` (`1,986 B`) | — |
| Frontend Vite Bundle (entry JS) | `342.00 kB` (`100.83 kB` gz) | `14.79 kB` (`5.34 kB` gz) + lazy chunks | — |

---

## 9. Setup Instructions (Local Development)

### Prerequisites
- Python `3.11+`
- Node.js `20+` and `npm`
- Docker & Docker Compose (optional, for containerized PostgreSQL/full stack)

### Option A: Docker Compose (Recommended)
```bash
cp .env.example .env
docker compose up -d --build
```
- Frontend Gateway: `http://localhost:3000` (or `http://localhost`)
- Backend Swagger Docs: `http://localhost:8000/docs`

### Option B: Manual Local Setup
1. **Backend:**
   ```bash
   cd backend
   python -m venv .venv
   # Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   alembic upgrade head
   uvicorn app.main:app --reload --port 8000
   ```
2. **Frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Vite serves on `http://localhost:3000` and proxies `/api` requests to `http://127.0.0.1:8000`.

---

## 10. Testing Strategy

Automated tests run against an isolated in-memory SQLite database (`sqlite:///:memory:` in `backend/tests/conftest.py`) with per-test table resets and dependency-injected FastAPI `TestClient`.

| Test Suite | Tests | Scope Covered |
| :--- | :-: | :--- |
| `backend/tests/test_auth.py` | 20 | Registration, duplicate email rejection, password complexity rules, JSON & OAuth login, expired/invalid JWTs, password changes, tenant isolation |
| `backend/tests/test_resumes.py` | 10 | Valid PDF ingestion, scanned/textless PDF rejection (`422`), corrupt/0-byte/fake-header/wrong-MIME rejections (`400`), multi-tenant isolation & deletion cleanup |
| `backend/tests/test_ml_matching.py` | 7 | TF-IDF lexical matcher, dense semantic matcher, weighted coverage, disclaimer enforcement, benchmark evaluation metrics, matching API flow |
| `backend/tests/test_roadmap_recommender.py` | 7 | Prerequisite injection, DAG topological ordering, mastered skill filtering, priority ranking, authentic resource URLs, milestone state transitions |
| `backend/tests/test_qa_audit_edge_cases.py` | 8 | Custom weight normalization & zero-weight `422`, 0-skill job schema consistency, encrypted PDF & >50-page PDF rejections, cascade deletes, punctuation terms (`C++`, `C#`, `ASP.NET`, `Node.js`), tampered JWTs |
| `backend/tests/test_performance_optimizations.py` | 4 | Composite DB index presence, `skip`/`limit` pagination & `limit<=100` bounds, `/matches/gaps/summary` tenant isolation, semantic/lexical optimization equivalence |
| `backend/tests/test_e2e_workflow.py` | 1 | Complete workflow: register $\rightarrow$ login $\rightarrow$ upload resume $\rightarrow$ create job $\rightarrow$ run match $\rightarrow$ generate roadmap $\rightarrow$ advance milestones $\rightarrow$ verify progress |
| **Total** | **57** | **57 / 57 Passing (100%) via `python -m pytest -v`** |

---

## 11. Production Deployment & CI/CD

- **Containerization:**
  - `backend/Dockerfile`: Multi-stage `python:3.11-slim` build running as non-root user `skillgraph` (`UID 10001`), executing `alembic upgrade head` via `backend/entrypoint.sh` before starting Gunicorn with 4 `UvicornWorker` processes.
  - `frontend/Dockerfile` + `frontend/nginx.conf`: Multi-stage `node:20-alpine` build served by `nginx:1.27-alpine` with `try_files` SPA fallback, `/api/` reverse proxy to `backend:8000`, `client_max_body_size 12M`, security headers (`X-Frame-Options`, `X-Content-Type-Options`, CSP), and gzip compression.
- **Database Migrations:** Managed via Alembic (`backend/alembic/`) supporting both initial table DDL (`3496ac16b5a4`) and composite index upgrades (`43822ce66cd6`). Legacy `postgres://` URLs are normalized to `postgresql://` in `Settings.assemble_db_connection`.
- **CI Pipeline (`.github/workflows/ci.yml`):** Automatically runs `ruff check backend/app`, `alembic upgrade head` against an ephemeral `postgres:16-alpine` service, `pytest backend/tests`, `npm run build` in `frontend/`, and `docker compose config --quiet` on pushes and pull requests to `main`, `master`, and `develop`.
- **Operations Reference:** Detailed VPS, Let's Encrypt TLS, and PostgreSQL backup instructions are located in `DEPLOYMENT.md`.

---

## 12. Current Limitations

1. **No OCR for Scanned PDFs:** `PDFParser` requires searchable text streams and rejects image-only or scanned resumes with HTTP 422 rather than running OCR (e.g., Tesseract).
2. **Static Skill Taxonomy & Roadmap Catalog:** `SKILLS_TAXONOMY` contains 96 predefined technical skills and `SKILL_METADATA` contains rich prerequisite/project metadata for 20 core skills; skills outside `SKILL_METADATA` fall back to generic `devdocs.io` references without inferred DAG prerequisites.
3. **Stateless JWT Logout:** `POST /api/v1/auth/logout` instructs the client to discard its token; there is no server-side token revocation blocklist or refresh-token rotation before the 60-minute `exp` window elapses.
4. **Local Disk File Storage:** Uploaded PDFs are persisted to local filesystem volumes (`storage/resumes/{user_id}/{uuid}.pdf`), requiring shared volume mounts if scaling backend containers horizontally across multiple hosts.
5. **Runtime Fallback for Sentence Transformers / spaCy:** On Python `>= 3.14` or environments without `sentence-transformers` / `spacy` installed, the engine uses the 32-dimensional domain cluster projection and Trie `PurePythonPhraseMatcher` fallbacks rather than neural transformer embeddings.
6. **Frontend Automated Unit Tests:** Automated test coverage (`57` pytest cases) currently focuses on backend APIs, ML pipelines, DB integrity, and full-stack flows via FastAPI `TestClient`; frontend validation relies on Vite production compilation (`npm run build`) rather than browser/DOM unit tests.

---

## 13. Future Enhancements

1. **Object Storage Integration:** Offload `ResumeService._save_file_securely` to S3-compatible storage (AWS S3 / MinIO) for stateless multi-replica horizontal scaling.
2. **OCR Pipeline Fallback:** Integrate Tesseract or cloud document OCR as a secondary path when `PDFParser` detects scanned image resumes.
3. **Refresh Tokens & Redis Revocation List:** Introduce short-lived access tokens paired with HTTP-only refresh tokens and Redis-backed token revocation on logout/password change.
4. **Database-Backed Taxonomy & Admin Curation:** Move `SKILLS_TAXONOMY` and `SKILL_METADATA` into PostgreSQL tables so new frameworks, aliases, and prerequisite edges can be updated without code deployments.
5. **Asynchronous Job Queue for Heavy ML/PDF Workloads:** Offload large transformer inference or batch matching requests to background workers (e.g., Celery + Redis) with WebSocket or SSE progress updates.
6. **Frontend Automated Testing (Vitest + Playwright):** Add component unit tests and headless browser E2E tests in GitHub Actions alongside the existing backend `pytest` pipeline.
