"""Patient business logic — CRUD with soft delete and search."""

from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.constants import (
    CREATED_MESSAGE,
    DELETED_MESSAGE,
    FETCHED_MESSAGE,
    NOT_FOUND_MESSAGE,
    SUCCESS_CODE,
    UPDATED_MESSAGE,
)
from app.common.logger import get_logger
from app.common.pagination import PaginationParams, build_paginated_response
from app.common.response_helper import build_response
from app.modules.patient.model.patient_model import Patient
from app.modules.patient.schema.patient_schema import (
    CreatePatientRequest,
    PatientResponse,
    PatientUpdateRequest,
)
from app.modules.patient.util.patient_util import normalize_phone

logger = get_logger("patient_service")


async def create_patient(db: AsyncSession, payload: CreatePatientRequest, current_user: dict) -> dict:
    """Create a patient record; created_by always comes from the token, never the body."""
    patient = Patient(
        name=payload.name.strip(),
        age=payload.age,
        dob=payload.dob,
        phone=normalize_phone(payload.phone),
        address=payload.address,
        description=payload.description,
        created_by=int(current_user["sub"]),
    )
    db.add(patient)
    await db.flush()
    logger.info("Created patient id=%s by sub=%s", patient.id, current_user["sub"])
    return build_response(SUCCESS_CODE, CREATED_MESSAGE, {"patient": _serialize(patient)})


async def list_patients(db: AsyncSession, params: PaginationParams, search: Optional[str]) -> dict:
    """Paginated ACTIVE patients with optional name/phone search."""
    # true() compiles to "= 1" on SQL Server and "= true" on PostgreSQL
    filters = [Patient.is_active == true()]
    if search:
        term = f"%{search.strip()}%"
        filters.append(or_(Patient.name.ilike(term), Patient.phone.ilike(term)))

    total = await db.scalar(select(func.count(Patient.id)).where(*filters))
    query = select(Patient).where(*filters).order_by(Patient.id).offset(params.offset).limit(params.limit)
    rows = (await db.execute(query)).scalars().all()
    items = [_serialize(row) for row in rows]
    return build_paginated_response(items, total or 0, params)


async def view_patient(db: AsyncSession, patient_id: int) -> dict:
    """Fetch one patient by id — soft-deleted rows are returned with is_active=False."""
    patient = await db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)
    return build_response(SUCCESS_CODE, FETCHED_MESSAGE, {"patient": _serialize(patient)})


async def update_patient(db: AsyncSession, patient_id: int, payload: PatientUpdateRequest) -> dict:
    """Partial update of an active patient."""
    patient = await db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)

    for field in ("name", "age", "dob", "address", "description"):
        value = getattr(payload, field)
        if value is not None:
            setattr(patient, field, value if not isinstance(value, str) else value.strip())
    if payload.phone is not None:
        patient.phone = normalize_phone(payload.phone)

    await db.flush()
    logger.info("Updated patient id=%s", patient_id)
    return build_response(SUCCESS_CODE, UPDATED_MESSAGE, {"patient": _serialize(patient)})


async def delete_patient(db: AsyncSession, patient_id: int) -> dict:
    """SOFT delete only (is_active=False) — the row is never removed."""
    patient = await db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)

    patient.is_active = False
    await db.flush()
    logger.info("Soft-deleted patient id=%s", patient_id)
    return build_response(SUCCESS_CODE, DELETED_MESSAGE, {"patient_id": patient_id, "is_active": False})


def _serialize(patient: Patient) -> dict:
    return PatientResponse.model_validate(patient).model_dump(mode="json")
