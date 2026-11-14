import logging
from collections.abc import Sequence
from http import HTTPStatus
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.schemas import ProblemDetails, ValidationIssue

logger = logging.getLogger(__name__)


def _status_title(status_code: int) -> str:
    try:
        return HTTPStatus(status_code).phrase
    except ValueError:
        return "Request failed"


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    detail = exc.detail if exc.detail else "The request could not be completed."
    request_id = getattr(request.state, "request_id", None)
    problem = ProblemDetails(
        title=_status_title(exc.status_code),
        status=exc.status_code,
        detail=detail,
        instance=request.url.path,
        code={
            400: "bad_request",
            401: "authentication_required",
            403: "insufficient_permissions",
            404: "resource_not_found",
            409: "resource_conflict",
            422: "validation_error",
            429: "rate_limit_exceeded",
            502: "bad_gateway",
            503: "service_unavailable",
        }.get(exc.status_code, "request_failed"),
        request_id=request_id,
    )
    headers = dict(exc.headers or {})
    if request_id:
        headers["X-Request-ID"] = request_id
    return JSONResponse(
        status_code=exc.status_code,
        content=problem.model_dump(exclude_none=True),
        media_type="application/problem+json",
        headers=headers,
    )


async def request_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    raw_errors: Sequence[Any] = exc.errors()
    malformed_json = any(error.get("type") == "json_invalid" for error in raw_errors)
    status_code = 400 if malformed_json else 422
    issues = [
        ValidationIssue(
            loc=[part if isinstance(part, int) else str(part) for part in error.get("loc", ())],
            code=str(error.get("type", "invalid_value")),
            message=str(error.get("msg", "Invalid value.")),
        )
        for error in raw_errors
    ]
    request_id = getattr(request.state, "request_id", None)
    problem = ProblemDetails(
        title=_status_title(status_code),
        status=status_code,
        detail=(
            "The request body contains malformed JSON."
            if malformed_json
            else "One or more request fields are invalid."
        ),
        instance=request.url.path,
        code="malformed_request" if malformed_json else "validation_error",
        request_id=request_id,
        errors=issues,
    )
    headers = {"X-Request-ID": request_id} if request_id else None
    return JSONResponse(
        status_code=status_code,
        content=problem.model_dump(exclude_none=True),
        media_type="application/problem+json",
        headers=headers,
    )


async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.exception("Unhandled server error: %s", exc)
    request_id = getattr(request.state, "request_id", None)
    problem = ProblemDetails(
        title="Internal Server Error",
        status=500,
        detail="An unexpected error occurred. Please try again later.",
        instance=request.url.path,
        code="internal_error",
        request_id=request_id,
    )
    headers = {"X-Request-ID": request_id} if request_id else None
    return JSONResponse(
        status_code=500,
        content=problem.model_dump(exclude_none=True),
        media_type="application/problem+json",
        headers=headers,
    )
