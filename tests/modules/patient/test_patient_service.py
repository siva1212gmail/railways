"""Service tests for the patient module."""

from app.modules.patient.model.patient_model import Patient
from app.modules.patient.schema.patient_schema import CreatePatientRequest
from app.modules.patient.service import patient_service
from datetime import date

USER = {"sub": "42", "role": "user"}


def _payload(**overrides) -> CreatePatientRequest:
    data = {"name": "Jane", "age": 25, "dob": date(1999, 1, 1), "phone": "9876500000"}
    return CreatePatientRequest(**{**data, **overrides})


async def test_create_patient_sets_created_by_from_token(db_session) -> None:
    response = await patient_service.create_patient(db_session, _payload(), USER)

    assert response["data"]["patient"]["created_by"] == 42


async def test_delete_patient_preserves_row(db_session, patient_factory) -> None:
    patient = await patient_factory()

    await patient_service.delete_patient(db_session, patient.id)

    row = await db_session.get(Patient, patient.id)
    assert row is not None
    assert row.is_active is False


async def test_list_patients_filters_soft_deleted(db_session, patient_factory) -> None:
    active = await patient_factory(name="Active One")
    inactive = await patient_factory(name="Inactive One")
    inactive.is_active = False
    await db_session.flush()

    response = await patient_service.list_patients(db_session, _params(), None)

    ids = [item["id"] for item in response["data"]["items"]]
    assert active.id in ids
    assert inactive.id not in ids


def _params():
    from app.common.pagination import PaginationParams

    return PaginationParams(page=1, page_size=10)
