from typing import Any
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.modules.sessions.models import SessionTurn, TeachingSession
from app.modules.sessions.repository import SessionRepository
from app.modules.sessions.schemas import (
    OffsetPagination,
    SessionDetailResponse,
    SessionListResponse,
    SessionResponse,
    SessionTurnResponse,
    TurnExchangeResponse,
)
from app.modules.sources.public import get_source_for_session

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB limit


class SessionService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings | None = None,
        groq_client: GroqClient | None = None,
    ) -> None:
        self.session = session
        self.repository = SessionRepository(session)
        resolved_settings = settings or get_settings()
        self.groq_client = groq_client or GroqClient(
            api_key=resolved_settings.groq_api_key,
            model=resolved_settings.groq_llm_model,
            stt_model=resolved_settings.groq_stt_model,
        )

    async def create_session(
        self,
        owner_subject: str,
        source_id: UUID,
    ) -> SessionDetailResponse:
        source_context = await get_source_for_session(self.session, source_id, owner_subject)
        if source_context is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source was not found.",
            )

        teaching_session = TeachingSession(
            owner_subject=owner_subject,
            source_id=source_id,
            status="active",
            comprehension_stage="confused",
        )
        created_session = await self.repository.create_session(teaching_session)

        # Opening turn: Student AI introduces itself with zero prior knowledge
        initial_greeting = (
            f"Hi! I'm your student for today. I haven't read anything about '{source_context.title}', "
            "but I'm eager to learn. What is this concept about, and how would you explain it to me?"
        )
        greeting_turn = SessionTurn(
            session_id=created_session.id,
            role="student",
            content=initial_greeting,
            flagged_jargon=[],
            input_mode="text",
            turn_order=1,
        )
        created_turn = await self.repository.create_turn(greeting_turn)
        await self.session.commit()

        return SessionDetailResponse(
            id=created_session.id,
            source_id=source_id,
            source_title=source_context.title,
            domain=source_context.domain,
            status=created_session.status,
            comprehension_stage=created_session.comprehension_stage,
            turns=[SessionTurnResponse.model_validate(created_turn)],
            created_at=created_session.created_at,
            updated_at=created_session.updated_at,
        )

    async def get_session(
        self,
        owner_subject: str,
        session_id: UUID,
    ) -> SessionDetailResponse:
        teaching_session = await self.repository.get_session_for_owner(session_id, owner_subject)
        if teaching_session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Teaching session was not found.",
            )

        source_context = await get_source_for_session(
            self.session, teaching_session.source_id, owner_subject
        )
        if source_context is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source was not found.",
            )

        turns = await self.repository.list_turns_for_session(session_id)

        return SessionDetailResponse(
            id=teaching_session.id,
            source_id=teaching_session.source_id,
            source_title=source_context.title,
            domain=source_context.domain,
            status=teaching_session.status,
            comprehension_stage=teaching_session.comprehension_stage,
            turns=[SessionTurnResponse.model_validate(t) for t in turns],
            created_at=teaching_session.created_at,
            updated_at=teaching_session.updated_at,
        )

    async def list_sessions(
        self,
        owner_subject: str,
        *,
        limit: int = 20,
        offset: int = 0,
    ) -> SessionListResponse:
        rows = await self.repository.list_sessions_for_owner(
            owner_subject,
            limit=limit + 1,
            offset=offset,
        )
        has_more = len(rows) > limit
        return SessionListResponse(
            items=[SessionResponse.model_validate(r) for r in rows[:limit]],
            pagination=OffsetPagination(limit=limit, offset=offset, has_more=has_more),
        )

    async def submit_turn(
        self,
        owner_subject: str,
        session_id: UUID,
        content: str,
        input_mode: str = "text",
    ) -> TurnExchangeResponse:
        clean_content = content.strip()
        if not clean_content:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Turn content cannot be blank.",
            )

        teaching_session = await self.repository.get_session_for_owner(session_id, owner_subject)
        if teaching_session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Teaching session was not found.",
            )

        if teaching_session.status != "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Teaching session is no longer active.",
            )

        source_context = await get_source_for_session(
            self.session, teaching_session.source_id, owner_subject
        )
        if source_context is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source was not found.",
            )

        turns = await self.repository.list_turns_for_session(session_id)
        history: list[dict[str, Any]] = [{"role": t.role, "content": t.content} for t in turns]

        # Epistemic Isolation: Call Groq Student AI outside DB transaction.
        # NEVER pass source.content_markdown or rubric.core_concepts/causal_claims/common_misconceptions.
        student_payload = await self.groq_client.generate_student_turn(
            source_title=source_context.title,
            domain=source_context.domain,
            target_jargon=source_context.target_jargon,
            history=history,
            latest_user_explanation=clean_content,
        )

        current_max_order = turns[-1].turn_order if turns else 0

        # Persist user turn and student turn inside DB transaction
        user_turn = SessionTurn(
            session_id=session_id,
            role="user",
            content=clean_content,
            flagged_jargon=[],
            input_mode=input_mode,
            turn_order=current_max_order + 1,
        )
        await self.repository.create_turn(user_turn)

        student_turn = SessionTurn(
            session_id=session_id,
            role="student",
            content=student_payload.reply,
            flagged_jargon=student_payload.flagged_jargon,
            input_mode="text",
            turn_order=current_max_order + 2,
        )
        await self.repository.create_turn(student_turn)

        teaching_session.comprehension_stage = student_payload.comprehension_stage
        await self.session.commit()
        await self.session.refresh(user_turn)
        await self.session.refresh(student_turn)

        return TurnExchangeResponse(
            user_turn=SessionTurnResponse.model_validate(user_turn),
            student_turn=SessionTurnResponse.model_validate(student_turn),
            comprehension_stage=teaching_session.comprehension_stage,
        )

    async def submit_voice_turn(
        self,
        owner_subject: str,
        session_id: UUID,
        audio_file: UploadFile,
    ) -> TurnExchangeResponse:
        audio_bytes = await audio_file.read()
        if not audio_bytes or len(audio_bytes) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Audio file cannot be empty.",
            )
        if len(audio_bytes) > MAX_AUDIO_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Audio file exceeds maximum size of 10MB.",
            )

        filename = audio_file.filename or "recording.webm"
        content_type = audio_file.content_type or "audio/webm"

        # External Whisper STT call outside DB transaction
        transcript = await self.groq_client.transcribe_audio(
            audio_bytes=audio_bytes,
            filename=filename,
            content_type=content_type,
        )

        if not transcript or not transcript.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No speech could be transcribed from the audio recording.",
            )

        return await self.submit_turn(
            owner_subject=owner_subject,
            session_id=session_id,
            content=transcript.strip(),
            input_mode="voice",
        )

