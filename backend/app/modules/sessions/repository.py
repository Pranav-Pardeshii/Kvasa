from datetime import UTC, datetime, timedelta
from typing import Any, cast
from uuid import UUID

from sqlalchemy import CursorResult, and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sessions.models import SessionTurn, TeachingSession


class SessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_session(self, teaching_session: TeachingSession) -> TeachingSession:
        self.session.add(teaching_session)
        await self.session.flush()
        await self.session.refresh(teaching_session)
        return teaching_session

    async def create_turn(self, turn: SessionTurn) -> SessionTurn:
        self.session.add(turn)
        await self.session.flush()
        await self.session.refresh(turn)
        return turn

    async def get_session_for_owner(
        self, session_id: UUID, owner_subject: str
    ) -> TeachingSession | None:
        statement = select(TeachingSession).where(
            TeachingSession.id == session_id,
            TeachingSession.owner_subject == owner_subject,
        )
        return await self.session.scalar(statement)

    async def get_session_for_owner_for_update(
        self, session_id: UUID, owner_subject: str
    ) -> TeachingSession | None:
        statement = (
            select(TeachingSession)
            .where(
                TeachingSession.id == session_id,
                TeachingSession.owner_subject == owner_subject,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.session.scalar(statement)

    async def get_latest_active_session_for_source(
        self, owner_subject: str, source_id: UUID
    ) -> TeachingSession | None:
        statement = (
            select(TeachingSession)
            .where(
                TeachingSession.owner_subject == owner_subject,
                TeachingSession.source_id == source_id,
                TeachingSession.status == "active",
            )
            .order_by(TeachingSession.created_at.desc(), TeachingSession.id.desc())
            .limit(1)
        )
        return await self.session.scalar(statement)

    async def list_sessions_for_owner(
        self,
        owner_subject: str,
        *,
        limit: int,
        offset: int,
    ) -> list[TeachingSession]:
        statement = (
            select(TeachingSession)
            .where(TeachingSession.owner_subject == owner_subject)
            .order_by(TeachingSession.created_at.desc(), TeachingSession.id.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.scalars(statement)
        return list(result.all())

    async def list_turns_for_session(self, session_id: UUID) -> list[SessionTurn]:
        statement = (
            select(SessionTurn)
            .where(SessionTurn.session_id == session_id)
            .order_by(SessionTurn.turn_order.asc())
        )
        result = await self.session.scalars(statement)
        return list(result.all())

    async def count_turns(self, session_id: UUID) -> int:
        statement = select(func.count(SessionTurn.id)).where(SessionTurn.session_id == session_id)
        return (await self.session.scalar(statement)) or 0

    async def get_max_turn_order(self, session_id: UUID) -> int:
        statement = select(func.coalesce(func.max(SessionTurn.turn_order), 0)).where(
            SessionTurn.session_id == session_id
        )
        return int((await self.session.scalar(statement)) or 0)

    async def count_completed_sessions(self, owner_subject: str) -> int:
        statement = select(func.count(TeachingSession.id)).where(
            TeachingSession.owner_subject == owner_subject,
            TeachingSession.status == "completed",
        )
        return int((await self.session.scalar(statement)) or 0)

    async def try_begin_evaluation(
        self,
        session_id: UUID,
        owner_subject: str,
        stale_after_seconds: int = 120,
    ) -> bool:
        now = datetime.now(UTC)
        stale_cutoff = now - timedelta(seconds=stale_after_seconds)
        statement = (
            update(TeachingSession)
            .where(
                TeachingSession.id == session_id,
                TeachingSession.owner_subject == owner_subject,
                or_(
                    TeachingSession.status == "active",
                    and_(
                        TeachingSession.status == "evaluating",
                        func.coalesce(
                            TeachingSession.evaluating_started_at,
                            TeachingSession.updated_at,
                        )
                        < stale_cutoff,
                    ),
                ),
            )
            .values(
                status="evaluating",
                evaluating_started_at=now,
                updated_at=now,
            )
        )
        result = await self.session.execute(statement)
        cursor_result = cast(CursorResult[Any], result)
        return bool(cursor_result.rowcount and cursor_result.rowcount > 0)
