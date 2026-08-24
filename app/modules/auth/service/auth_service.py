"""Auth business logic — credential check + JWT issuance."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.constants import INVALID_CREDENTIALS_MESSAGE, LOGIN_SUCCESS_MESSAGE, SUCCESS_CODE
from app.common.logger import get_logger
from app.common.response_helper import build_response
from app.common.security import create_access_token, verify_password
from app.modules.auth.schema.auth_schema import LoginRequest, LoginResponse
from app.modules.auth.util.auth_util import build_token_payload
from app.modules.user.model.user_model import User

logger = get_logger("auth_service")


async def login(db: AsyncSession, payload: LoginRequest) -> dict:
    """Verify email+password and return a signed JWT (sub=user_id, role, exp)."""
    email = payload.email.strip().lower()
    user = await db.scalar(select(User).where(User.email == email))

    if user is None or not verify_password(payload.password, user.hashed_password):
        # Same message for unknown email and wrong password — no user enumeration.
        logger.warning("Failed login attempt for email=%s", email)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, INVALID_CREDENTIALS_MESSAGE)
    if not user.is_active:
        logger.warning("Login rejected for deactivated user id=%s", user.id)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, INVALID_CREDENTIALS_MESSAGE)

    token = create_access_token(build_token_payload(user))
    data = LoginResponse(access_token=token, user_id=user.id, role=user.role).model_dump()
    logger.info("User id=%s logged in", user.id)
    return build_response(SUCCESS_CODE, LOGIN_SUCCESS_MESSAGE, data)
