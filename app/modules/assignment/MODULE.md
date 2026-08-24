# Assignment Module

## Purpose
Links doctors to patients over time; full history is kept — unassign is a soft delete, nothing is ever overwritten or hard-deleted.

## Endpoints
| Method | Path | Controller fn | Service fn | Auth |
|--------|------|---------------|------------|------|
| POST | /api/v1/assignment/assign-doctor | `assign_doctor` | `assignment_service.assign_doctor` | PROTECTED + @require_role("admin", "doctor") |
| GET | /api/v1/assignment/list-by-patient/{patient_id} | `list_by_patient` | `assignment_service.list_by_patient` | PROTECTED |
| GET | /api/v1/assignment/list-by-doctor/{doctor_id} | `list_by_doctor` | `assignment_service.list_by_doctor` | PROTECTED |
| DELETE | /api/v1/assignment/unassign/{assignment_id} | `unassign` | `assignment_service.unassign` | PROTECTED (any authenticated user) |

## Model — Assignment (table: assignments)
| Field | Type | Notes |
|-------|------|-------|
| id | Integer PK | autoincrement |
| patient_id | Integer FK → patients.id | required, indexed |
| doctor_id | Integer FK → doctors.id | required, indexed |
| notes | Text | optional |
| is_active | Boolean | default True; unassign flips to False |
| assigned_at | DateTime(tz) | set app-side (UTC) |
| assigned_by | Integer FK → users.id | who performed the assignment (token sub) |

## Gotchas
- Duplicate ACTIVE (patient, doctor) pairs are rejected with 409 — but re-assigning after unassign creates a NEW row (history preserved).
- List endpoints include inactive rows on purpose: they ARE the history; filter client-side on is_active if only current links matter.
- Assigning requires the patient to be ACTIVE (soft-deleted patients can't be assigned); the doctor must merely exist.
- unassign has no role restriction yet (spec: plain protected) — tighten with @require_role("admin", "doctor") if needed.

## Dependencies
- common: response_helper, logger, exception_log, decorators, auth_helper
- FKs: assignments.patient_id → patients.id, assignments.doctor_id → doctors.id, assignments.assigned_by → users.id
