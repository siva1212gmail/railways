# RULES.md — Non-Negotiable Project Rules

Every change request — initial build OR future enhancement — MUST follow these rules
and the ENHANCEMENT WORKFLOW at the bottom.

---

## 1. Code Quality Limits

- Max cognitive complexity per function: **15**
- Max function length: **40 lines**
- Max function arguments: **4** — beyond that, accept a Pydantic schema/dataclass instead
- No `print()` anywhere — use [`get_logger()`](app/common/logger.py) only; every log line is tagged with the module name

## 2. Layering & Import Direction (never reverse)

- `controller → service → model`
- `controller/service → common` (logger, response_helper, exception_log, …)
- `model/common` must NEVER import from a specific module
- **Controllers**: routes only — validate via schema, call ONE service function, catch exceptions, return `build_response()`. No business logic, no queries.
- **Services**: business logic — never touch `Request`/`Response` directly; every service function returns via `build_response()`.
- **Models**: SQLAlchemy ORM only. **Schemas**: Pydantic only. Never mix.

## 3. Standard Response Format

Every endpoint returns exactly this shape:

```json
{ "code": "SUCCESS | FAILURE | AUTH_FAILURE", "message": "...", "data": {} }
```

Built exclusively via [`build_response()`](app/common/response_helper.py).
Never return raw dicts from a controller or service.

## 4. Validation (DTO pattern — applies to every module)

- Every request body/query param MUST be validated via a Pydantic schema in `schema/<module>_schema.py` — never manually checked with `if` statements in the controller.
- Required fields: no default (`name: str`, `age: int` — no `= None`).
- Optional fields: `Optional[type] = None` or a sensible default.
- Use built-in constraints (`Field(min_length=, max_length=, ge=, le=)`) for basic rules; use `@field_validator` for business-rule validation (realistic age range, phone format, …).
- [`register_error_handlers(app)`](app/common/error_handlers.py) catches `RequestValidationError` globally and wraps it in `build_response()` with `FAILURE_CODE` — so every validation failure across every module automatically returns the standard `{code, message, data}` envelope. No per-endpoint validation error handling needed.
- Wrong type / missing required field is rejected automatically BEFORE the controller body runs — never write manual type-checking code.

## 5. Authentication & Authorization

- Native `Depends()` dependency-injection only (idiomatic FastAPI).
- Login issues a JWT via [`create_access_token(data)`](app/common/security.py) containing `{"sub": user_id, "role": ..., "exp": ...}`.
- Protected routes depend on [`get_current_user`](app/common/auth_helper.py): OAuth2PasswordBearer extracts the token → decodes it → raises 401 automatically if invalid/expired → returns the payload.
- Public routes simply OMIT the dependency — auth is opt-in per route.
- If a module is almost entirely protected, apply auth at router level: `APIRouter(dependencies=[Depends(get_current_user)])`.
- Authorization is a SEPARATE mechanism: [`@require_role(*roles)`](app/common/decorators.py) layered on top of authentication.
- Identity comes from the token (`current_user["sub"]`, `current_user["role"]`) for service-layer logic (`created_by`, role-based filtering) — NEVER trust the request body for "who is making this request".
- Every controller function MUST be commented `# PUBLIC` or `# PROTECTED`.

## 6. Database

- ONE async engine with a connection pool (`pool_size` + `max_overflow`) created in [`session.py`](app/database/session.py) — shared app-wide.
- [`get_db()`](app/database/db.py) is called FRESH per request → request-scoped `AsyncSession` borrowing one pooled connection (NOT a single shared connection).
- On exception: rollback before closing. On success: connection returns to the pool for reuse.
- Controllers take `db: AsyncSession = Depends(get_db)` and pass it straight to the service — controllers never run queries directly.
- Connection string: `postgresql+asyncpg://user:password@host:port/dbname` — always via [`settings.py`](app/config/settings.py) (env-based), never hardcoded.

## 7. Migrations (Alembic — mandatory, no exceptions)

- Tables are NEVER created via `Base.metadata.create_all()` or on app startup. Alembic is the ONLY mechanism.
- Every new/changed model MUST be imported in [`alembic/env.py`](alembic/env.py) and MUST have a migration committed in the SAME commit as the model change.
- Workflow: change model → `alembic revision --autogenerate -m "description"` → REVIEW the generated file (autogenerate can miss renames/constraints) → `alembic upgrade head`.
- Never manually edit files in `alembic/versions/` except to fix an autogenerate mistake.
- Deployment: [`entrypoint.sh`](entrypoint.sh) runs `alembic upgrade head` BEFORE starting the app process — migrations are a pre-flight step, never run by the running app itself.

## 8. Naming Conventions

- Files/functions: `snake_case` · Classes: `PascalCase` · URL paths: `kebab-case`

## 9. Git

- No direct commits to `main`
- Conventional commits: `feat:`, `fix:`, `refactor:`, `chore:`
- NEVER commit `.env`

## 10. Testing

- Every module MUST have tests under `tests/modules/<module_name>/` (`test_<module>_controller.py`, `test_<module>_service.py`)
- Minimum per endpoint: one happy-path case + one failure-case (including a validation-failure case)
- Shared fixtures ONLY in [`tests/conftest.py`](tests/conftest.py)

## 11. API Docs / Postman

- [`postman_collection.json`](postman_collection.json) is AUTO-GENERATED via [`scripts/generate_postman.py`](scripts/generate_postman.py)
- Run it after ANY endpoint change; NEVER hand-edit the collection

## 12. Documentation

- [`app/PROJECT.md`](app/PROJECT.md): global index — one row per module
- Every module carries its own `MODULE.md` using the template below

---

## MODULE.md Template (copy exactly for every new module)

```markdown
# <Module Name> Module

## Purpose
(1-2 lines)

## Endpoints
| Method | Path | Controller fn | Service fn | Auth |
|--------|------|---------------|------------|------|

## Model — <Name> (table: <table_name>)
| Field | Type | Notes |
|-------|------|-------|

## Gotchas
- (non-obvious behavior, edge cases)

## Dependencies
- (what it imports from common/, what other modules link to it via FK)
```

---

## ENHANCEMENT WORKFLOW (mandatory for EVERY future change request)

1. Before editing anything, re-read this `RULES.md`, `app/PROJECT.md`, and the `MODULE.md` of every module to be touched
2. List every file you intend to create/modify and which layer each belongs to (controller/service/model/schema/util) BEFORE writing code
3. Make the change following the existing structure exactly — no new folders, patterns, or response formats introduced ad hoc
4. If a model changed: generate + review + apply an Alembic migration in the same commit
5. If a new module was created: add its row to `PROJECT.md`, register its router in `main.py`, write its `MODULE.md`
6. Update the affected `MODULE.md`(s) — endpoints/model/gotchas — to reflect the change
7. Run `scripts/generate_postman.py` if any endpoint changed
8. Add/update tests under `tests/modules/<name>/`
9. Confirm at the end which files were touched and which rules applied
