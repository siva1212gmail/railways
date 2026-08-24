# PROJECT.md — Global Module Index

Single source of truth for which modules exist and where their full details live.

## Modules

| Module | Path | Details |
|--------|------|---------|
| user | `app/modules/user` | [MODULE.md](modules/user/MODULE.md) — base identity/signup records (`users` table) |
| auth | `app/modules/auth` | [MODULE.md](modules/auth/MODULE.md) — login + JWT issuance (no tables) |
| doctor | `app/modules/doctor` | [MODULE.md](modules/doctor/MODULE.md) — professional profiles, FK → users (`doctors` table) |
| patient | `app/modules/patient` | [MODULE.md](modules/patient/MODULE.md) — patient records with soft delete (`patients` table) |
| assignment | `app/modules/assignment` | [MODULE.md](modules/assignment/MODULE.md) — doctor↔patient links, history preserved (`assignments` table) |

> **Before editing any module, open its `MODULE.md`. Before creating a new module, follow `RULES.md`'s template and enhancement workflow.**

## Adding a New Module — Checklist

1. Create `app/modules/<name>/` containing the 5 subfolders (`controller/`, `service/`, `model/`, `schema/`, `util/`) plus `MODULE.md` (template in `RULES.md`)
2. Add a prefix constant to [`APIPrefix`](app/common/api_config.py)
3. Add a row to the Modules table above
4. Register the router in [`main.py`](app/main.py) using the new `APIPrefix` constant
5. Run [`scripts/generate_postman.py`](../scripts/generate_postman.py)
6. Add tests under `tests/modules/<name>/` (see `RULES.md` § Testing)
7. If the module introduces a model: import it in [`alembic/env.py`](../alembic/env.py), then `alembic revision --autogenerate -m "..."` → review → `alembic upgrade head`

## Architecture Map

| Layer | Location | Responsibility |
|-------|----------|----------------|
| Routes | `app/modules/<m>/controller/` | Validate via schema, call ONE service fn, return `build_response()` |
| Business logic | `app/modules/<m>/service/` | All business rules; never touches Request/Response |
| Persistence | `app/modules/<m>/model/` | SQLAlchemy ORM models |
| Contracts | `app/modules/<m>/schema/` | Pydantic request/response DTOs |
| Shared code | `app/common/` | Only code used by 2+ modules |
| Config | `app/config/settings.py` | Env-driven settings (pydantic-settings) |
| DB plumbing | `app/database/` | Engine/pool + request-scoped session dependency |
