"""Assignment routes — doctor<->patient links; soft delete preserves history."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth_helper import get_current_user
from app.common.decorators import require_role
from app.common.exception_log import controller_exception_log
from app.database.db import get_db
from app.modules.assignment.schema.assignment_schema import AssignDoctorRequest
from app.modules.assignment.service import assignment_service

router = APIRouter()


@router.post("/assign-doctor")  # PROTECTED (admin or doctor — @require_role layered on auth)
@require_role("admin", "doctor")
async def assign_doctor(
    request: Request,
    payload: AssignDoctorRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Link a doctor to a patient (duplicate ACTIVE pairs rejected)."""
    try:
        return await assignment_service.assign_doctor(db, payload, current_user)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.get("/list-by-patient/{patient_id}")  # PROTECTED
async def list_by_patient(
    request: Request,
    patient_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """ALL doctors ever assigned to this patient (history included)."""
    try:
        return await assignment_service.list_by_patient(db, patient_id)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.get("/list-by-doctor/{doctor_id}")  # PROTECTED
async def list_by_doctor(
    request: Request,
    doctor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """ALL patients ever assigned to this doctor (history included)."""
    try:
        return await assignment_service.list_by_doctor(db, doctor_id)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.delete("/unassign/{assignment_id}")  # PROTECTED
async def unassign(
    request: Request,
    assignment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """SOFT delete an assignment (is_active=False) — never hard-deleted."""
    try:
        return await assignment_service.unassign(db, assignment_id)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise
