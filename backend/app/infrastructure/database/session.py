from collections.abc import AsyncIterator
from typing import Any

from fastapi import HTTPException, Request, status
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def _is_transaction_pooler_url(url: URL) -> bool:
    """Detect Supabase/PgBouncer transaction poolers (port 6543 or pgbouncer=true)."""
    if url.port == 6543:
        return True
    raw_pgbouncer = url.query.get("pgbouncer")
    if isinstance(raw_pgbouncer, str):
        return raw_pgbouncer.strip().lower() in {"true", "1", "yes"}
    if isinstance(raw_pgbouncer, tuple):
        return any(val.strip().lower() in {"true", "1", "yes"} for val in raw_pgbouncer)
    return False


def create_database_engine(database_url: str) -> AsyncEngine:
    """Create the async SQLAlchemy engine with production pool and pooler defaults.

    Note: Transaction poolers such as Supabase Supavisor (port 6543) and PgBouncer
    (``?pgbouncer=true``) do not support asyncpg prepared statement caching across
    borrowed backend connections; statement caching is disabled automatically when
    detected, and ``pgbouncer`` is stripped from the URL query string because
    ``asyncpg.connect()`` rejects unknown keyword arguments.
    """
    parsed_url = make_url(database_url)
    uses_transaction_pooler = _is_transaction_pooler_url(parsed_url)
    clean_url = (
        parsed_url.difference_update_query(["pgbouncer"])
        if "pgbouncer" in parsed_url.query
        else parsed_url
    )

    connect_args: dict[str, Any] = {}
    if uses_transaction_pooler:
        connect_args["statement_cache_size"] = 0

    return create_async_engine(
        clean_url,
        pool_size=5,
        max_overflow=10,
        pool_recycle=300,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


def create_session_factory(
    engine: AsyncEngine,
) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


async def get_db_session(request: Request) -> AsyncIterator[AsyncSession]:
    session_factory: async_sessionmaker[AsyncSession] | None = getattr(
        request.app.state,
        "session_factory",
        None,
    )
    if session_factory is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured.",
        )

    async with session_factory() as session:
        yield session
