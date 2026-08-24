# Doctor Module

## Purpose
Professional profile attached to an existing user — a doctor IS a user with specialization/license details.

## Endpoints
| Method | Path | Controller fn | Service fn | Auth |
|--------|------|---------------|------------|------|
| POST | /api/v1/doctor/add-doctor | `add_doctor` | `doctor_service.add_doctor` | PROTECTED + @require_role("admin") |
| GET | /api/v1/doctor/list-doctors | `list_doctors` | `doctor_service.list_doctors` | PROTECTED (paginated, ?specialization= filter) |
| GET | /api/v1/doctor/view-doctor/{doctor_id} | `view_doctor` | `doctor_service.view_doctor` | PROTECTED |
| PUT | /api/v1/doctor/update-doctor/{doctor_id} | `update_doctor` | `doctor_service.update_doctor` | PROTECTED (admin or the doctor themselves) |

## Model — Doctor (table: doctors)
| Field | Type | Notes |
|-------|------|-------|
| id | Integer PK | autoincrement |
| user_id | Integer FK → users.id | required, indexed; one profile per user |
| specialization | String(100) | required; list filter uses ilike partial match |
| license_number | String(50) | unique, indexed, stored UPPERCASE |
| years_experience | Integer | nullable; schema enforces 0-80 |
| created_at | DateTime(tz) | set app-side (UTC) |

## Gotchas
- add-doctor promotes the backing user's role "user" → "doctor" (only if still "user"); this is what makes @require_role("admin", "doctor") meaningful elsewhere.
- License numbers are normalized (trim + upper) before uniqueness checks — "lic-1" and "LIC-1" collide.
- update-doctor authorization is service-level (`_ensure_can_modify`): admins anywhere, doctors only where Doctor.user_id == token sub.
- No ORM relationship to User on purpose (cross-module model imports are banned) — join manually in services if user details are ever needed.

## Dependencies
- common: pagination, response_helper, logger, exception_log, decorators, auth_helper
- FK: doctors.user_id → users.id; referenced by assignments.doctor_id.
