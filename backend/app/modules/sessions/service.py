import asyncio
import logging
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.infrastructure.integrations.ai.groq_client import GroqClient, GroqServiceError
from app.modules.knowledge_graph.public import (
    get_node_mastery_progress,
    list_mastered_concepts_for_owner,
    record_session_evaluation_in_graph,
)
from app.modules.sessions.models import SessionTurn, TeachingSession, UserProfile
from app.modules.sessions.repository import SessionRepository
from app.modules.sessions.schemas import (
    OffsetPagination,
    PillarVerdictResponse,
    SessionDetailResponse,
    SessionEvaluationResponse,
    SessionListResponse,
    SessionResponse,
    SessionTurnResponse,
    TurnExchangeResponse,
    UserProfileResponse,
)
from app.modules.sources.public import (
    get_rubric_for_judge,
    get_rubric_pillars_for_session,
    get_source_for_session,
    get_source_titles_and_domains,
)

logger = logging.getLogger(__name__)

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

        pillars = await get_rubric_pillars_for_session(self.session, source_id, owner_subject)
        total_pillars = len(pillars)

        node_progress = await get_node_mastery_progress(
            self.session, owner_subject, source_id, core_concepts=pillars
        )

        covered_indices: list[int] = []
        if not node_progress.is_mastered and node_progress.mastered_pillar_indices:
            covered_indices = list(node_progress.mastered_pillar_indices)
            if node_progress.mastered_pillar_names:
                initial_greeting = (
                    f"Hi! Welcome back to '{source_context.title}'. In our previous sessions, "
                    f"you already clearly explained {', '.join(node_progress.mastered_pillar_names[:2])}. "
                    "Let's pick up from there—what mechanism or aspect would you like to explain next?"
                )
            else:
                initial_greeting = (
                    f"Hi! Welcome back to '{source_context.title}'. Let's continue exploring this topic. "
                    "What would you like to explain next?"
                )
        else:
            initial_greeting = (
                f"Hi! I'm your student for today. I haven't read anything about '{source_context.title}', "
                "but I'm eager to learn. What is this concept about, and how would you explain it to me?"
            )

        teaching_session = TeachingSession(
            owner_subject=owner_subject,
            source_id=source_id,
            status="active",
            comprehension_stage="confused",
            covered_pillar_indices=covered_indices,
            total_pillars=total_pillars,
            pillar_verdicts=[],
        )
        created_session = await self.repository.create_session(teaching_session)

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
            covered_pillars_count=len(covered_indices),
            total_pillars=total_pillars,
            pillar_verdicts=[],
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
            overall_score=teaching_session.overall_score,
            accuracy_score=teaching_session.accuracy_score,
            clarity_score=teaching_session.clarity_score,
            jargon_simplicity_score=teaching_session.jargon_simplicity_score,
            completeness_score=teaching_session.completeness_score,
            covered_points=list(teaching_session.covered_points or []),
            missed_points=list(teaching_session.missed_points or []),
            feedback_summary=teaching_session.feedback_summary,
            xp_awarded=teaching_session.xp_awarded,
            evaluated_at=teaching_session.evaluated_at,
            covered_pillars_count=teaching_session.covered_pillars_count,
            total_pillars=teaching_session.total_pillars,
            pillar_verdicts=[
                PillarVerdictResponse.model_validate(v)
                for v in (teaching_session.pillar_verdicts or [])
            ],
            created_at=teaching_session.created_at,
            updated_at=teaching_session.updated_at,
        )

    async def get_user_profile(self, owner_subject: str) -> UserProfileResponse:
        result = await self.session.execute(
            select(UserProfile).where(UserProfile.owner_subject == owner_subject)
        )
        profile = result.scalar_one_or_none()
        if profile is None:
            profile = UserProfile(owner_subject=owner_subject)
            self.session.add(profile)
            try:
                await self.session.commit()
                await self.session.refresh(profile)
            except IntegrityError:
                await self.session.rollback()
                result = await self.session.execute(
                    select(UserProfile).where(UserProfile.owner_subject == owner_subject)
                )
                profile = result.scalar_one()

        xp_to_next_level = 250 - (profile.xp % 250)
        return UserProfileResponse(
            owner_subject=profile.owner_subject,
            xp=profile.xp,
            student_level=profile.student_level,
            streak_days=profile.streak_days,
            sessions_completed=profile.sessions_completed,
            concepts_mastered=profile.concepts_mastered,
            xp_to_next_level=xp_to_next_level,
        )

    async def evaluate_session(
        self, owner_subject: str, session_id: UUID
    ) -> SessionEvaluationResponse:
        teaching_session = await self.repository.get_session_for_owner(session_id, owner_subject)
        if teaching_session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Teaching session was not found.",
            )

        turns = await self.repository.list_turns_for_session(session_id)
        user_turns = [t for t in turns if t.role == "user"]
        if len(user_turns) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one teaching explanation turn is required before evaluation.",
            )

        # Idempotency: return existing evaluation without re-awarding XP
        if teaching_session.status == "completed" and teaching_session.overall_score is not None:
            profile_resp = await self.get_user_profile(owner_subject)
            verdicts = [
                PillarVerdictResponse.model_validate(v)
                for v in (teaching_session.pillar_verdicts or [])
            ]
            return SessionEvaluationResponse(
                session_id=teaching_session.id,
                source_id=teaching_session.source_id,
                status=teaching_session.status,
                mastered=teaching_session.overall_score >= 70,
                accuracy_score=teaching_session.accuracy_score or 0,
                clarity_score=teaching_session.clarity_score or 0,
                jargon_simplicity_score=teaching_session.jargon_simplicity_score or 0,
                completeness_score=teaching_session.completeness_score or 0,
                overall_score=teaching_session.overall_score,
                covered_points=[str(p) for p in (teaching_session.covered_points or [])],
                missed_points=[str(p) for p in (teaching_session.missed_points or [])],
                feedback_summary=teaching_session.feedback_summary or "",
                xp_awarded=teaching_session.xp_awarded,
                evaluated_at=teaching_session.evaluated_at or datetime.now(UTC),
                covered_pillars_count=teaching_session.covered_pillars_count,
                total_pillars=teaching_session.total_pillars,
                newly_mastered_pillars_count=0,
                pillar_verdicts=verdicts,
                user_profile=profile_resp,
            )

        if teaching_session.status == "evaluating":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Session evaluation is already in progress.",
            )

        rubric = await get_rubric_for_judge(self.session, teaching_session.source_id, owner_subject)
        if rubric is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source rubric was not found.",
            )

        node_progress = await get_node_mastery_progress(
            self.session,
            owner_subject,
            teaching_session.source_id,
            core_concepts=rubric.core_concepts,
        )

        session_source_id = teaching_session.source_id

        acquired = await self.repository.try_begin_evaluation(session_id, owner_subject)
        if not acquired:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Session evaluation is already in progress.",
            )

        # Commit evaluating status so concurrent requests see status == "evaluating"
        await self.session.commit()

        turns_data: list[dict[str, Any]] = [
            {"role": t.role, "content": t.content, "flagged_jargon": t.flagged_jargon}
            for t in turns
        ]

        # Step 2: External LLM Calls and Step 3: Atomic DB Writes
        try:
            evaluation = await self.groq_client.evaluate_session(
                source_title=rubric.title,
                domain=rubric.domain,
                core_concepts=rubric.core_concepts,
                causal_claims=rubric.causal_claims,
                target_jargon=rubric.target_jargon,
                common_misconceptions=rubric.common_misconceptions,
                turns=turns_data,
            )

            # Compute newly mastered pillars and anti-farming XP
            prior_mastered_set: set[int] = (
                {int(i) for i in node_progress.mastered_pillar_indices} if node_progress else set()
            )
            session_mastered_set: set[int] = {
                int(v.pillar_index) for v in evaluation.pillar_verdicts if v.status == "mastered"
            }
            if not evaluation.pillar_verdicts and evaluation.overall_score >= 70:
                session_mastered_set = set(range(len(rubric.core_concepts)))

            newly_mastered_set: set[int] = session_mastered_set - prior_mastered_set
            newly_mastered_count = len(newly_mastered_set)

            total_pillars = len(rubric.core_concepts)
            all_mastered_set: set[int] = prior_mastered_set | session_mastered_set
            reached_mastery_now = (
                total_pillars > 0
                and len(all_mastered_set) >= total_pillars
                and not (node_progress and node_progress.is_mastered)
            ) or (
                total_pillars == 0
                and evaluation.overall_score >= 70
                and not (node_progress and node_progress.is_mastered)
            )

            if newly_mastered_count > 0:
                xp_awarded = 35 * newly_mastered_count
                if reached_mastery_now:
                    xp_awarded += 50
            else:
                xp_awarded = 15

            evaluated_at = datetime.now(UTC)

            # Record in personal knowledge graph with semantic edge synthesis
            mastered_count = await record_session_evaluation_in_graph(
                self.session,
                self.groq_client,
                owner_subject=owner_subject,
                source_id=session_source_id,
                session_id=session_id,
                concept_name=rubric.title,
                domain=rubric.domain,
                overall_score=evaluation.overall_score,
                accuracy_score=evaluation.accuracy_score,
                covered_points=evaluation.covered_points,
                missed_points=evaluation.missed_points,
                feedback_summary=evaluation.feedback_summary,
                mastered_pillar_indices=sorted(list(all_mastered_set)),
                total_pillars=total_pillars,
            )

            # Step 3: Atomic DB Writes
            teaching_session = await self.repository.get_session_for_owner(
                session_id, owner_subject
            )
            if teaching_session is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Teaching session was not found.",
                )

            teaching_session.status = "completed"
            teaching_session.accuracy_score = evaluation.accuracy_score
            teaching_session.clarity_score = evaluation.clarity_score
            teaching_session.jargon_simplicity_score = evaluation.jargon_simplicity_score
            teaching_session.completeness_score = evaluation.completeness_score
            teaching_session.overall_score = evaluation.overall_score
            teaching_session.covered_points = evaluation.covered_points
            teaching_session.missed_points = evaluation.missed_points
            teaching_session.feedback_summary = evaluation.feedback_summary
            teaching_session.xp_awarded = xp_awarded
            teaching_session.evaluated_at = evaluated_at
            teaching_session.total_pillars = total_pillars
            teaching_session.pillar_verdicts = [v.model_dump() for v in evaluation.pillar_verdicts]

            covered_indices_from_verdicts = {
                v.pillar_index
                for v in evaluation.pillar_verdicts
                if v.status in ("mastered", "partial")
            }
            current_covered = set(teaching_session.covered_pillar_indices or [])
            teaching_session.covered_pillar_indices = sorted(
                list(current_covered | covered_indices_from_verdicts)
            )

            # Upsert user profile handling concurrent creation IntegrityError cleanly
            profile: UserProfile | None = None
            try:
                async with self.session.begin_nested():
                    result = await self.session.execute(
                        select(UserProfile).where(UserProfile.owner_subject == owner_subject)
                    )
                    profile = result.scalar_one_or_none()
                    if profile is None:
                        profile = UserProfile(
                            owner_subject=owner_subject,
                            xp=0,
                            student_level=1,
                            streak_days=1,
                            sessions_completed=0,
                            concepts_mastered=0,
                        )
                        self.session.add(profile)
                        await self.session.flush()
            except IntegrityError:
                result = await self.session.execute(
                    select(UserProfile).where(UserProfile.owner_subject == owner_subject)
                )
                profile = result.scalar_one()

            assert profile is not None
            if profile.sessions_completed > 0 and profile.updated_at:
                days_diff = (evaluated_at.date() - profile.updated_at.astimezone(UTC).date()).days
                if days_diff == 1:
                    profile.streak_days += 1
                elif days_diff > 1:
                    profile.streak_days = 1

            profile.concepts_mastered = mastered_count
            profile.xp += xp_awarded
            profile.sessions_completed += 1
            profile.student_level = (profile.xp // 250) + 1

            await self.session.commit()
            await self.session.refresh(profile)

        except Exception as exc:
            await self.session.rollback()
            try:
                await self.session.execute(
                    update(TeachingSession)
                    .where(
                        TeachingSession.id == session_id,
                        TeachingSession.owner_subject == owner_subject,
                    )
                    .values(status="active", updated_at=datetime.now(UTC))
                )
                await self.session.commit()
            except Exception as recovery_err:
                logger.error("Failed to recover session status to active: %s", recovery_err)
                await self.session.rollback()

            if isinstance(exc, HTTPException):
                raise exc
            if isinstance(exc, GroqServiceError):
                raise HTTPException(
                    status_code=exc.status_code,
                    detail=exc.message,
                ) from exc
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to complete session evaluation.",
            ) from exc

        xp_to_next_level = 250 - (profile.xp % 250)
        profile_resp = UserProfileResponse(
            owner_subject=profile.owner_subject,
            xp=profile.xp,
            student_level=profile.student_level,
            streak_days=profile.streak_days,
            sessions_completed=profile.sessions_completed,
            concepts_mastered=profile.concepts_mastered,
            xp_to_next_level=xp_to_next_level,
        )

        verdicts_resp = [
            PillarVerdictResponse(
                pillar_index=v.pillar_index,
                pillar_name=v.pillar_name,
                status=v.status,
                reason=v.reason,
            )
            for v in evaluation.pillar_verdicts
        ]
        is_node_mastered = (
            total_pillars > 0
            and len(all_mastered_set) >= total_pillars
            and newly_mastered_count > 0
        ) or (evaluation.overall_score >= 70)

        return SessionEvaluationResponse(
            session_id=teaching_session.id,
            source_id=teaching_session.source_id,
            status="completed",
            mastered=is_node_mastered,
            accuracy_score=evaluation.accuracy_score,
            clarity_score=evaluation.clarity_score,
            jargon_simplicity_score=evaluation.jargon_simplicity_score,
            completeness_score=evaluation.completeness_score,
            overall_score=evaluation.overall_score,
            covered_points=evaluation.covered_points,
            missed_points=evaluation.missed_points,
            feedback_summary=evaluation.feedback_summary,
            xp_awarded=xp_awarded,
            evaluated_at=evaluated_at,
            covered_pillars_count=len(teaching_session.covered_pillar_indices),
            total_pillars=total_pillars,
            newly_mastered_pillars_count=newly_mastered_count,
            pillar_verdicts=verdicts_resp,
            user_profile=profile_resp,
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
        page_rows = rows[:limit]

        source_ids = list({r.source_id for r in page_rows})
        source_map = await get_source_titles_and_domains(self.session, source_ids)

        items = [
            SessionResponse(
                id=r.id,
                source_id=r.source_id,
                source_title=source_map.get(r.source_id, ("", "tech"))[0],
                domain=source_map.get(r.source_id, ("", "tech"))[1],
                status=r.status,
                comprehension_stage=r.comprehension_stage,
                overall_score=r.overall_score,
                xp_awarded=r.xp_awarded,
                covered_pillars_count=r.covered_pillars_count,
                total_pillars=r.total_pillars,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
            for r in page_rows
        ]

        return SessionListResponse(
            items=items,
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

        pillars = await get_rubric_pillars_for_session(
            self.session, teaching_session.source_id, owner_subject
        )
        if teaching_session.total_pillars == 0 and pillars:
            teaching_session.total_pillars = len(pillars)

        node_progress = await get_node_mastery_progress(
            self.session, owner_subject, teaching_session.source_id, core_concepts=pillars
        )

        turns = await self.repository.list_turns_for_session(session_id)
        history: list[dict[str, Any]] = [{"role": t.role, "content": t.content} for t in turns]

        prior_mastered = await list_mastered_concepts_for_owner(
            self.session, owner_subject, limit=5
        )

        resumed_pillars = (
            node_progress.mastered_pillar_names
            if (
                node_progress
                and not node_progress.is_mastered
                and node_progress.mastered_pillar_names
            )
            else None
        )

        # Close read transaction before external Groq call
        if self.session.in_transaction():
            await self.session.commit()

        # Epistemic Isolation: Call Groq Student AI and Silent Pillar Check outside DB transaction.
        # NEVER pass source.content_markdown or rubric.core_concepts/causal_claims to generate_student_turn.
        try:
            if pillars:
                transcript_so_far = [{"role": t.role, "content": t.content} for t in turns] + [
                    {"role": "user", "content": clean_content}
                ]
                student_task = self.groq_client.generate_student_turn(
                    source_title=source_context.title,
                    domain=source_context.domain,
                    target_jargon=source_context.target_jargon,
                    history=history,
                    latest_user_explanation=clean_content,
                    prior_mastered_concepts=prior_mastered,
                    input_mode=input_mode,
                    resumed_mastered_pillars=resumed_pillars,
                )
                progress_task = self.groq_client.check_pillar_progress(
                    core_concepts=pillars,
                    transcript=transcript_so_far,
                )
                student_payload, covered_indices = await asyncio.gather(student_task, progress_task)
            else:
                student_payload = await self.groq_client.generate_student_turn(
                    source_title=source_context.title,
                    domain=source_context.domain,
                    target_jargon=source_context.target_jargon,
                    history=history,
                    latest_user_explanation=clean_content,
                    prior_mastered_concepts=prior_mastered,
                    input_mode=input_mode,
                    resumed_mastered_pillars=resumed_pillars,
                )
                covered_indices = []
        except GroqServiceError as err:
            raise HTTPException(
                status_code=err.status_code,
                detail=err.message,
            ) from err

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

        # Merge newly covered indices with teaching_session.covered_pillar_indices (high-water)
        session_covered = set(teaching_session.covered_pillar_indices or [])
        merged_covered = sorted(list(session_covered | set(covered_indices)))
        teaching_session.covered_pillar_indices = merged_covered

        teaching_session.comprehension_stage = student_payload.comprehension_stage
        await self.session.commit()
        await self.session.refresh(user_turn)
        await self.session.refresh(student_turn)

        return TurnExchangeResponse(
            user_turn=SessionTurnResponse.model_validate(user_turn),
            student_turn=SessionTurnResponse.model_validate(student_turn),
            comprehension_stage=teaching_session.comprehension_stage,
            covered_pillars_count=len(merged_covered),
            total_pillars=teaching_session.total_pillars,
        )

    async def submit_voice_turn(
        self,
        owner_subject: str,
        session_id: UUID,
        audio_file: UploadFile,
    ) -> TurnExchangeResponse:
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

        # Close read transaction before external Whisper STT call
        if self.session.in_transaction():
            await self.session.commit()

        # External Whisper STT call outside DB transaction
        try:
            transcript = await self.groq_client.transcribe_audio(
                audio_bytes=audio_bytes,
                filename=filename,
                content_type=content_type,
            )
        except GroqServiceError as err:
            raise HTTPException(
                status_code=err.status_code,
                detail=err.message,
            ) from err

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
