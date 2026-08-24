"""User business logic — signup, view, self-profile update."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.constants import (
    CREATED_MESSAGE,
    EMAIL_ALREADY_EXISTS_MESSAGE,
    FETCHED_MESSAGE,
    FORBIDDEN_MESSAGE,
    NOT_FOUND_MESSAGE,
    SUCCESS_CODE,
    UPDATED_MESSAGE,
)
from app.common.logger import get_logger
from app.common.response_helper import build_response
from app.common.security import hash_password
from app.modules.user.model.user_model import User
from app.modules.user.schema.user_schema import SignupRequest, UserResponse, UserUpdateRequest
from app.modules.user.util.user_util import normalize_email

logger = get_logger("user_service")


async def signup(db: AsyncSession, payload: SignupRequest) -> dict:
    """Create the base identity record; password is hashed before storing."""
    email = normalize_email(payload.email)
    if await db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, EMAIL_ALREADY_EXISTS_MESSAGE)

    user = User(
        name=payload.name.strip(),
        email=email,
        hashed_password=hash_password(payload.password),
        phone=payload.phone,
        role="user",
    )
    db.add(user)
    await db.flush()
    logger.info("Created user id=%s email=%s", user.id, user.email)
    return build_response(SUCCESS_CODE, CREATED_MESSAGE, {"user": _serialize(user)})


async def get_user(db: AsyncSession, user_id: int) -> dict:
    """Fetch one active-or-inactive user by id."""
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)
    return build_response(SUCCESS_CODE, FETCHED_MESSAGE, {"user": _serialize(user)})


async def update_user(db: AsyncSession, user_id: int, payload: UserUpdateRequest, current_user: dict) -> dict:
    """Users may update their OWN profile; admins may update anyone's."""
    _ensure_can_modify(current_user, user_id)

    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)

    if payload.name is not None:
        user.name = payload.name.strip()
    if payload.phone is not None:
        user.phone = payload.phone

    await db.flush()
    logger.info("Updated user id=%s by sub=%s", user_id, current_user["sub"])
    return build_response(SUCCESS_CODE, UPDATED_MESSAGE, {"user": _serialize(user)})


def _ensure_can_modify(current_user: dict, user_id: int) -> None:
    if int(current_user["sub"]) != user_id and current_user.get("role") != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, FORBIDDEN_MESSAGE)


def _serialize(user: User) -> dict:
    return UserResponse.model_validate(user).model_dump(mode="json")
