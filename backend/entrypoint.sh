#!/bin/sh
set -e

echo "=== SkillGraph AI Backend Starting ==="

# Run database migrations if alembic configuration exists
if [ -f "alembic.ini" ]; then
    echo "Running database schema migrations..."
    alembic upgrade head || {
        echo "Warning: Alembic upgrade command finished with non-zero exit code. Continuing startup..."
    }
fi

# Ensure storage directory exists
mkdir -p storage/resumes

# Start Gunicorn ASGI server (honors dynamic PORT on Render/Railway/Cloud Run)
LISTEN_PORT="${PORT:-8000}"
echo "Starting Gunicorn with Uvicorn workers on 0.0.0.0:${LISTEN_PORT}..."
exec gunicorn app.main:app \
    --workers "${WORKERS:-2}" \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind "0.0.0.0:${LISTEN_PORT}" \
    --timeout 120 \
    --keep-alive 5 \
    --access-logfile - \
    --error-logfile -
