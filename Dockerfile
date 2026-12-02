# ========================================================
# SkillGraph AI - Root Production Backend Dockerfile
# Allows default root-context Docker builds (e.g. Render)
# to build and run the FastAPI backend in ./backend.
# ========================================================

# Stage 1: Build & Wheel compilation
FROM python:3.11-slim AS builder

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Minimal Production Runtime
FROM python:3.11-slim AS runner

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    ENVIRONMENT=production \
    DEBUG=false \
    WORKERS=1 \
    BACKEND_CORS_ORIGIN_REGEX="^https://.*\.(vercel\.app|netlify\.app|onrender\.com)$"

# Install runtime PostgreSQL client library and curl for healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create dedicated non-root application user
RUN groupadd -g 10001 skillgraph && \
    useradd -u 10001 -g skillgraph -s /bin/bash -m skillgraph

# Copy installed Python packages from builder
COPY --from=builder /install /usr/local

# Copy backend source code
COPY backend /app

# Ensure storage directory exists, strip any CRLF from entrypoint, and set ownership
RUN mkdir -p /app/storage/resumes && \
    sed -i 's/\r$//' /app/entrypoint.sh && \
    chown -R skillgraph:skillgraph /app && \
    chmod +x /app/entrypoint.sh

USER skillgraph

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f "http://localhost:${PORT:-8000}/health" || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
