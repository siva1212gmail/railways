"""Controller tests for the user module — happy path + failure cases per endpoint."""

from httpx import AsyncClient

from app.common.constants import AUTH_FAILURE_CODE, FAILURE_CODE, SUCCESS_CODE

SIGNUP_URL = "/api/v1/user/signup"


async def _signup(client: AsyncClient, email: str, name: str = "Alice") -> dict:
    response = await client.post(
        SIGNUP_URL, json={"name": name, "email": email, "password": "Password123"}
    )
    assert response.status_code == 200, response.text
    return response.json()


async def test_signup_success(client: AsyncClient) -> None:
    response = await client.post(
        SIGNUP_URL,
        json={"name": "Alice", "email": "alice@test.com", "password": "Password123", "phone": "+91 9876543210"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == SUCCESS_CODE
    assert body["data"]["user"]["email"] == "alice@test.com"
    assert body["data"]["user"]["role"] == "user"
    assert "hashed_password" not in body["data"]["user"]


async def test_signup_validation_failure(client: AsyncClient) -> None:
    response = await client.post(
        SIGNUP_URL, json={"name": "Alice", "email": "not-an-email", "password": "short"}
    )

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == FAILURE_CODE
    assert body["data"]["errors"]


async def test_signup_missing_required_field(client: AsyncClient) -> None:
    response = await client.post(SIGNUP_URL, json={"email": "x@test.com", "password": "Password123"})

    assert response.status_code == 422
    fields = [error["field"] for error in response.json()["data"]["errors"]]
    assert any("name" in field for field in fields)


async def test_signup_wrong_type_rejected(client: AsyncClient) -> None:
    response = await client.post(SIGNUP_URL, json={"name": 123, "email": "t@t.com", "password": "Password123"})

    assert response.status_code == 422


async def test_signup_duplicate_email(client: AsyncClient) -> None:
    payload = {"name": "Alice", "email": "dup@test.com", "password": "Password123"}
    await client.post(SIGNUP_URL, json=payload)

    response = await client.post(SIGNUP_URL, json=payload)

    assert response.status_code == 409
    assert response.json()["code"] == FAILURE_CODE


async def test_view_user_success(client: AsyncClient, auth_headers: dict) -> None:
    user_id = (await _signup(client, "bob@test.com", "Bob"))["data"]["user"]["id"]

    response = await client.get(f"/api/v1/user/view-user/{user_id}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["code"] == SUCCESS_CODE
    assert response.json()["data"]["user"]["id"] == user_id


async def test_view_user_unauthorized(client: AsyncClient) -> None:
    response = await client.get("/api/v1/user/view-user/1")

    assert response.status_code == 401
    assert response.json()["code"] == AUTH_FAILURE_CODE


async def test_update_user_own_profile_success(client: AsyncClient, make_headers) -> None:
    user_id = (await _signup(client, "carol@test.com", "Carol"))["data"]["user"]["id"]

    response = await client.put(
        f"/api/v1/user/update-user/{user_id}", json={"name": "Caroline"}, headers=make_headers(user_id)
    )

    assert response.status_code == 200
    assert response.json()["data"]["user"]["name"] == "Caroline"


async def test_update_user_forbidden_for_other_user(client: AsyncClient, make_headers) -> None:
    user_id = (await _signup(client, "dave@test.com", "Dave"))["data"]["user"]["id"]
    intruder_headers = make_headers(user_id + 500)

    response = await client.put(
        f"/api/v1/user/update-user/{user_id}", json={"name": "Hacked"}, headers=intruder_headers
    )

    assert response.status_code == 403
    assert response.json()["code"] == FAILURE_CODE
