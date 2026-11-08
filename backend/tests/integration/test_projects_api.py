from typing import Any
from uuid import UUID

import pytest

from app.core.config import Settings

pytestmark = pytest.mark.skipif(
    not Settings().test_database_url,
    reason="Set APP_TEST_DATABASE_URL to an isolated PostgreSQL test database.",
)


async def test_create_list_get_update_and_delete_project(
    project_context: Any,
) -> None:
    client = project_context.client
    created = await client.post(
        "/api/v1/projects",
        json={"name": "  Reference project  ", "description": "A test project."},
    )

    assert created.status_code == 201
    project = created.json()
    assert project["name"] == "Reference project"
    assert project["description"] == "A test project."
    project_id = UUID(project["id"])
    assert created.headers["location"] == f"/api/v1/projects/{project_id}"

    listed = await client.get("/api/v1/projects")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["items"]] == [str(project_id)]

    fetched = await client.get(f"/api/v1/projects/{project_id}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Reference project"

    updated = await client.patch(
        f"/api/v1/projects/{project_id}",
        json={"name": "Updated project", "description": None},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Updated project"
    assert updated.json()["description"] is None

    deleted = await client.delete(f"/api/v1/projects/{project_id}")
    assert deleted.status_code == 204
    assert deleted.content == b""

    missing = await client.get(f"/api/v1/projects/{project_id}")
    assert missing.status_code == 404


async def test_client_cannot_choose_or_change_project_owner(
    project_context: Any,
) -> None:
    response = await project_context.client.post(
        "/api/v1/projects",
        json={"name": "Forged owner", "owner_subject": "someone-else"},
    )

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


async def test_project_ownership_is_enforced_for_every_operation(
    project_context: Any,
) -> None:
    client = project_context.client
    created = await client.post("/api/v1/projects", json={"name": "Private project"})
    project_id = created.json()["id"]

    project_context.principal.subject = "another-authenticated-user"

    listed = await client.get("/api/v1/projects")
    assert listed.status_code == 200
    assert listed.json()["items"] == []

    for response in (
        await client.get(f"/api/v1/projects/{project_id}"),
        await client.patch(f"/api/v1/projects/{project_id}", json={"name": "Hijack"}),
        await client.delete(f"/api/v1/projects/{project_id}"),
    ):
        assert response.status_code == 404


async def test_project_pagination_is_bounded_and_reports_more_rows(
    project_context: Any,
) -> None:
    client = project_context.client
    for name in ("First", "Second", "Third"):
        response = await client.post("/api/v1/projects", json={"name": name})
        assert response.status_code == 201

    page = await client.get("/api/v1/projects?limit=2&offset=0")
    assert page.status_code == 200
    assert len(page.json()["items"]) == 2
    assert page.json()["pagination"] == {
        "limit": 2,
        "offset": 0,
        "has_more": True,
    }


async def test_project_input_validation_returns_problem_details(
    project_context: Any,
) -> None:
    response = await project_context.client.post(
        "/api/v1/projects",
        json={"name": "   "},
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "validation_error"


async def test_malformed_json_returns_bad_request(
    project_context: Any,
) -> None:
    response = await project_context.client.post(
        "/api/v1/projects",
        content='{"name":',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"
