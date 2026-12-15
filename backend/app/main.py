from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.exceptions import (
    http_exception_handler,
    request_validation_exception_handler,
    unhandled_exception_handler,
)
from app.core.middleware import RequestIdMiddleware
from app.core.rate_limit import SlidingWindowRateLimiter
from app.infrastructure.auth.supabase import SupabaseJWTVerifier
from app.infrastructure.database.session import (
    create_database_engine,
    create_session_factory,
)
from app.modules.sources.public import seed_curated_sources


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
        engine: AsyncEngine | None = None
        verifier: SupabaseJWTVerifier | None = None
        http_client: httpx.AsyncClient | None = None
        try:
            http_client = httpx.AsyncClient()
            application.state.http_client = http_client

            if resolved_settings.supabase_url:
                verifier = SupabaseJWTVerifier(
                    resolved_settings.supabase_url,
                    audience=resolved_settings.supabase_jwt_audience,
                )
            if resolved_settings.database_url:
                engine = create_database_engine(resolved_settings.database_url)
                session_factory = create_session_factory(engine)
                application.state.db_engine = engine
                application.state.session_factory = session_factory
                async with session_factory() as session:
                    await seed_curated_sources(session)
            else:
                application.state.db_engine = None
                application.state.session_factory = None

            application.state.supabase_jwt_verifier = verifier
            yield
        finally:
            if verifier is not None:
                await verifier.aclose()
            if http_client is not None:
                await http_client.aclose()
            application.state.http_client = None
            if engine is not None:
                await engine.dispose()

    application = FastAPI(
        title=resolved_settings.project_name,
        version="0.1.0",
        description="Open-Source Learn-by-Teaching AI Platform API.",
        lifespan=lifespan,
        exception_handlers={
            StarletteHTTPException: http_exception_handler,
            RequestValidationError: request_validation_exception_handler,
            Exception: unhandled_exception_handler,
        },
    )
    application.state.settings = resolved_settings
    application.state.http_client = None
    application.state.ai_rate_limiter = SlidingWindowRateLimiter(
        max_requests=resolved_settings.ai_rate_limit_requests,
        window_seconds=resolved_settings.ai_rate_limit_window_seconds,
    )

    # RequestIdMiddleware is registered first so CORSMiddleware (registered below) is outermost
    application.add_middleware(RequestIdMiddleware)

    if resolved_settings.cors_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=resolved_settings.cors_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
            expose_headers=["X-Request-ID", "Location", "Retry-After"],
        )

    application.include_router(api_router, prefix="/api/v1")
    return application


app = create_app()
