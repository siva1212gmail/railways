"""Controller tests for the patient module — happy path + failure cases per endpoint."""

from httpx import AsyncClient

from app.common.constants import SUCCESS_CODE

CREATE_URL = "/api/v1/patient/create-patient"
LIST_URL = "/api/v1/patient/list-patients"


async def test_create_patient_success(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.post(
        CREATE_URL,
        json={"name": "John Doe", "age": 30, "dob": "1994-05-01", "phone": "9876543210", "address": "221B Baker St"},
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["code"] == SUCCESS_CODE
    assert body["data"]["patient"]["created_by"] == 1  # from token sub, not the body
    assert body["data"]["patient"]["is_active"] is True


async def test_create_patient_age_out_of_range(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.post(
        CREATE_URL,
        json={"name": "Methuselah", "age": 200, "dob": "-3800-01-01", "phone": "9876543210"},
        headers=auth_headers,
    )

    assert response.status_code == 422


async def test_create_patient_future_dob_rejected(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.post(
        CREATE_URL,
        json={"name": "Time Traveler", "age": 1, "dob": "2999-01-01", "phone": "9876543210"},
        headers=auth_headers,
    )

    assert response.status_code == 422


async def test_create_patient_missing_required_field(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.post(CREATE_URL, json={"name": "No DOB", "age": 30, "phone": "9876543210"}, headers=auth_headers)

    assert response.status_code == 422


async def test_create_patient_unauthorized(client: AsyncClient) -> None:
    response = await client.post(
        CREATE_URL, json={"name": "Anon", "age": 30, "dob": "1994-05-01", "phone": "9876543210"}
    )

    assert response.status_code == 401


async def test_list_patients_search_by_name_and_phone(client: AsyncClient, auth_headers: dict, patient_factory) -> None:
    await patient_factory(name="Alice Smith", phone="9000000001")
    await patient_factory(name="Bob Jones", phone="9000000002")

    by_name = await client.get(f"{LIST_URL}?search=alice", headers=auth_headers)
    by_phone = await client.get(f"{LIST_URL}?search=9000000002", headers=auth_headers)

    assert by_name.json()["data"]["pagination"]["total_items"] == 1
    assert by_name.json()["data"]["items"][0]["name"] == "Alice Smith"
    assert by_phone.json()["data"]["items"][0]["name"] == "Bob Jones"


async def test_list_patients_excludes_soft_deleted(client: AsyncClient, auth_headers: dict, patient_factory) -> None:
    kept = await patient_factory(name="Kept")
    deleted = await patient_factory(name="Deleted")

    await client.delete(f"/api/v1/patient/delete-patient/{deleted.id}", headers=auth_headers)
    response = await client.get(LIST_URL, headers=auth_headers)

    names = [item["name"] for item in response.json()["data"]["items"]]
    assert names == ["Kept"]
    assert kept.is_active is True


async def test_view_patient_success_and_not_found(client: AsyncClient, auth_headers: dict, patient_factory) -> None:
    patient = await patient_factory()

    found = await client.get(f"/api/v1/patient/view-patient/{patient.id}", headers=auth_headers)
    missing = await client.get("/api/v1/patient/view-patient/99999", headers=auth_headers)

    assert found.status_code == 200
    assert found.json()["data"]["patient"]["id"] == patient.id
    assert missing.status_code == 404


async def test_update_patient_success(client: AsyncClient, auth_headers: dict, patient_factory) -> None:
    patient = await patient_factory()

    response = await client.put(
        f"/api/v1/patient/update-patient/{patient.id}",
        json={"address": "New Address", "age": 31},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["data"]["patient"]["address"] == "New Address"
    assert response.json()["data"]["patient"]["age"] == 31


async def test_delete_patient_soft_deletes_only(client: AsyncClient, auth_headers: dict, patient_factory) -> None:
    patient = await patient_factory()

    response = await client.delete(f"/api/v1/patient/delete-patient/{patient.id}", headers=auth_headers)
    view = await client.get(f"/api/v1/patient/view-patient/{patient.id}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["data"]["is_active"] is False
    assert view.status_code == 200  # row still exists
    assert view.json()["data"]["patient"]["is_active"] is False
