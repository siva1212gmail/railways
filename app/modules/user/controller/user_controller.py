"""User routes — signup is the entry point for every person."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth_helper import get_current_user
from app.common.exception_log import controller_exception_log
from app.database.db import get_db
from app.modules.user.schema.user_schema import SignupRequest, UserUpdateRequest
from app.modules.user.service import user_service

router = APIRouter()


@router.post("/signup")  # PUBLIC
async def signup(
    request: Request,
    payload: SignupRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Create the base identity record (role defaults to "user")."""
    try:
        return await user_service.signup(db, payload)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.get("/view-user/{user_id}")  # PROTECTED
async def view_user(
    request: Request,
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Fetch one user by id."""
    try:
        return await user_service.get_user(db, user_id)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise


@router.put("/update-user/{user_id}")  # PROTECTED (own profile; admins may update anyone)
async def update_user(
    request: Request,
    user_id: int,
    payload: UserUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Update own profile — identity comes from the token, never the body."""
    try:
        return await user_service.update_user(db, user_id, payload, current_user)
    except Exception as exc:
        controller_exception_log(request, exc)
        raise
