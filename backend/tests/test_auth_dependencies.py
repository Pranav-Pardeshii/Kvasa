from httpx import AsyncClient


async def test_protected_projects_endpoint_rejects_missing_token(
    client: AsyncClient,
) -> None:
    response = await client.get("/api/v1/projects")

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "authentication_required"


async def test_protected_projects_endpoint_fails_closed_without_auth_configuration(
    client: AsyncClient,
) -> None:
    response = await client.get(
        "/api/v1/projects",
        headers={"Authorization": "Bearer syntactically-present-token"},
    )

    assert response.status_code == 503
    assert response.json()["code"] == "service_unavailable"
