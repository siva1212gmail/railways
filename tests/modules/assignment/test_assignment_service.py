"""Service tests for the assignment module."""

import pytest
from fastapi import HTTPException

from app.modules.assignment.model.assignment_model import Assignment
from app.modules.assignment.schema.assignment_schema import AssignDoctorRequest
from app.modules.assignment.service import assignment_service

ADMIN = {"sub": "1", "role": "admin"}


async def test_duplicate_active_assignment_raises(db_session, assignment_factory) -> None:
    assignment = await assignment_factory()

    with pytest.raises(HTTPException) as exc_info:
        await assignment_service.assign_doctor(
            db_session,
            AssignDoctorRequest(patient_id=assignment.patient_id, doctor_id=assignment.doctor_id),
            ADMIN,
        )

    assert exc_info.value.status_code == 409


async def test_reassign_after_unassign_creates_new_row(db_session, assignment_factory) -> None:
    old = await assignment_factory()
    await assignment_service.unassign(db_session, old.id)

    response = await assignment_service.assign_doctor(
        db_session,
        AssignDoctorRequest(patient_id=old.patient_id, doctor_id=old.doctor_id),
        ADMIN,
    )

    assert response["code"] == "SUCCESS"
    assert response["data"]["assignment"]["id"] != old.id


async def test_unassign_preserves_row(db_session, assignment_factory) -> None:
    assignment = await assignment_factory()

    await assignment_service.unassign(db_session, assignment.id)

    row = await db_session.get(Assignment, assignment.id)
    assert row is not None
    assert row.is_active is False


async def test_list_by_patient_returns_inactive_history(db_session, assignment_factory) -> None:
    active = await assignment_factory()
    inactive = await assignment_factory(patient_id=active.patient_id, is_active=False)

    response = await assignment_service.list_by_patient(db_session, active.patient_id)

    ids = [item["id"] for item in response["data"]["assignments"]]
    assert set(ids) == {active.id, inactive.id}
