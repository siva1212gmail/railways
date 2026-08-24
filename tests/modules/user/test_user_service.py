"""Service tests for the user module."""

import pytest
from fastapi import HTTPException

from app.common.security import verify_password
from app.modules.user.model.user_model import User
from app.modules.user.schema.user_schema import SignupRequest, UserUpdateRequest
from app.modules.user.service import user_service


async def test_signup_hashes_password_and_normalizes_email(db_session) -> None:
    payload = SignupRequest(name="Alice", email="Alice@Test.COM", password="Password123")

    response = await user_service.signup(db_session, payload)

    user = await db_session.get(User, response["data"]["user"]["id"])
    assert user.email == "alice@test.com"
    assert user.hashed_password != "Password123"
    assert verify_password("Password123", user.hashed_password)
    assert user.role == "user"


async def test_signup_duplicate_email_raises_conflict(db_session) -> None:
    await user_service.signup(db_session, SignupRequest(name="A", email="dup@svc.com", password="Password123"))

    with pytest.raises(HTTPException) as exc_info:
        await user_service.signup(db_session, SignupRequest(name="B", email="DUP@svc.com", password="Password123"))

    assert exc_info.value.status_code == 409


async def test_get_user_not_found_raises(db_session) -> None:
    with pytest.raises(HTTPException) as exc_info:
        await user_service.get_user(db_session, 99999)

    assert exc_info.value.status_code == 404


async def test_update_user_rejects_non_owner_non_admin(db_session, user_factory) -> None:
    user = await user_factory(email="owner@test.com")
    intruder = {"sub": str(user.id + 1), "role": "user"}

    with pytest.raises(HTTPException) as exc_info:
        await user_service.update_user(db_session, user.id, UserUpdateRequest(name="X"), intruder)

    assert exc_info.value.status_code == 403


async def test_update_user_allows_admin(db_session, user_factory) -> None:
    user = await user_factory(email="target@test.com")
    admin = {"sub": "1", "role": "admin"}

    response = await user_service.update_user(db_session, user.id, UserUpdateRequest(name="Renamed"), admin)

    assert response["data"]["user"]["name"] == "Renamed"
