# FastAPI Backend

Modular FastAPI backend — controller → service → model layering, JWT auth,
Alembic migrations, standard `{code, message, data}` response envelope.
See [RULES.md](RULES.md) for project law and [app/PROJECT.md](app/PROJECT.md) for the module index.

## Requirements

- Python 3.12 (matches the Dockerfile)
- Docker Desktop (for local Postgres via docker-compose)

## 1. Local Development Setup (Windows)

```bat
:: 1. Create + activate a virtualenv (Python 3.12)
py -3.12 -m venv .venv
.venv\Scripts\activate

:: 2. Install dependencies
pip install -r requirements.txt

:: 3. Configuration — .env already has local dev defaults
::    Point DATABASE_URL at your Postgres if not using docker-compose:
::    postgresql+asyncpg://postgres:postgres@localhost:5432/app_db
```

## 2. Start Postgres (local dev)

```bat
:: Start ONLY the database service (Docker Desktop must be running)
docker compose up -d db

:: Verify it is healthy
docker compose ps
```

No Docker? Any Postgres 14+ works — just edit `DATABASE_URL` in [.env](.env).

## 3. Apply Migrations (mandatory before first run)

```bat
alembic upgrade head          :: apply all pending migrations
alembic revision --autogenerate -m "describe change"   :: after model changes (then REVIEW the file)
```

Tables are NEVER created by the app itself — Alembic only ([RULES.md §7](RULES.md)).

## 4. Run the API

```bat
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
:: or, if you have make installed:
make run
```

- Swagger UI: http://localhost:8000/docs
- Health check: http://localhost:8000/api/v1/health

## 5. Run Tests

```bat
pytest                        :: full suite (64 tests)
make test-module m=user       :: one module's tests
python scripts/generate_postman.py   :: regenerate postman_collection.json after endpoint changes
```

Tests use in-memory SQLite automatically — no database needed to run them.

## 6. Full Stack via Docker (app + Postgres)

```bat
docker compose up --build
```

[entrypoint.sh](entrypoint.sh) runs `alembic upgrade head` BEFORE starting gunicorn
(4 uvicorn workers on port 8000), so migrations are always applied pre-flight.

## 7. Try the API Flow

```bat
:: 1. Sign up (public)
curl -X POST http://localhost:8000/api/v1/user/signup -H "Content-Type: application/json" ^
  -d "{\"name\":\"Alice\",\"email\":\"alice@test.com\",\"password\":\"Password123\"}"

:: 2. Login (public) -> copy data.access_token from the response
curl -X POST http://localhost:8000/api/v1/auth/login -H "Content-Type: application/json" ^
  -d "{\"email\":\"alice@test.com\",\"password\":\"Password123\"}"

:: 3. Call protected routes with the token
curl http://localhost:8000/api/v1/patient/list-patients -H "Authorization: Bearer <TOKEN>"
```

Admin-only routes (`POST /api/v1/doctor/add-doctor`) need a token whose user has role
`admin` — flip the role directly in the DB for local testing:
`UPDATE users SET role='admin' WHERE email='alice@test.com';`

## Common Tasks

| Task | Command |
|------|---------|
| Run server | `uvicorn app.main:app --reload` |
| All tests | `pytest` |
| One module's tests | `make test-module m=patient` |
| New migration | `make revision msg="add x table"` then review |
| Apply migrations | `alembic upgrade head` |
| Regenerate Postman | `make postman` |

## Adding a New Module

Follow the checklist in [app/PROJECT.md](app/PROJECT.md) and the template +
enhancement workflow in [RULES.md](RULES.md).

## Troubleshooting

### `asyncpg.exceptions.InvalidPasswordError: password authentication failed for user "postgres"`

Your `.env` credentials do not match the Postgres actually listening on `localhost:5432`.
Usually a locally-installed Postgres service (not our container) owns that port with a
different password. Two ways out:

1. **Use your existing local Postgres** — put its real user/password in `.env`, create the
   database if needed (`CREATE DATABASE app_db;`), then re-run `alembic upgrade head`.
2. **Use the docker-compose db** — start Docker Desktop, then `docker compose up -d db`.
   If the local Postgres already occupies port 5432, change the host mapping in
   [docker-compose.yml](docker-compose.yml) to `"5433:5432"` AND set
   `DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/app_db` in `.env`.

Check who owns port 5432: `netstat -ano | findstr :5432`

### Uvicorn starts fine even when the DB is down

The async engine is LAZY — no connection is opened at startup, only per request via
`get_db()`. So `/api/v1/health` works without a database, but any DB-backed endpoint
returns a 500 envelope until `DATABASE_URL` is correct and `alembic upgrade head` has run.
