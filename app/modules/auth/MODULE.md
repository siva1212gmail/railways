# Auth Module

## Purpose
Exchanges email+password for a signed JWT consumed by common/auth_helper.py on every protected route.

## Endpoints
| Method | Path | Controller fn | Service fn | Auth |
|--------|------|---------------|------------|------|
| POST | /api/v1/auth/login | `login` | `auth_service.login` | PUBLIC |

## Model
None — auth owns no tables; it reads `users` (module-internal import of the user model for credential checks).

## Gotchas
- Unknown email and wrong password return the SAME message ("Invalid email or password") to prevent user enumeration; deactivated accounts also get 401.
- Token payload: `{"sub": str(user.id), "role": ..., "exp": ...}` — expiry comes from settings.JWT_EXPIRY_MINUTES via common/security.create_access_token.
- The /docs "Authorize" button expects an OAuth2 form flow at tokenUrl `/api/v1/auth/login`, but this endpoint takes JSON — paste Bearer tokens manually instead.

## Dependencies
- common: security (create_access_token, verify_password), response_helper, logger, exception_log
- imports app.modules.user.model.user_model (read-only) — the ONLY sanctioned cross-module model import; auth has no schema/util coupling to user beyond that.
