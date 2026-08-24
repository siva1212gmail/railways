# User Module

## Purpose
Base identity/login record — every person who signs up becomes a user first; roles and module profiles (doctor) hang off this record.

## Endpoints
| Method | Path | Controller fn | Service fn | Auth |
|--------|------|---------------|------------|------|
| POST | /api/v1/user/signup | `signup` | `user_service.signup` | PUBLIC |
| GET | /api/v1/user/view-user/{user_id} | `view_user` | `user_service.get_user` | PROTECTED |
| PUT | /api/v1/user/update-user/{user_id} | `update_user` | `user_service.update_user` | PROTECTED (own profile; admin may update anyone) |

## Model — User (table: users)
| Field | Type | Notes |
|-------|------|-------|
| id | Integer PK | autoincrement |
| name | String(100) | required |
| email | String(255) | unique, indexed, stored lowercase |
| hashed_password | String(255) | bcrypt hash — never returned by any endpoint |
| phone | String(20) | nullable; 7-15 digits validated in schema |
| role | String(20) | default "user"; promoted to "doctor" by doctor module |
| is_active | Boolean | default True |
| created_at | DateTime(tz) | set app-side (UTC) |

## Gotchas
- Emails are normalized (trim + lowercase) before uniqueness checks — "Alice@X.com" and "alice@x.com" collide.
- update-user allows self OR admin (service-level check `_ensure_can_modify`); email/password are intentionally NOT updatable here.
- `sub` claim in JWTs is the string form of `users.id` — services parse it with `int(current_user["sub"])`.

## Dependencies
- common: security (hash_password), response_helper, logger, exception_log, auth_helper, api_config
- No FK targets other modules' tables; users.id is referenced by doctors, patients.created_by, assignments.assigned_by.
