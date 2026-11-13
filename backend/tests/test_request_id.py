import re

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.main import create_app

UUID_REGEX = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


@pytest.fixture
def app():
    settings = Settings(
        _env_file=None,
        project_name="request-id-test-app",
        environment="test",
        database_url=None,
        cors_origins=[],
    )
    return create_app(settings)


async def test_request_id_generated_when_absent(app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    generated_id = response.headers["X-Request-ID"]
    assert UUID_REGEX.match(generated_id)


async def test_request_id_echoed_when_valid(app) -> None:
    valid_custom_id = "custom-req-id-12345"
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get(
            "/api/v1/health/live",
            headers={"X-Request-ID": valid_custom_id},
        )

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID") == valid_custom_id


@pytest.mark.parametrize(
    "unsafe_id",
    [
        "short",  # < 8 chars
        "a" * 65,  # > 64 chars
        "invalid id with spaces",
        "invalid@email.com",
        "<script>alert(1)</script>",
        "id;drop table users;",
        "header\r\ninjection",
    ],
)
async def test_unsafe_request_id_is_rejected_and_replaced(app, unsafe_id: str) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get(
            "/api/v1/health/live",
            headers={"X-Request-ID": unsafe_id},
        )

    assert response.status_code == 200
    returned_id = response.headers.get("X-Request-ID")
    assert returned_id is not None
    assert returned_id != unsafe_id
    assert UUID_REGEX.match(returned_id)


async def test_request_id_present_in_validation_error_body(app) -> None:
    custom_id = "trace-validation-error-99"
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        # Invalid source payload (missing required url or content)
        response = await client.post(
            "/api/v1/sources",
            headers={
                "X-Request-ID": custom_id,
                "Authorization": "Bearer test-token",
            },
            json={},
        )

    assert "X-Request-ID" in response.headers
    data = response.json()
    assert "request_id" in data
    assert data["request_id"] == response.headers["X-Request-ID"]
