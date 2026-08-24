# Patient Module

## Purpose
Patient records with search + pagination; deletion is ALWAYS soft so references from assignments survive.

## Endpoints
| Method | Path | Controller fn | Service fn | Auth |
|--------|------|---------------|------------|------|
| POST | /api/v1/patient/create-patient | `create_patient` | `patient_service.create_patient` | PROTECTED |
| GET | /api/v1/patient/list-patients | `list_patients` | `patient_service.list_patients` | PROTECTED (paginated, ?search= name/phone) |
| GET | /api/v1/patient/view-patient/{patient_id} | `view_patient` | `patient_service.view_patient` | PROTECTED |
| PUT | /api/v1/patient/update-patient/{patient_id} | `update_patient` | `patient_service.update_patient` | PROTECTED |
| DELETE | /api/v1/patient/delete-patient/{patient_id} | `delete_patient` | `patient_service.delete_patient` | PROTECTED (soft delete only) |

## Model — Patient (table: patients)
| Field | Type | Notes |
|-------|------|-------|
| id | Integer PK | autoincrement |
| name | String(100) | required |
| age | Integer | required; schema enforces 0-150 |
| dob | Date | required; schema rejects future dates |
| phone | String(20) | required; 7-15 digits validated in schema |
| address | String(255) | optional |
| description | Text | optional |
| is_active | Boolean | default True; delete flips to False |
| created_by | Integer FK → users.id | always from token sub, never request body |
| created_at | DateTime(tz) | set app-side (UTC) |

## Gotchas
- delete is idempotent-ish: deleting an already-inactive patient returns success again (row just stays inactive).
- list-patients shows ONLY active rows; view-patient returns soft-deleted rows with is_active=False so callers can see status.
- ?search= matches name OR phone via ilike %term%.
- age and dob are validated independently — no cross-check that age matches dob.

## Dependencies
- common: pagination, response_helper, logger, exception_log, auth_helper
- FK: patients.created_by → users.id; referenced by assignments.patient_id.
