"""Tests for authentication dependencies in app.api.v1.deps."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter
from httpx import ASGITransport, AsyncClient

from app.api.v1.deps import CurrentPrincipal, OptionalPrincipal
from app.core.config import Settings
from app.infrastructure.auth.supabase import (
    AuthProviderUnavailable,
    InvalidAccessToken,
)
from app.main import create_app


class FakeVerifier:
    def __init__(self, mode: str = "valid", subject: str = "user-123") -> None:
        self.mode = mode
        self.subject = subject

    async def verify(self, token: str) -> str:
        if self.mode == "invalid":
            raise InvalidAccessToken("The access token is expired or invalid.")
        if self.mode == "unavailable":
            raise AuthProviderUnavailable("Auth provider connection failed.")
        return self.subject


@asynccontextmanager
async def build_test_client(
    verifier: FakeVerifier | None,
) -> AsyncIterator[AsyncClient]:
    settings = Settings(
        _env_file=None,
        project_name="test-deps-auth",
        environment="test",
        database_url=None,
        cors_origins=[],
    )
    application = create_app(settings)
    router = APIRouter()

    @router.get("/test-protected")
    async def protected_endpoint(principal: CurrentPrincipal) -> dict[str, str]:
        return {"subject": principal.subject}

    @router.get("/test-optional")
    async def optional_endpoint(principal: OptionalPrincipal) -> dict[str, str | None]:
        return {"subject": principal.subject if principal else None}

    application.include_router(router)

    async with application.router.lifespan_context(application):
        application.state.supabase_jwt_verifier = verifier
        async with AsyncClient(
            transport=ASGITransport(app=application, raise_app_exceptions=False),
            base_url="http://test",
        ) as client:
            yield client


async def test_no_authorization_header_returns_401() -> None:
    async with build_test_client(FakeVerifier(mode="valid")) as client:
        response = await client.get("/test-protected")

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.headers.get("www-authenticate") == "Bearer"

    data = response.json()
    assert data["status"] == 401
    assert data["code"] == "authentication_required"
    assert data["detail"] == "A valid bearer access token is required."
    assert "request_id" in data
    assert response.headers.get("X-Request-ID") == data["request_id"]


async def test_non_bearer_scheme_returns_401() -> None:
    async with build_test_client(FakeVerifier(mode="valid")) as client:
        response = await client.get(
            "/test-protected",
            headers={"Authorization": "Basic dXNlcjpwYXNz"},
        )

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.headers.get("www-authenticate") == "Bearer"

    data = response.json()
    assert data["status"] == 401
    assert data["code"] == "authentication_required"
    assert "request_id" in data
    assert response.headers.get("X-Request-ID") == data["request_id"]


async def test_verifier_raises_invalid_access_token_returns_401() -> None:
    async with build_test_client(FakeVerifier(mode="invalid")) as client:
        response = await client.get(
            "/test-protected",
            headers={"Authorization": "Bearer expired-or-invalid-token"},
        )

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.headers.get("www-authenticate") == "Bearer"

    data = response.json()
    assert data["status"] == 401
    assert data["code"] == "authentication_required"
    assert data["detail"] == "The supplied access token is invalid or expired."
    assert "request_id" in data
    assert response.headers.get("X-Request-ID") == data["request_id"]


async def test_verifier_raises_auth_provider_unavailable_returns_503() -> None:
    async with build_test_client(FakeVerifier(mode="unavailable")) as client:
        response = await client.get(
            "/test-protected",
            headers={"Authorization": "Bearer any-token"},
        )

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")

    data = response.json()
    assert data["status"] == 503
    assert data["code"] == "service_unavailable"
    assert data["detail"] == "Authentication verification is temporarily unavailable."
    assert "request_id" in data
    assert response.headers.get("X-Request-ID") == data["request_id"]


async def test_no_verifier_configured_on_app_state_returns_503() -> None:
    async with build_test_client(None) as client:
        response = await client.get(
            "/test-protected",
            headers={"Authorization": "Bearer any-token"},
        )

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")

    data = response.json()
    assert data["status"] == 503
    assert data["code"] == "service_unavailable"
    assert data["detail"] == "Supabase authentication is not configured."
    assert "request_id" in data
    assert response.headers.get("X-Request-ID") == data["request_id"]


async def test_valid_token_returns_200_and_principal() -> None:
    expected_subject = "user-uuid-12345"
    async with build_test_client(FakeVerifier(mode="valid", subject=expected_subject)) as client:
        response = await client.get(
            "/test-protected",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 200
    assert response.json() == {"subject": expected_subject}
    assert "X-Request-ID" in response.headers


async def test_optional_principal_allows_anonymous_when_header_absent() -> None:
    async with build_test_client(None) as client:
        response = await client.get("/test-optional")

    assert response.status_code == 200
    assert response.json() == {"subject": None}


async def test_optional_principal_verifies_token_when_header_present() -> None:
    async with build_test_client(FakeVerifier(mode="valid", subject="opt-user-1")) as client:
        response = await client.get(
            "/test-optional",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 200
    assert response.json() == {"subject": "opt-user-1"}


async def test_optional_principal_rejects_invalid_token_with_401() -> None:
    async with build_test_client(FakeVerifier(mode="invalid")) as client:
        response = await client.get(
            "/test-optional",
            headers={"Authorization": "Bearer invalid-token"},
        )

    assert response.status_code == 401
    assert response.json()["code"] == "authentication_required"
