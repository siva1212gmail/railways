"""Controller tests for the auth module — login happy path + failure cases."""

import pytest
from httpx import AsyncClient

from app.common.constants import AUTH_FAILURE_CODE, FAILURE_CODE, SUCCESS_CODE
from app.common.security import decode_access_token

LOGIN_URL = "/api/v1/auth/login"


@pytest.fixture(autouse=True)
async def seeded_user(client: AsyncClient):
    response = await client.post(
        "/api/v1/user/signup",
        json={"name": "Carol", "email": "carol@test.com", "password": "Password123"},
    )
    assert response.status_code == 200
    return response.json()["data"]["user"]


async def test_login_success_returns_valid_jwt(client: AsyncClient, seeded_user) -> None:
    response = await client.post(LOGIN_URL, json={"email": "carol@test.com", "password": "Password123"})

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == SUCCESS_CODE
    claims = decode_access_token(body["data"]["access_token"])
    assert claims["sub"] == str(seeded_user["id"])
    assert claims["role"] == "user"
    assert body["data"]["token_type"] == "bearer"


async def test_login_wrong_password(client: AsyncClient, seeded_user) -> None:
    response = await client.post(LOGIN_URL, json={"email": "carol@test.com", "password": "WrongPass123"})

    assert response.status_code == 401
    assert response.json()["code"] == AUTH_FAILURE_CODE


async def test_login_unknown_email(client: AsyncClient) -> None:
    response = await client.post(LOGIN_URL, json={"email": "ghost@test.com", "password": "Password123"})

    assert response.status_code == 401
    assert response.json()["code"] == AUTH_FAILURE_CODE


async def test_login_validation_failure(client: AsyncClient, seeded_user) -> None:
    response = await client.post(LOGIN_URL, json={"email": "carol@test.com"})

    assert response.status_code == 422
    assert response.json()["code"] == FAILURE_CODE
