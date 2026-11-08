"""Tests for request validation error handling."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel, Field

from app.core.config import Settings
from app.main import create_app


class ExamplePayload(BaseModel):
    name: str = Field(min_length=3)
    age: int = Field(ge=0)


@asynccontextmanager
async def build_test_client() -> AsyncIterator[AsyncClient]:
    settings = Settings(
        _env_file=None,
        project_name="test-validation",
        environment="test",
        database_url=None,
        cors_origins=[],
    )
    application = create_app(settings)
    router = APIRouter()

    @router.post("/test-schema")
    async def schema_endpoint(payload: ExamplePayload) -> dict[str, str | int]:
        return {"name": payload.name, "age": payload.age}

    application.include_router(router)

    async with application.router.lifespan_context(application):
        # Fake dependencies are installed after lifespan startup to avoid being overwritten by create_app lifespan.
        async with AsyncClient(
            transport=ASGITransport(app=application, raise_app_exceptions=False),
            base_url="http://test",
        ) as client:
            yield client


async def test_malformed_json_returns_400_problem_details() -> None:
    async with build_test_client() as client:
        response = await client.post(
            "/test-schema",
            content=b"{invalid json",
            headers={"Content-Type": "application/json"},
        )

    assert response.status_code == 400
    assert response.headers["content-type"].startswith("application/problem+json")

    data = response.json()
    assert data["status"] == 400
    assert data["title"] == "Bad Request"
    assert data["detail"] == "The request body contains malformed JSON."
    assert data["code"] == "malformed_request"
    assert data["instance"] == "/test-schema"
    assert "request_id" in data
    assert response.headers.get("X-Request-ID") == data["request_id"]


async def test_schema_validation_failure_returns_422_problem_details() -> None:
    async with build_test_client() as client:
        response = await client.post(
            "/test-schema",
            json={"name": "a", "age": -5},
        )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")

    data = response.json()
    assert data["status"] == 422
    assert "Unprocessable" in data["title"]
    assert data["detail"] == "One or more request fields are invalid."
    assert data["code"] == "validation_error"
    assert data["instance"] == "/test-schema"
    assert "request_id" in data
    assert response.headers.get("X-Request-ID") == data["request_id"]

    assert "errors" in data
    errors = data["errors"]
    assert isinstance(errors, list)
    assert len(errors) >= 2

    # Verify each validation issue has loc, code, and message
    for issue in errors:
        assert "loc" in issue
        assert "code" in issue
        assert "message" in issue
        assert isinstance(issue["loc"], list)
        assert isinstance(issue["code"], str)
        assert isinstance(issue["message"], str)

    error_fields = [issue["loc"][-1] for issue in errors]
    assert "name" in error_fields
    assert "age" in error_fields
