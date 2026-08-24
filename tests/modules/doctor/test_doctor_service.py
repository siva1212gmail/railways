"""Service tests for the doctor module."""

import pytest
from fastapi import HTTPException

from app.modules.doctor.schema.doctor_schema import AddDoctorRequest, DoctorUpdateRequest
from app.modules.doctor.service import doctor_service

ADMIN = {"sub": "1", "role": "admin"}


async def test_add_doctor_promotes_user_role(db_session, user_factory) -> None:
    user = await user_factory(email="promo@test.com")

    await doctor_service.add_doctor(
        db_session,
        AddDoctorRequest(user_id=user.id, specialization="Cardiology", license_number="LIC-SVC-1"),
        ADMIN,
    )

    assert user.role == "doctor"


async def test_add_doctor_duplicate_license_raises(db_session, user_factory, doctor_factory) -> None:
    await doctor_factory(license_number="LIC-SVC-DUP")
    user = await user_factory(email="dup@test.com")

    with pytest.raises(HTTPException) as exc_info:
        await doctor_service.add_doctor(
            db_session,
            AddDoctorRequest(user_id=user.id, specialization="Neurology", license_number="lic-svc-dup"),
            ADMIN,
        )

    assert exc_info.value.status_code == 409


async def test_add_doctor_twice_for_same_user_raises(db_session, user_factory) -> None:
    user = await user_factory(email="twice@test.com")
    await doctor_service.add_doctor(
        db_session, AddDoctorRequest(user_id=user.id, specialization="Cardiology", license_number="LIC-T1"), ADMIN
    )

    with pytest.raises(HTTPException) as exc_info:
        await doctor_service.add_doctor(
            db_session, AddDoctorRequest(user_id=user.id, specialization="Neurology", license_number="LIC-T2"), ADMIN
        )

    assert exc_info.value.status_code == 409


async def test_update_license_conflict_detected_case_insensitively(db_session, doctor_factory) -> None:
    doc_a = await doctor_factory(license_number="LIC-A")
    doc_b = await doctor_factory(license_number="LIC-B")

    with pytest.raises(HTTPException) as exc_info:
        await doctor_service.update_doctor(
            db_session, doc_b.id, DoctorUpdateRequest(license_number="lic-a"), ADMIN
        )

    assert exc_info.value.status_code == 409
