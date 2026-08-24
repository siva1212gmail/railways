"""Service tests for the auth module."""

import pytest
from fastapi import HTTPException

from app.common.security import decode_access_token
from app.modules.auth.schema.auth_schema import LoginRequest
from app.modules.auth.service import auth_service


async def test_login_returns_decodable_token_with_claims(db_session, user_factory) -> None:
    user = await user_factory(email="dave@test.com")

    response = await auth_service.login(db_session, LoginRequest(email="dave@test.com", password="Password123"))

    claims = decode_access_token(response["data"]["access_token"])
    assert claims["sub"] == str(user.id)
    assert claims["role"] == "user"
    assert "exp" in claims


async def test_login_invalid_password_raises_unauthorized(db_session, user_factory) -> None:
    await user_factory(email="erin@test.com")

    with pytest.raises(HTTPException) as exc_info:
        await auth_service.login(db_session, LoginRequest(email="erin@test.com", password="BadPassword1"))

    assert exc_info.value.status_code == 401


async def test_login_deactivated_user_raises_unauthorized(db_session, user_factory) -> None:
    user = await user_factory(email="frank@test.com")
    user.is_active = False
    await db_session.flush()

    with pytest.raises(HTTPException) as exc_info:
        await auth_service.login(db_session, LoginRequest(email="frank@test.com", password="Password123"))

    assert exc_info.value.status_code == 401
