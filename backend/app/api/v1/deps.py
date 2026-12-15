from typing import Annotated

import httpx
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from app.core.rate_limit import SlidingWindowRateLimiter
from app.infrastructure.auth.supabase import (
    AuthProviderUnavailable,
    InvalidAccessToken,
    SupabaseJWTVerifier,
)

bearer_scheme = HTTPBearer(auto_error=False)


class AuthenticatedPrincipal(BaseModel):
    subject: str


async def _verify_credentials(
    request: Request,
    credentials: HTTPAuthorizationCredentials,
) -> AuthenticatedPrincipal:
    verifier: SupabaseJWTVerifier | None = getattr(
        request.app.state,
        "supabase_jwt_verifier",
        None,
    )
    if verifier is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase authentication is not configured.",
        )

    try:
        subject = await verifier.verify(credentials.credentials)
    except InvalidAccessToken as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The supplied access token is invalid or expired.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except AuthProviderUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication verification is temporarily unavailable.",
        ) from exc

    return AuthenticatedPrincipal(subject=subject)


async def get_current_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> AuthenticatedPrincipal:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid bearer access token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return await _verify_credentials(request, credentials)


async def get_optional_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> AuthenticatedPrincipal | None:
    if credentials is None:
        return None
    return await _verify_credentials(request, credentials)


CurrentPrincipal = Annotated[AuthenticatedPrincipal, Depends(get_current_principal)]
OptionalPrincipal = Annotated[AuthenticatedPrincipal | None, Depends(get_optional_principal)]


async def enforce_ai_rate_limit(
    request: Request,
    principal: CurrentPrincipal,
) -> None:
    limiter: SlidingWindowRateLimiter | None = getattr(
        request.app.state,
        "ai_rate_limiter",
        None,
    )
    if limiter is None:
        return
    allowed, retry_after = limiter.check(principal.subject)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded for AI operations. Please wait before retrying.",
            headers={"Retry-After": str(retry_after)},
        )


AIRateLimitDep = Annotated[None, Depends(enforce_ai_rate_limit)]


def get_http_client(request: Request) -> httpx.AsyncClient | None:
    return getattr(request.app.state, "http_client", None)


HttpClientDep = Annotated[httpx.AsyncClient | None, Depends(get_http_client)]
