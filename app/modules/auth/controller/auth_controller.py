"""Auth routes — login issues the JWT consumed by common/auth_helper.py."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exception_log import controller_exception_log
from app.database.db import get_db
from app.modules.auth.schema.auth_schema import LoginRequest
from app.modules.auth.service import auth_service

router = APIRouter()


@router.post("/login")  # PUBLIC
async def login(request: Request, payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> dict:
    """Exchange email+password for a JWT (sub=user_id, role, exp)."""
    try:
        return await auth_service.login(db, payload)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise
