"""Controller tests for the doctor module — happy path + failure cases per endpoint."""

from httpx import AsyncClient

ADD_URL = "/api/v1/doctor/add-doctor"
LIST_URL = "/api/v1/doctor/list-doctors"


async def test_add_doctor_success_promotes_role(client: AsyncClient, auth_headers: dict, user_factory) -> None:
    user = await user_factory(email="doc@test.com")

    response = await client.post(
        ADD_URL,
        json={"user_id": user.id, "specialization": "Cardiology", "license_number": "LIC-100", "years_experience": 5},
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["data"]["doctor"]["user_id"] == user.id
    assert body["data"]["doctor"]["license_number"] == "LIC-100"

    view = await client.get(f"/api/v1/user/view-user/{user.id}", headers=auth_headers)
    assert view.json()["data"]["user"]["role"] == "doctor"


async def test_add_doctor_requires_admin(client: AsyncClient, make_headers, user_factory) -> None:
    user = await user_factory(email="plain@test.com")

    response = await client.post(
        ADD_URL,
        json={"user_id": user.id, "specialization": "Cardiology", "license_number": "LIC-101"},
        headers=make_headers(user.id, role="user"),
    )

    assert response.status_code == 403


async def test_add_doctor_validation_failure(client: AsyncClient, auth_headers: dict, user_factory) -> None:
    user = await user_factory(email="neg@test.com")

    response = await client.post(
        ADD_URL,
        json={"user_id": user.id, "specialization": "Cardiology", "license_number": "LIC-102", "years_experience": -1},
        headers=auth_headers,
    )

    assert response.status_code == 422


async def test_add_doctor_unknown_user(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.post(
        ADD_URL,
        json={"user_id": 99999, "specialization": "Cardiology", "license_number": "LIC-103"},
        headers=auth_headers,
    )

    assert response.status_code == 404


async def test_add_doctor_duplicate_license(client: AsyncClient, auth_headers: dict, doctor_factory, user_factory) -> None:
    await doctor_factory(license_number="LIC-DUP")
    other_user = await user_factory(email="second@test.com")

    response = await client.post(
        ADD_URL,
        json={"user_id": other_user.id, "specialization": "Neurology", "license_number": "lic-dup"},
        headers=auth_headers,
    )

    assert response.status_code == 409


async def test_list_doctors_paginated_and_filtered(client: AsyncClient, auth_headers: dict, doctor_factory) -> None:
    await doctor_factory(specialization="Cardiology")
    await doctor_factory(specialization="Neurology")

    all_doctors = await client.get(LIST_URL, headers=auth_headers)
    filtered = await client.get(f"{LIST_URL}?specialization=cardio", headers=auth_headers)
    bad_page = await client.get(f"{LIST_URL}?page=0", headers=auth_headers)

    assert all_doctors.status_code == 200
    assert all_doctors.json()["data"]["pagination"]["total_items"] == 2
    items = filtered.json()["data"]["items"]
    assert len(items) == 1 and items[0]["specialization"] == "Cardiology"
    assert bad_page.status_code == 422  # page must be >= 1 (schema-validated query param)


async def test_view_doctor_success_and_not_found(client: AsyncClient, auth_headers: dict, doctor_factory) -> None:
    doctor = await doctor_factory()

    found = await client.get(f"/api/v1/doctor/view-doctor/{doctor.id}", headers=auth_headers)
    missing = await client.get("/api/v1/doctor/view-doctor/99999", headers=auth_headers)

    assert found.status_code == 200
    assert found.json()["data"]["doctor"]["id"] == doctor.id
    assert missing.status_code == 404


async def test_update_doctor_by_admin(client: AsyncClient, auth_headers: dict, doctor_factory) -> None:
    doctor = await doctor_factory()

    response = await client.put(
        f"/api/v1/doctor/update-doctor/{doctor.id}",
        json={"specialization": "Dermatology", "years_experience": 10},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["data"]["doctor"]["specialization"] == "Dermatology"


async def test_update_doctor_by_self_allowed(client: AsyncClient, make_headers, user_factory, doctor_factory) -> None:
    owner = await user_factory(email="selfdoc@test.com")
    doctor = await doctor_factory(user_id=owner.id)

    response = await client.put(
        f"/api/v1/doctor/update-doctor/{doctor.id}",
        json={"years_experience": 7},
        headers=make_headers(owner.id, role="doctor"),
    )

    assert response.status_code == 200


async def test_update_doctor_forbidden_for_other_doctor(
    client: AsyncClient, make_headers, user_factory, doctor_factory
) -> None:
    owner = await user_factory(email="ownerdoc@test.com")
    doctor = await doctor_factory(user_id=owner.id)
    other = await user_factory(email="otherdoc@test.com")

    response = await client.put(
        f"/api/v1/doctor/update-doctor/{doctor.id}",
        json={"specialization": "Hacked"},
        headers=make_headers(other.id, role="doctor"),
    )

    assert response.status_code == 403
