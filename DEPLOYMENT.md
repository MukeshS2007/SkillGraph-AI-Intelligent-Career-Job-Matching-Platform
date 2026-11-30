# SkillGraph AI — Production Deployment Guide

A step-by-step operations guide to deploying **SkillGraph AI** with Docker, Docker Compose, PostgreSQL, Alembic migrations, Nginx reverse proxy, and GitHub Actions CI.

---

## 1. Fast-Track Deployment (Docker Compose)

### 1.1 Configure Environment Variables
```bash
cp .env.example .env
```
Edit `.env` and set secure credentials:
- `SECRET_KEY`: Set to a random 64-character string (`openssl rand -hex 32`).
- `DEBUG=false`
- `ENVIRONMENT=production`
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`: Your PostgreSQL credentials.

### 1.2 Start Services
```bash
# Build and run containers in detached mode
docker compose up -d --build
```
This starts:
- **`skillgraph-db`**: PostgreSQL 16 on port 5432 with persistent volume `postgres_data`.
- **`skillgraph-backend`**: FastAPI application on port 8000 running Gunicorn with 4 Uvicorn workers and auto-applying Alembic migrations.
- **`skillgraph-frontend`**: Hardened Nginx container on port 80 serving the React SPA and reverse proxying `/api/` to the backend.

### 1.3 Verify Deployment
```bash
# Verify health check
curl http://localhost/health
curl http://localhost:8000/health

# Check container status
docker compose ps
```

---

## 2. Directory Structure

```
├── .env.example                 # Root environment template
├── .gitignore                   # Production git exclusion rules
├── .dockerignore                # Build context exclusion rules
├── docker-compose.yml           # Multi-container production orchestration
├── docker-compose.dev.yml       # Local development hot-reload override
├── DEPLOYMENT.md                # Deployment reference
├── .github/
│   └── workflows/
│       └── ci.yml               # Automated GitHub Actions CI pipeline
├── backend/
│   ├── Dockerfile               # Multi-stage Python 3.11-slim backend container
│   ├── entrypoint.sh            # In-container migration and Gunicorn startup
│   ├── alembic.ini              # Alembic migration configuration
│   ├── alembic/                 # Alembic migration scripts and versions
│   │   ├── env.py
│   │   └── versions/
│   │       └── 3496ac16b5a4_initial_schema_users_resumes_jobs_.py
│   ├── requirements.txt         # Pinned backend dependencies
│   ├── app/                     # FastAPI core, models, schemas, services, ML
│   └── tests/                   # Pytest test suite (53 passing tests)
├── frontend/
│   ├── Dockerfile               # Multi-stage Node 20 builder + Nginx runner
│   ├── nginx.conf               # Hardened SPA routing & reverse proxy config
│   ├── package.json             # React 18, Vite, Tailwind CSS
│   └── src/                     # React application sources
└── storage/
    └── resumes/                 # Isolated resume storage directory
```

---

## 3. Database Schema Migrations

Alembic manages migrations across SQLite (dev) and PostgreSQL (prod):

```bash
# Apply pending migrations
docker compose exec backend alembic upgrade head

# Create a new migration revision
docker compose exec backend alembic revision --autogenerate -m "describe changes"

# Rollback last migration
docker compose exec backend alembic downgrade -1
```

---

## 4. Continuous Integration (CI)

The GitHub Actions workflow at `.github/workflows/ci.yml` runs on every pull request and push to `main`:
1. Spawns an ephemeral PostgreSQL 16 service container.
2. Lints backend code with `ruff`.
3. Runs Alembic database schema migrations.
4. Executes the complete 53-test suite (`pytest backend/tests -v`).
5. Builds the React frontend bundle (`npm run build`).
6. Validates the Docker Compose configuration (`docker compose config`).
