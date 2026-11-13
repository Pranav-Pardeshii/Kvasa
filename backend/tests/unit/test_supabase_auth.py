import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.infrastructure.auth.supabase import (
    AuthProviderUnavailable,
    InvalidAccessToken,
    SupabaseJWTVerifier,
)

SUPABASE_URL = "https://example.supabase.co"
ISSUER = f"{SUPABASE_URL}/auth/v1"
KEY_ID = "reference-test-key"


@pytest.fixture(scope="module")
def signing_material() -> tuple[Any, dict[str, Any]]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
    public_jwk.update({"kid": KEY_ID, "alg": "RS256", "use": "sig", "key_ops": ["verify"]})
    return private_key, public_jwk


@pytest.fixture
async def verifier(
    signing_material: tuple[Any, dict[str, Any]],
) -> AsyncIterator[SupabaseJWTVerifier]:
    _, public_jwk = signing_material

    def handle_jwks(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"keys": [public_jwk]})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handle_jwks))
    yield SupabaseJWTVerifier(SUPABASE_URL, http_client=client)
    await client.aclose()


def create_token(
    private_key: Any,
    *,
    issuer: str = ISSUER,
    audience: str = "authenticated",
    subject: str = "user-reference-001",
    expires_in: timedelta = timedelta(minutes=5),
    algorithm: str = "RS256",
    key_id: str = KEY_ID,
) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": subject,
            "aud": audience,
            "iss": issuer,
            "iat": int(now.timestamp()),
            "exp": int((now + expires_in).timestamp()),
        },
        private_key,
        algorithm=algorithm,
        headers={"kid": key_id},
    )


async def test_supabase_url_must_be_secure_and_origin_only() -> None:
    with pytest.raises(ValueError):
        SupabaseJWTVerifier("http://example.supabase.co")

    with pytest.raises(ValueError):
        SupabaseJWTVerifier("https://example.supabase.co/unexpected/path")

    with pytest.raises(ValueError):
        SupabaseJWTVerifier("https://example.supabase.co?override=1")

    local_verifier = SupabaseJWTVerifier("http://127.0.0.1:54321")
    assert local_verifier.jwks_url == "http://127.0.0.1:54321/auth/v1/.well-known/jwks.json"
    await local_verifier.aclose()


async def test_verifies_valid_asymmetric_token(
    verifier: SupabaseJWTVerifier,
    signing_material: tuple[Any, dict[str, Any]],
) -> None:
    token = create_token(signing_material[0])

    assert await verifier.verify(token) == "user-reference-001"


@pytest.mark.parametrize(
    ("claim", "value"),
    [
        ("iss", "https://attacker.example/auth/v1"),
        ("aud", "anon"),
        ("sub", ""),
    ],
)
async def test_rejects_tokens_with_invalid_identity_claims(
    verifier: SupabaseJWTVerifier,
    signing_material: tuple[Any, dict[str, Any]],
    claim: str,
    value: str,
) -> None:
    kwargs = {"issuer": ISSUER, "audience": "authenticated", "subject": "user-reference-001"}
    if claim == "iss":
        kwargs["issuer"] = value
    elif claim == "aud":
        kwargs["audience"] = value
    else:
        kwargs["subject"] = value

    token = create_token(signing_material[0], **kwargs)

    with pytest.raises(InvalidAccessToken):
        await verifier.verify(token)


async def test_rejects_subject_longer_than_database_owner_column(
    verifier: SupabaseJWTVerifier,
    signing_material: tuple[Any, dict[str, Any]],
) -> None:
    token = create_token(signing_material[0], subject="s" * 256)

    with pytest.raises(InvalidAccessToken):
        await verifier.verify(token)


async def test_rejects_expired_token(
    verifier: SupabaseJWTVerifier,
    signing_material: tuple[Any, dict[str, Any]],
) -> None:
    token = create_token(signing_material[0], expires_in=timedelta(seconds=-120))

    with pytest.raises(InvalidAccessToken):
        await verifier.verify(token)


async def test_rejects_token_with_invalid_signature(
    verifier: SupabaseJWTVerifier,
) -> None:
    wrong_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    token = create_token(wrong_private_key)

    with pytest.raises(InvalidAccessToken):
        await verifier.verify(token)


async def test_rejects_symmetric_algorithm(
    verifier: SupabaseJWTVerifier,
) -> None:
    token = jwt.encode(
        {
            "sub": "user-reference-001",
            "aud": "authenticated",
            "iss": ISSUER,
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        "not-a-supabase-secret-with-at-least-32-bytes",
        algorithm="HS256",
        headers={"kid": KEY_ID},
    )

    with pytest.raises(InvalidAccessToken):
        await verifier.verify(token)


async def test_unknown_key_id_is_rejected_after_refresh(
    verifier: SupabaseJWTVerifier,
    signing_material: tuple[Any, dict[str, Any]],
) -> None:
    token = create_token(signing_material[0], key_id="unknown-key")

    with pytest.raises(InvalidAccessToken):
        await verifier.verify(token)


async def test_jwks_network_failure_is_reported_as_provider_unavailable() -> None:
    def fail_on_fetch(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("test network failure")

    network_client = httpx.AsyncClient(transport=httpx.MockTransport(fail_on_fetch))
    network_verifier = SupabaseJWTVerifier(SUPABASE_URL, http_client=network_client)
    rsa_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    valid_shape_token = create_token(rsa_key)
    try:
        with pytest.raises(AuthProviderUnavailable):
            await network_verifier.verify(valid_shape_token)
    finally:
        await network_client.aclose()
