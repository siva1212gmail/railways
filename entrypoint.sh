#!/bin/sh
# Pre-flight checks + migrations, then exec the server.
# Design goal: NEVER crash-loop the deployment. Missing config => loud warnings,
# the API still boots so /docs and /health are reachable for debugging.
set -e

echo "[entrypoint] ===== Pre-flight configuration check ====="

# --- DATABASE_URL ---
if [ -z "$DATABASE_URL" ]; then
    echo "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
    echo "[entrypoint] WARNING: DATABASE_URL is NOT set."
    echo "[entrypoint] The API will start, but ALL database endpoints will fail."
    echo "[entrypoint] Fix in Railway: your service > Variables > add:"
    echo '[entrypoint]   DATABASE_URL = ${{Postgres.DATABASE_URL}}'
    echo "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
else
    echo "[entrypoint] DATABASE_URL is set."
fi

# --- JWT_SECRET ---
if [ -z "$JWT_SECRET" ] || [ "$JWT_SECRET" = "dev-only-secret-change-me-with-at-least-32-bytes" ]; then
    echo "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
    echo "[entrypoint] WARNING: JWT_SECRET is missing or uses the public dev default."
    echo "[entrypoint] Auth tokens are NOT secure. Set a strong random value:"
    echo "[entrypoint]   python -c \"import secrets; print(secrets.token_hex(32))\""
    echo "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
else
    echo "[entrypoint] JWT_SECRET is set."
fi

# --- Migrations (guarded: failure must not kill the container) ---
echo "[entrypoint] Running database migrations..."
if alembic upgrade head; then
    echo "[entrypoint] Migrations applied successfully."
else
    echo "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
    echo "[entrypoint] WARNING: migrations FAILED (unreachable/misconfigured DB?)."
    echo "[entrypoint] Starting the API anyway - fix DATABASE_URL and redeploy."
    echo "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
fi

# Railway injects $PORT; default to 8000 locally
echo "[entrypoint] Starting gunicorn (uvicorn workers) on 0.0.0.0:${PORT:-8000}..."
exec gunicorn app.main:app -k uvicorn.workers.UvicornWorker -w 4 --bind "0.0.0.0:${PORT:-8000}"
