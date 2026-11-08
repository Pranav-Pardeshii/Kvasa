"""Asymmetric Supabase access-token verification using the project's JWKS endpoint."""

import asyncio
import time
from typing import Any, cast
from urllib.parse import urlsplit

import httpx
import jwt
from jwt.exceptions import InvalidTokenError, PyJWKError

ALLOWED_ALGORITHMS = frozenset({"ES256", "RS256"})
UNKNOWN_KEY_REFRESH_INTERVAL_SECONDS = 30


class InvalidAccessToken(Exception):
    """The supplied JWT is malformed, untrusted or has invalid claims."""


class AuthProviderUnavailable(Exception):
    """The Supabase JWKS endpoint cannot currently be used."""


class SupabaseJWTVerifier:
    def __init__(
        self,
        supabase_url: str,
        audience: str = "authenticated",
        *,
        http_client: httpx.AsyncClient | None = None,
        cache_ttl_seconds: int = 300,
    ) -> None:
        parsed_url = urlsplit(supabase_url.rstrip("/"))
        hostname = (parsed_url.hostname or "").lower()
        local_http_allowed = hostname in {"localhost", "127.0.0.1", "::1"}
        secure_scheme = parsed_url.scheme == "https" or (
            parsed_url.scheme == "http" and local_http_allowed
        )
        if (
            not secure_scheme
            or not parsed_url.netloc
            or parsed_url.username is not None
            or parsed_url.password is not None
            or parsed_url.path not in {"", "/"}
            or parsed_url.query
            or parsed_url.fragment
        ):
            raise ValueError(
                "APP_SUPABASE_URL must be an HTTPS origin (HTTP is allowed only for loopback)."
            )

        self.issuer = f"{supabase_url.rstrip('/')}/auth/v1"
        self.jwks_url = f"{self.issuer}/.well-known/jwks.json"
        self.audience = audience
        self.cache_ttl_seconds = min(max(cache_ttl_seconds, 1), 600)
        self._http_client = http_client or httpx.AsyncClient(
            timeout=httpx.Timeout(5.0, connect=3.0),
            follow_redirects=False,
        )
        self._owns_http_client = http_client is None
        self._keys_by_id: dict[str, dict[str, Any]] = {}
        self._cached_at = 0.0
        self._last_unknown_key_refresh_at: float | None = None
        self._cache_lock = asyncio.Lock()

    async def aclose(self) -> None:
        if self._owns_http_client:
            await self._http_client.aclose()

    async def verify(self, token: str) -> str:
        try:
            header = jwt.get_unverified_header(token)
        except InvalidTokenError as exc:
            raise InvalidAccessToken("Malformed access token.") from exc

        algorithm = header.get("alg")
        key_id = header.get("kid")
        if algorithm not in ALLOWED_ALGORITHMS or not isinstance(key_id, str) or not key_id:
            raise InvalidAccessToken("Unsupported access-token signing header.")

        jwk = await self._get_signing_key(key_id)
        if jwk.get("alg") not in (None, algorithm):
            raise InvalidAccessToken("The signing key algorithm does not match the token.")
        if jwk.get("use") not in (None, "sig"):
            raise InvalidAccessToken("The selected key is not a signing key.")
        key_operations = jwk.get("key_ops")
        if isinstance(key_operations, list) and "verify" not in key_operations:
            raise InvalidAccessToken("The selected key cannot verify signatures.")

        try:
            signing_key = jwt.PyJWK.from_dict(jwk, algorithm=algorithm).key
            claims = jwt.decode(
                token,
                signing_key,
                algorithms=[algorithm],
                audience=self.audience,
                issuer=self.issuer,
                leeway=30,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except (InvalidTokenError, PyJWKError, TypeError, ValueError) as exc:
            raise InvalidAccessToken("Access token verification failed.") from exc

        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject.strip() or len(subject) > 255:
            raise InvalidAccessToken("Access token subject is missing or invalid.")
        return subject

    async def _get_signing_key(self, key_id: str) -> dict[str, Any]:
        async with self._cache_lock:
            now = time.monotonic()
            cache_expired = now - self._cached_at >= self.cache_ttl_seconds
            if cache_expired or not self._keys_by_id:
                await self._refresh_keys()

            key = self._keys_by_id.get(key_id)
            if key is None:
                # Permit one early refresh after a potential rotation, but do not let
                # arbitrary attacker-controlled kid values trigger unbounded JWKS traffic.
                now = time.monotonic()
                last_refresh = self._last_unknown_key_refresh_at
                if (
                    last_refresh is None
                    or now - last_refresh >= UNKNOWN_KEY_REFRESH_INTERVAL_SECONDS
                ):
                    self._last_unknown_key_refresh_at = now
                    await self._refresh_keys()
                    key = self._keys_by_id.get(key_id)

        if key is None:
            raise InvalidAccessToken("No trusted signing key matches this token.")
        return key

    async def _refresh_keys(self) -> None:
        try:
            response = await self._http_client.get(self.jwks_url)
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise AuthProviderUnavailable("Supabase signing keys are unavailable.") from exc

        if not isinstance(payload, dict):
            raise AuthProviderUnavailable("Supabase returned an invalid JWKS document.")

        payload_dict = cast(dict[str, Any], payload)
        raw_keys_val = payload_dict.get("keys")
        if not isinstance(raw_keys_val, list):
            raise AuthProviderUnavailable("Supabase returned an invalid JWKS document.")

        raw_keys = cast(list[Any], raw_keys_val)
        keys: dict[str, dict[str, Any]] = {}
        for raw_key in raw_keys:
            if not isinstance(raw_key, dict):
                continue
            raw_key_dict = cast(dict[str, Any], raw_key)
            key_id = raw_key_dict.get("kid")
            if isinstance(key_id, str) and key_id:
                keys[key_id] = raw_key_dict

        if not keys:
            raise AuthProviderUnavailable("Supabase JWKS contains no usable public keys.")

        self._keys_by_id = keys
        self._cached_at = time.monotonic()
