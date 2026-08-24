"""Controller tests for the assignment module — happy path + failure cases per endpoint."""

from httpx import AsyncClient

ASSIGN_URL = "/api/v1/assignment/assign-doctor"


async def test_assign_doctor_success(client: AsyncClient, auth_headers: dict, patient_factory, doctor_factory) -> None:
    patient = await patient_factory()
    doctor = await doctor_factory()

    response = await client.post(
        ASSIGN_URL,
        json={"patient_id": patient.id, "doctor_id": doctor.id, "notes": "routine checkup"},
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["data"]["assignment"]["assigned_by"] == 1  # from token sub
    assert body["data"]["assignment"]["is_active"] is True


async def test_assign_doctor_allowed_for_doctor_role(
    client: AsyncClient, make_headers, patient_factory, doctor_factory
) -> None:
    patient = await patient_factory()
    doctor = await doctor_factory()

    response = await client.post(
        ASSIGN_URL,
        json={"patient_id": patient.id, "doctor_id": doctor.id},
        headers=make_headers(2, role="doctor"),
    )

    assert response.status_code == 200


async def test_assign_doctor_forbidden_for_plain_user(
    client: AsyncClient, make_headers, patient_factory, doctor_factory
) -> None:
    patient = await patient_factory()
    doctor = await doctor_factory()

    response = await client.post(
        ASSIGN_URL,
        json={"patient_id": patient.id, "doctor_id": doctor.id},
        headers=make_headers(3, role="user"),
    )

    assert response.status_code == 403


async def test_assign_doctor_validation_failure(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.post(ASSIGN_URL, json={"patient_id": 1}, headers=auth_headers)

    assert response.status_code == 422


async def test_assign_doctor_unknown_patient(client: AsyncClient, auth_headers: dict, doctor_factory) -> None:
    doctor = await doctor_factory()

    response = await client.post(
        ASSIGN_URL, json={"patient_id": 99999, "doctor_id": doctor.id}, headers=auth_headers
    )

    assert response.status_code == 404


async def test_assign_doctor_unknown_doctor(client: AsyncClient, auth_headers: dict, patient_factory) -> None:
    patient = await patient_factory()

    response = await client.post(
        ASSIGN_URL, json={"patient_id": patient.id, "doctor_id": 99999}, headers=auth_headers
    )

    assert response.status_code == 404


async def test_assign_doctor_duplicate_active_pair(
    client: AsyncClient, auth_headers: dict, patient_factory, doctor_factory
) -> None:
    patient = await patient_factory()
    doctor = await doctor_factory()
    payload = {"patient_id": patient.id, "doctor_id": doctor.id}
    first = await client.post(ASSIGN_URL, json=payload, headers=auth_headers)
    second = await client.post(ASSIGN_URL, json=payload, headers=auth_headers)

    assert first.status_code == 200
    assert second.status_code == 409


async def test_list_by_patient_includes_unassigned_history(
    client: AsyncClient, auth_headers: dict, patient_factory, doctor_factory
) -> None:
    patient = await patient_factory()
    d1 = await doctor_factory()
    d2 = await doctor_factory()
    a1 = await client.post(ASSIGN_URL, json={"patient_id": patient.id, "doctor_id": d1.id}, headers=auth_headers)
    await client.post(ASSIGN_URL, json={"patient_id": patient.id, "doctor_id": d2.id}, headers=auth_headers)
    await client.delete(f"/api/v1/assignment/unassign/{a1.json()['data']['assignment']['id']}", headers=auth_headers)

    response = await client.get(f"/api/v1/assignment/list-by-patient/{patient.id}", headers=auth_headers)

    assignments = response.json()["data"]["assignments"]
    assert response.json()["data"]["total"] == 2
    assert sorted(item["is_active"] for item in assignments) == [False, True]


async def test_list_by_doctor(client: AsyncClient, auth_headers: dict, patient_factory, doctor_factory) -> None:
    doctor = await doctor_factory()
    await patient_factory()
    await client.post(ASSIGN_URL, json={"patient_id": (await patient_factory()).id, "doctor_id": doctor.id}, headers=auth_headers)

    response = await client.get(f"/api/v1/assignment/list-by-doctor/{doctor.id}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["data"]["total"] == 1


async def test_unassign_soft_deletes(client: AsyncClient, auth_headers: dict, assignment_factory) -> None:
    assignment = await assignment_factory()

    response = await client.delete(f"/api/v1/assignment/unassign/{assignment.id}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["data"]["is_active"] is False


async def test_unassign_not_found(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.delete("/api/v1/assignment/unassign/99999", headers=auth_headers)

    assert response.status_code == 404
