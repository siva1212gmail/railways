"""Patient routes — validation via schema; soft delete only."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth_helper import get_current_user
from app.common.exception_log import controller_exception_log
from app.common.pagination import PaginationParams
from app.database.db import get_db
from app.modules.patient.schema.patient_schema import CreatePatientRequest, PatientUpdateRequest
from app.modules.patient.service import patient_service

router = APIRouter()


@router.post("/create-patient")  # PROTECTED
async def create_patient(
    request: Request,
    payload: CreatePatientRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Create a patient record (created_by comes from the token)."""
    try:
        return await patient_service.create_patient(db, payload, current_user)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.get("/list-patients")  # PROTECTED
async def list_patients(
    request: Request,
    params: PaginationParams = Depends(),
    search: Optional[str] = Query(default=None, max_length=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Paginated active patients with optional name/phone search."""
    try:
        return await patient_service.list_patients(db, params, search)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.get("/view-patient/{patient_id}")  # PROTECTED
async def view_patient(
    request: Request,
    patient_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Fetch one patient by id."""
    try:
        return await patient_service.view_patient(db, patient_id)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.put("/update-patient/{patient_id}")  # PROTECTED
async def update_patient(
    request: Request,
    patient_id: int,
    payload: PatientUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Partial update of a patient record."""
    try:
        return await patient_service.update_patient(db, patient_id, payload)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.delete("/delete-patient/{patient_id}")  # PROTECTED
async def delete_patient(
    request: Request,
    patient_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """SOFT delete a patient (is_active=False) — history is preserved."""
    try:
        return await patient_service.delete_patient(db, patient_id)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise
