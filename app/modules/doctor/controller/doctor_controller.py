"""Doctor routes — validation via schema; admin/self authorization in service."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth_helper import get_current_user
from app.common.decorators import require_role
from app.common.exception_log import controller_exception_log
from app.common.pagination import PaginationParams
from app.database.db import get_db
from app.modules.doctor.schema.doctor_schema import AddDoctorRequest, DoctorUpdateRequest
from app.modules.doctor.service import doctor_service

router = APIRouter()


@router.post("/add-doctor")  # PROTECTED (admin only — @require_role layered on auth)
@require_role("admin")
async def add_doctor(
    request: Request,
    payload: AddDoctorRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Attach a doctor profile to an existing user."""
    try:
        return await doctor_service.add_doctor(db, payload, current_user)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.get("/list-doctors")  # PROTECTED
async def list_doctors(
    request: Request,
    params: PaginationParams = Depends(),
    specialization: Optional[str] = Query(default=None, max_length=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Paginated doctor list with optional specialization filter."""
    try:
        return await doctor_service.list_doctors(db, params, specialization)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.get("/view-doctor/{doctor_id}")  # PROTECTED
async def view_doctor(
    request: Request,
    doctor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Fetch one doctor profile by id."""
    try:
        return await doctor_service.view_doctor(db, doctor_id)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.put("/update-doctor/{doctor_id}")  # PROTECTED (admin or the doctor themselves)
async def update_doctor(
    request: Request,
    doctor_id: int,
    payload: DoctorUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Update a doctor profile (admins anywhere; doctors only their own)."""
    try:
        return await doctor_service.update_doctor(db, doctor_id, payload, current_user)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise
