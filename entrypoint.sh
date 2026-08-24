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
    # Print target with credentials masked - spots bad/unresolved values instantly
    DB_TARGET=$(printf '%s' "$DATABASE_URL" | sed -E 's#^[a-zA-Z][a-zA-Z0-9+.]*://[^@/]*@#***:***@#')
    echo "[entrypoint] DATABASE_URL -> $DB_TARGET"
    python3 - <<'PYEOF'
import os
import socket
from urllib.parse import urlparse

url = os.environ.get("DATABASE_URL", "").replace("postgresql+asyncpg://", "postgresql://", 1)
parsed = urlparse(url)
host, port = parsed.hostname, parsed.port or 5432
if not host:
    print("[entrypoint] TCP check SKIPPED: could not parse a host from DATABASE_URL")
else:
    try:
        with socket.create_connection((host, port), timeout=5):
            pass
        print(f"[entrypoint] TCP check OK: {host}:{port} is reachable")
    except OSError as exc:
        print(f"[entrypoint] TCP check FAILED: {host}:{port} -> {exc!r}")
PYEOF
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
