import pytest
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def error_app():
    settings = Settings(
        _env_file=None,
        project_name="error-test-app",
        environment="test",
        database_url=None,
        cors_origins=["http://localhost:5173"],
    )
    app = create_app(settings)

    @app.get("/test-500-unhandled")
    async def crash():
        raise RuntimeError(
            "Secret database connection string postgresql://admin:supersecret@db:5432"
        )

    @app.get("/test-429-rate-limited")
    async def rate_limited():
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please slow down.",
            headers={"Retry-After": "30"},
        )

    @app.get("/test-502-bad-gateway")
    async def bad_gateway():
        raise HTTPException(
            status_code=502,
            detail="Upstream AI provider error.",
        )

    return app


async def test_unhandled_exception_returns_500_problem_details_with_no_leakage(error_app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=error_app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        response = await client.get("/test-500-unhandled")

    assert response.status_code == 500
    assert response.headers["content-type"].startswith("application/problem+json")

    data = response.json()
    assert data["status"] == 500
    assert data["title"] == "Internal Server Error"
    assert data["detail"] == "An unexpected error occurred. Please try again later."
    assert data["code"] == "internal_error"
    assert "request_id" in data
    assert data["request_id"] is not None

    # Verify no secret or stack trace leakage in the response body
    assert "supersecret" not in response.text
    assert "RuntimeError" not in response.text
    assert "Traceback" not in response.text

    # Verify X-Request-ID header is present on 500 and equals the body's request_id
    assert "X-Request-ID" in response.headers
    assert response.headers["X-Request-ID"] == data["request_id"]


async def test_error_response_preserves_cors_headers(error_app) -> None:
    # Verifies CORS middleware is outermost and runs on error responses
    async with AsyncClient(
        transport=ASGITransport(app=error_app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        response = await client.get(
            "/nonexistent-endpoint",
            headers={"Origin": "http://localhost:5173"},
        )

    assert response.status_code == 404
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


async def test_not_found_returns_problem_details_with_request_id(error_app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=error_app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        response = await client.get("/nonexistent-endpoint")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")

    data = response.json()
    assert data["status"] == 404
    assert data["code"] == "resource_not_found"
    assert "request_id" in data
    assert response.headers.get("X-Request-ID") == data["request_id"]


async def test_rate_limit_error_returns_problem_details_and_retry_after(error_app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=error_app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        response = await client.get("/test-429-rate-limited")

    assert response.status_code == 429
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.headers.get("Retry-After") == "30"

    data = response.json()
    assert data["status"] == 429
    assert data["code"] == "rate_limit_exceeded"
    assert data["detail"] == "Too many requests. Please slow down."
    assert "request_id" in data
    assert response.headers.get("X-Request-ID") == data["request_id"]


async def test_bad_gateway_returns_problem_details(error_app) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=error_app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        response = await client.get("/test-502-bad-gateway")

    assert response.status_code == 502
    assert response.headers["content-type"].startswith("application/problem+json")

    data = response.json()
    assert data["status"] == 502
    assert data["code"] == "bad_gateway"
    assert data["detail"] == "Upstream AI provider error."
    assert "request_id" in data
    assert response.headers.get("X-Request-ID") == data["request_id"]
