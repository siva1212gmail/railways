#!/bin/sh
# Pre-flight: apply pending migrations BEFORE the app starts, then exec the server.
set -e

echo "[entrypoint] Running database migrations..."
alembic upgrade head

# Railway injects $PORT; default to 8000 locally
echo "[entrypoint] Starting gunicorn (uvicorn workers) on 0.0.0.0:${PORT:-8000}..."
exec gunicorn app.main:app -k uvicorn.workers.UvicornWorker -w 4 --bind "0.0.0.0:${PORT:-8000}"
