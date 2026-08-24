"""Smoke tests for the health endpoint — proves the full stack wires up."""

from httpx import AsyncClient

from app.common.constants import SUCCESS_CODE


async def test_health_returns_standard_envelope(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == SUCCESS_CODE
    assert body["message"]
    assert body["data"]["status"] == "healthy"
