"""Assignment business logic — history is preserved; rows are NEVER hard-deleted."""

from fastapi import HTTPException, status
from sqlalchemy import select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.constants import (
    ASSIGNMENT_ALREADY_EXISTS_MESSAGE,
    CREATED_MESSAGE,
    DELETED_MESSAGE,
    FETCHED_MESSAGE,
    NOT_FOUND_MESSAGE,
    SUCCESS_CODE,
)
from app.common.logger import get_logger
from app.common.response_helper import build_response
from app.modules.assignment.model.assignment_model import Assignment
from app.modules.assignment.schema.assignment_schema import AssignDoctorRequest, AssignmentResponse
from app.modules.assignment.util.assignment_util import describe_assignment
from app.modules.doctor.model.doctor_model import Doctor
from app.modules.patient.model.patient_model import Patient

logger = get_logger("assignment_service")


async def assign_doctor(db: AsyncSession, payload: AssignDoctorRequest, current_user: dict) -> dict:
    """Link a doctor to a patient; duplicate ACTIVE pairs are rejected (history kept)."""
    patient = await db.get(Patient, payload.patient_id)
    if patient is None or not patient.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)
    if await db.get(Doctor, payload.doctor_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)
    if await _active_assignment_exists(db, payload.patient_id, payload.doctor_id):
        raise HTTPException(status.HTTP_409_CONFLICT, ASSIGNMENT_ALREADY_EXISTS_MESSAGE)

    assignment = Assignment(
        patient_id=payload.patient_id,
        doctor_id=payload.doctor_id,
        notes=payload.notes,
        assigned_by=int(current_user["sub"]),
    )
    db.add(assignment)
    await db.flush()
    logger.info("Assigned %s by sub=%s", describe_assignment("created", assignment.id, assignment.patient_id, assignment.doctor_id), current_user["sub"])
    return build_response(SUCCESS_CODE, CREATED_MESSAGE, {"assignment": _serialize(assignment)})


async def list_by_patient(db: AsyncSession, patient_id: int) -> dict:
    """ALL doctors ever assigned to this patient — including inactive (history)."""
    rows = (
        await db.execute(
            select(Assignment).where(Assignment.patient_id == patient_id).order_by(Assignment.assigned_at)
        )
    ).scalars().all()
    items = [_serialize(row) for row in rows]
    return build_response(SUCCESS_CODE, FETCHED_MESSAGE, {"assignments": items, "total": len(items)})


async def list_by_doctor(db: AsyncSession, doctor_id: int) -> dict:
    """ALL patients ever assigned to this doctor — including inactive (history)."""
    rows = (
        await db.execute(
            select(Assignment).where(Assignment.doctor_id == doctor_id).order_by(Assignment.assigned_at)
        )
    ).scalars().all()
    items = [_serialize(row) for row in rows]
    return build_response(SUCCESS_CODE, FETCHED_MESSAGE, {"assignments": items, "total": len(items)})


async def unassign(db: AsyncSession, assignment_id: int) -> dict:
    """SOFT delete (is_active=False) — the historical row is never removed."""
    assignment = await db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)

    assignment.is_active = False
    await db.flush()
    logger.info(
        "Unassigned %s",
        describe_assignment("deactivated", assignment.id, assignment.patient_id, assignment.doctor_id),
    )
    return build_response(SUCCESS_CODE, DELETED_MESSAGE, {"assignment_id": assignment_id, "is_active": False})


async def _active_assignment_exists(db: AsyncSession, patient_id: int, doctor_id: int) -> bool:
    query = select(Assignment.id).where(
        Assignment.patient_id == patient_id,
        Assignment.doctor_id == doctor_id,
        # true() compiles to "= 1" on SQL Server and "= true" on PostgreSQL
        Assignment.is_active == true(),
    )
    return await db.scalar(query) is not None


def _serialize(assignment: Assignment) -> dict:
    return AssignmentResponse.model_validate(assignment).model_dump(mode="json")
