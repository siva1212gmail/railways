"""Doctor business logic — professional profiles linked 1:1 to users."""

from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.constants import (
    CONFLICT_MESSAGE,
    CREATED_MESSAGE,
    DOCTOR_PROFILE_EXISTS_MESSAGE,
    FETCHED_MESSAGE,
    FORBIDDEN_MESSAGE,
    LICENSE_ALREADY_EXISTS_MESSAGE,
    NOT_FOUND_MESSAGE,
    SUCCESS_CODE,
    UPDATED_MESSAGE,
)
from app.common.logger import get_logger
from app.common.pagination import PaginationParams, build_paginated_response
from app.common.response_helper import build_response
from app.modules.doctor.model.doctor_model import Doctor
from app.modules.doctor.schema.doctor_schema import (
    AddDoctorRequest,
    DoctorResponse,
    DoctorUpdateRequest,
)
from app.modules.doctor.util.doctor_util import normalize_license_number
from app.modules.user.model.user_model import User

logger = get_logger("doctor_service")


async def add_doctor(db: AsyncSession, payload: AddDoctorRequest, current_user: dict) -> dict:
    """Attach a doctor profile to an existing user; promotes role "user" -> "doctor"."""
    user = await db.get(User, payload.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)

    license_number = normalize_license_number(payload.license_number)
    if await _license_exists(db, license_number):
        raise HTTPException(status.HTTP_409_CONFLICT, LICENSE_ALREADY_EXISTS_MESSAGE)
    if await db.scalar(select(Doctor.id).where(Doctor.user_id == payload.user_id)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, DOCTOR_PROFILE_EXISTS_MESSAGE)

    doctor = Doctor(
        user_id=payload.user_id,
        specialization=payload.specialization.strip(),
        license_number=license_number,
        years_experience=payload.years_experience,
    )
    db.add(doctor)
    if user.role == "user":
        user.role = "doctor"
    await db.flush()
    logger.info("Created doctor id=%s for user_id=%s by sub=%s", doctor.id, user.id, current_user["sub"])
    return build_response(SUCCESS_CODE, CREATED_MESSAGE, {"doctor": _serialize(doctor)})


async def list_doctors(db: AsyncSession, params: PaginationParams, specialization: Optional[str]) -> dict:
    """Paginated doctor list with an optional specialization filter."""
    filters = []
    if specialization:
        filters.append(Doctor.specialization.ilike(f"%{specialization.strip()}%"))

    total = await db.scalar(select(func.count(Doctor.id)).where(*filters))
    query = select(Doctor).where(*filters).order_by(Doctor.id).offset(params.offset).limit(params.limit)
    rows = (await db.execute(query)).scalars().all()
    items = [_serialize(row) for row in rows]
    return build_paginated_response(items, total or 0, params)


async def view_doctor(db: AsyncSession, doctor_id: int) -> dict:
    """Fetch one doctor profile by id."""
    doctor = await db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)
    return build_response(SUCCESS_CODE, FETCHED_MESSAGE, {"doctor": _serialize(doctor)})


async def update_doctor(db: AsyncSession, doctor_id: int, payload: DoctorUpdateRequest, current_user: dict) -> dict:
    """Admins may update any doctor; a doctor may update only their own profile."""
    doctor = await db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)
    _ensure_can_modify(current_user, doctor)

    if payload.license_number is not None:
        license_number = normalize_license_number(payload.license_number)
        if await _license_exists(db, license_number, exclude_id=doctor_id):
            raise HTTPException(status.HTTP_409_CONFLICT, LICENSE_ALREADY_EXISTS_MESSAGE)
        doctor.license_number = license_number
    if payload.specialization is not None:
        doctor.specialization = payload.specialization.strip()
    if payload.years_experience is not None:
        doctor.years_experience = payload.years_experience

    await db.flush()
    logger.info("Updated doctor id=%s by sub=%s", doctor_id, current_user["sub"])
    return build_response(SUCCESS_CODE, UPDATED_MESSAGE, {"doctor": _serialize(doctor)})


def _ensure_can_modify(current_user: dict, doctor: Doctor) -> None:
    if current_user.get("role") == "admin":
        return
    if int(current_user["sub"]) != doctor.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, FORBIDDEN_MESSAGE)


async def _license_exists(db: AsyncSession, license_number: str, exclude_id: Optional[int] = None) -> bool:
    query = select(Doctor.id).where(Doctor.license_number == license_number)
    if exclude_id is not None:
        query = query.where(Doctor.id != exclude_id)
    return await db.scalar(query) is not None


def _serialize(doctor: Doctor) -> dict:
    return DoctorResponse.model_validate(doctor).model_dump(mode="json")
