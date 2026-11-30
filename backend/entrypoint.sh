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

# Start Gunicorn ASGI server
echo "Starting Gunicorn with Uvicorn workers on 0.0.0.0:8000..."
exec gunicorn app.main:app \
    --workers "${WORKERS:-4}" \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --timeout 120 \
    --keep-alive 5 \
    --access-logfile - \
    --error-logfile -
