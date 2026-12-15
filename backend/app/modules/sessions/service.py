import logging
from datetime import UTC, datetime
from typing import Any, cast
from uuid import UUID

import httpx
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.infrastructure.integrations.ai.groq_client import GroqClient, GroqServiceError
from app.infrastructure.integrations.ai.rubric_fallback import DirectorTurnPayload
from app.modules.knowledge_graph.public import (
    determine_node_status,
    get_graph_counts_for_owner,
    get_node_verification_progress,
    list_grounded_catalog_for_owner,
    record_session_evaluation_in_graph,
)
from app.modules.sessions.models import SessionTurn, TeachingSession
from app.modules.sessions.repository import SessionRepository
from app.modules.sessions.schemas import (
    NodeEpistemicStatus,
    NudgeResponse,
    OffsetPagination,
    PillarVerdictResponse,
    SessionDetailResponse,
    SessionEvaluationResponse,
    SessionListResponse,
    SessionResponse,
    SessionTurnResponse,
    TurnExchangeResponse,
    VaultTelemetryResponse,
)
from app.modules.sources.public import (
    get_rubric_for_judge,
    get_source_for_session,
    get_source_titles_and_domains,
)

logger = logging.getLogger(__name__)

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB limit
ALLOWED_AUDIO_MIME_TYPES = frozenset(
    {
        "audio/webm",
        "audio/ogg",
        "audio/mpeg",
        "audio/mp3",
        "audio/mp4",
        "audio/wav",
        "audio/x-wav",
        "audio/flac",
        "audio/m4a",
        "audio/mpga",
        "video/webm",
    }
)


_LEGACY_PILLAR_STATUS_MAP: dict[str, str] = {
    "solid": "solid",
    "shaky": "shaky",
    "untouched": "untouched",
    "previously_verified": "previously_verified",
    "mastered": "solid",
    "partial": "shaky",
    "missed": "untouched",
}


def _normalize_pillar_verdict(raw: dict[str, Any]) -> dict[str, Any]:
    raw_status = str(raw.get("status", "untouched"))
    normalized_status = _LEGACY_PILLAR_STATUS_MAP.get(raw_status, "untouched")
    gap_note = raw.get("gap_note")
    return {
        "pillar_index": int(raw.get("pillar_index", 0)),
        "pillar_name": str(raw.get("pillar_name", "")),
        "status": normalized_status,
        "evidence_quote": raw.get("evidence_quote"),
        "gap_note": "" if gap_note is None else str(gap_note),
    }


def _compute_max_user_turns(total_pillars: int) -> int:
    return min(8, max(4, 2 * total_pillars))


def _compute_missing_topic_hooks(
    pillar_map: dict[str, str],
    topic_hooks: list[str],
    total_pillars: int,
) -> list[str]:
    missing: list[str] = []
    for i in range(total_pillars):
        if pillar_map.get(str(i), "untouched") in ("untouched", "shaky") and i < len(topic_hooks):
            missing.append(topic_hooks[i])
    return missing


_VALID_NODE_STATUSES: frozenset[str] = frozenset(
    {"misaligned", "forming", "grounded", "synthesized"}
)


def _resolve_completed_node_status(
    teaching_session: TeachingSession,
    verdicts: list[PillarVerdictResponse] | None = None,
) -> NodeEpistemicStatus:
    """Return persisted node_status when present, falling back for legacy rows."""
    if teaching_session.node_status in _VALID_NODE_STATUSES:
        return cast(NodeEpistemicStatus, teaching_session.node_status)

    resolved_verdicts = (
        verdicts
        if verdicts is not None
        else [
            PillarVerdictResponse.model_validate(_normalize_pillar_verdict(v))
            for v in (teaching_session.pillar_verdicts or [])
        ]
    )
    verified_indices = [
        v.pillar_index for v in resolved_verdicts if v.status in ("solid", "previously_verified")
    ]
    return determine_node_status(
        verified_pillar_indices=verified_indices,
        total_pillars=teaching_session.total_pillars,
        misconception_caught=teaching_session.misconception_caught,
        unresolved_jargon=list(teaching_session.unresolved_jargon or []),
        stress_test_passed=teaching_session.stress_test_passed,
        has_synthesized_bridge=bool(teaching_session.referenced_prior_node_ids),
    )


class SessionService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings | None = None,
        groq_client: GroqClient | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.session = session
        self.repository = SessionRepository(session)
        resolved_settings = settings or get_settings()
        self.groq_client = groq_client or GroqClient(
            api_key=resolved_settings.groq_api_key,
            model=resolved_settings.groq_llm_model,
            director_model=resolved_settings.groq_director_model,
            stt_model=resolved_settings.groq_stt_model,
            http_client=http_client,
        )

    async def create_session(
        self,
        owner_subject: str,
        source_id: UUID,
        resume_active: bool = False,
    ) -> tuple[SessionDetailResponse, bool]:
        source_context = await get_source_for_session(self.session, source_id, owner_subject)
        if source_context is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source was not found.",
            )

        if resume_active:
            existing = await self.repository.get_latest_active_session_for_source(
                owner_subject, source_id
            )
            if existing is not None:
                return await self.get_session(owner_subject, existing.id), False

        rubric = await get_rubric_for_judge(self.session, source_id, owner_subject)
        pillars = rubric.core_concepts if rubric else []
        topic_hooks = rubric.topic_hooks if rubric else []
        total_pillars = len(pillars)

        node_progress = await get_node_verification_progress(
            self.session, owner_subject, source_id, core_concepts=pillars
        )

        covered_indices: list[int] = []
        if not node_progress.is_grounded and node_progress.verified_pillar_indices:
            covered_indices = list(node_progress.verified_pillar_indices)
            if node_progress.verified_pillar_names:
                initial_greeting = (
                    f"Hi! Welcome back to '{source_context.title}'. In our previous sessions, "
                    f"you already clearly explained {', '.join(node_progress.verified_pillar_names[:2])}. "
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

        initial_pillar_map = {
            str(i): ("previously_verified" if i in covered_indices else "untouched")
            for i in range(total_pillars)
        }
        pillar_states_blob: dict[str, Any] = {
            "pillars": initial_pillar_map,
            "pillar_probe_counts": {},
            "analogy_asked": False,
            "flagged_tension": None,
        }

        catalog_nodes = await list_grounded_catalog_for_owner(
            self.session,
            owner_subject,
            exclude_source_id=source_id,
            limit=150,
        )

        # Close read transaction before external Groq call
        if self.session.in_transaction():
            await self.session.commit()

        matched_prior_nodes: list[dict[str, Any]] = []
        if catalog_nodes:
            try:
                matched_prior_nodes = await self.groq_client.select_relevant_prior_nodes(
                    new_title=source_context.title,
                    new_domain=source_context.domain,
                    new_context=", ".join(topic_hooks) if topic_hooks else source_context.title,
                    catalog_nodes=catalog_nodes,
                    max_results=2,
                )
            except Exception as err:
                logger.warning("Prior node catalog selection failed at session start: %s", err)
                matched_prior_nodes = []

        teaching_session = TeachingSession(
            owner_subject=owner_subject,
            source_id=source_id,
            status="active",
            comprehension_stage="confused",
            covered_pillar_indices=covered_indices,
            total_pillars=total_pillars,
            pillar_verdicts=[],
            pillar_states=pillar_states_blob,
            matched_prior_nodes=matched_prior_nodes,
            referenced_prior_node_ids=[],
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

        max_turns = _compute_max_user_turns(total_pillars)
        missing_hooks = _compute_missing_topic_hooks(initial_pillar_map, topic_hooks, total_pillars)

        return (
            SessionDetailResponse(
                id=created_session.id,
                source_id=source_id,
                source_title=source_context.title,
                domain=source_context.domain,
                status=created_session.status,
                comprehension_stage=created_session.comprehension_stage,
                turns=[SessionTurnResponse.model_validate(created_turn)],
                covered_pillars_count=len(covered_indices),
                total_pillars=total_pillars,
                ready_to_verify=False,
                can_continue_in_session=True,
                missing_topic_hooks=missing_hooks,
                flagged_tension=None,
                user_turn_count=0,
                max_user_turns=max_turns,
                pillar_verdicts=[],
                created_at=created_session.created_at,
                updated_at=created_session.updated_at,
            ),
            True,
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

        rubric = await get_rubric_for_judge(self.session, teaching_session.source_id, owner_subject)
        topic_hooks = rubric.topic_hooks if rubric else []

        turns = await self.repository.list_turns_for_session(session_id)
        user_turn_count = sum(1 for t in turns if t.role == "user")
        max_turns = _compute_max_user_turns(teaching_session.total_pillars)

        state_blob = dict(teaching_session.pillar_states or {})
        pillar_map = cast(dict[str, str], state_blob.get("pillars", {}))
        flagged_tension = cast(str | None, state_blob.get("flagged_tension"))
        missing_hooks = _compute_missing_topic_hooks(
            pillar_map, topic_hooks, teaching_session.total_pillars
        )

        verdicts = [
            PillarVerdictResponse.model_validate(_normalize_pillar_verdict(v))
            for v in (teaching_session.pillar_verdicts or [])
        ]
        node_status: NodeEpistemicStatus | None = None
        if teaching_session.status == "completed":
            node_status = _resolve_completed_node_status(teaching_session, verdicts=verdicts)

        return SessionDetailResponse(
            id=teaching_session.id,
            source_id=teaching_session.source_id,
            source_title=source_context.title,
            domain=source_context.domain,
            status=teaching_session.status,
            comprehension_stage=teaching_session.comprehension_stage,
            turns=[SessionTurnResponse.model_validate(t) for t in turns],
            covered_pillars_count=teaching_session.covered_pillars_count,
            total_pillars=teaching_session.total_pillars,
            ready_to_verify=teaching_session.ready_to_verify,
            can_continue_in_session=user_turn_count < max_turns,
            missing_topic_hooks=missing_hooks,
            flagged_tension=flagged_tension,
            user_turn_count=user_turn_count,
            max_user_turns=max_turns,
            node_status=node_status,
            misconception_caught=teaching_session.misconception_caught,
            unresolved_jargon=list(teaching_session.unresolved_jargon or []),
            stress_test_passed=teaching_session.stress_test_passed,
            debrief_summary=teaching_session.feedback_summary,
            evaluated_at=teaching_session.evaluated_at,
            pillar_verdicts=verdicts,
            referenced_prior_node_ids=list(teaching_session.referenced_prior_node_ids or []),
            created_at=teaching_session.created_at,
            updated_at=teaching_session.updated_at,
        )

    async def get_vault_telemetry(self, owner_subject: str) -> VaultTelemetryResponse:
        graph_counts = await get_graph_counts_for_owner(self.session, owner_subject)
        sessions_completed = await self.repository.count_completed_sessions(owner_subject)
        return VaultTelemetryResponse(
            owner_subject=owner_subject,
            grounded_count=graph_counts.get("grounded_count", 0),
            synthesized_count=graph_counts.get("synthesized_count", 0),
            forming_count=graph_counts.get("forming_count", 0),
            misaligned_count=graph_counts.get("misaligned_count", 0),
            total_synapses=graph_counts.get("total_edges", 0),
            sessions_completed=sessions_completed,
        )

    async def nudge_session(
        self,
        owner_subject: str,
        session_id: UUID,
    ) -> NudgeResponse:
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

        turns = await self.repository.list_turns_for_session(session_id)
        user_turn_count = sum(1 for t in turns if t.role == "user")
        max_turns = _compute_max_user_turns(teaching_session.total_pillars)
        if user_turn_count >= max_turns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Session has reached the maximum turn budget.",
            )
        expected_max_order = turns[-1].turn_order if turns else 0

        source_context = await get_source_for_session(
            self.session, teaching_session.source_id, owner_subject
        )
        if source_context is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source was not found.",
            )

        rubric = await get_rubric_for_judge(self.session, teaching_session.source_id, owner_subject)
        pillars = rubric.core_concepts if rubric else []
        topic_hooks = rubric.topic_hooks if rubric else []

        state_blob = dict(teaching_session.pillar_states or {})
        pillar_map = cast(dict[str, str], state_blob.get("pillars", {}))
        flagged_tension = cast(str | None, state_blob.get("flagged_tension"))
        missing_hooks = _compute_missing_topic_hooks(
            pillar_map, topic_hooks, teaching_session.total_pillars
        )
        chosen_hook = missing_hooks[0] if missing_hooks else (flagged_tension or "edge cases")

        node_progress = await get_node_verification_progress(
            self.session, owner_subject, teaching_session.source_id, core_concepts=pillars
        )
        resumed_pillars = (
            node_progress.verified_pillar_names
            if (not node_progress.is_grounded and node_progress.verified_pillar_names)
            else None
        )
        history = [{"role": t.role, "content": t.content} for t in turns]

        # Close read transaction before external Groq call
        if self.session.in_transaction():
            await self.session.commit()

        try:
            student_payload = await self.groq_client.generate_student_turn(
                source_title=source_context.title,
                domain=source_context.domain,
                target_jargon=source_context.target_jargon,
                history=history,
                latest_user_explanation="",
                input_mode="text",
                resumed_verified_pillars=resumed_pillars,
                director_directive="NUDGE_MISSING_SCOPE",
                target_topic_hook=chosen_hook,
                analogous_prior_node=None,
            )
        except GroqServiceError as err:
            raise HTTPException(
                status_code=err.status_code,
                detail=err.message,
            ) from err

        locked_session, current_max_order = await self._lock_active_session_for_turn_write(
            session_id=session_id,
            owner_subject=owner_subject,
            expected_max_order=expected_max_order,
        )
        student_turn = SessionTurn(
            session_id=session_id,
            role="student",
            content=student_payload.reply,
            flagged_jargon=student_payload.flagged_jargon,
            input_mode="text",
            turn_order=current_max_order + 1,
        )
        await self.repository.create_turn(student_turn)
        await self.session.commit()
        await self.session.refresh(student_turn)

        return NudgeResponse(
            student_turn=SessionTurnResponse.model_validate(student_turn),
            ready_to_verify=locked_session.ready_to_verify,
            missing_topic_hooks=missing_hooks,
            flagged_tension=flagged_tension,
            can_continue_in_session=user_turn_count < max_turns,
        )

    async def _lock_active_session_for_turn_write(
        self,
        *,
        session_id: UUID,
        owner_subject: str,
        expected_max_order: int,
    ) -> tuple[TeachingSession, int]:
        """Acquire FOR UPDATE lock on session and verify active status and turn order."""
        locked_session = await self.repository.get_session_for_owner_for_update(
            session_id, owner_subject
        )
        if locked_session is None:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Teaching session was not found.",
            )
        if locked_session.status != "active":
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Teaching session is no longer active.",
            )
        current_max_order = await self.repository.get_max_turn_order(session_id)
        if current_max_order != expected_max_order:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another turn was submitted concurrently. Please retry.",
            )
        return locked_session, current_max_order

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

        # Idempotency: return existing evaluation without re-calling Judge
        if teaching_session.status == "completed" and teaching_session.evaluated_at is not None:
            telemetry_resp = await self.get_vault_telemetry(owner_subject)
            verdicts = [
                PillarVerdictResponse.model_validate(_normalize_pillar_verdict(v))
                for v in (teaching_session.pillar_verdicts or [])
            ]
            node_status = _resolve_completed_node_status(teaching_session, verdicts=verdicts)
            return SessionEvaluationResponse(
                session_id=teaching_session.id,
                source_id=teaching_session.source_id,
                status=teaching_session.status,
                node_status=node_status,
                grounded=node_status in ("grounded", "synthesized"),
                misconception_caught=teaching_session.misconception_caught,
                unresolved_jargon=list(teaching_session.unresolved_jargon or []),
                stress_test_passed=teaching_session.stress_test_passed,
                debrief_summary=teaching_session.feedback_summary or "",
                evaluated_at=teaching_session.evaluated_at,
                covered_pillars_count=teaching_session.covered_pillars_count,
                total_pillars=teaching_session.total_pillars,
                newly_verified_pillars_count=0,
                pillar_verdicts=verdicts,
                referenced_prior_node_ids=list(teaching_session.referenced_prior_node_ids or []),
                vault_telemetry=telemetry_resp,
            )

        rubric = await get_rubric_for_judge(self.session, teaching_session.source_id, owner_subject)
        if rubric is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source rubric was not found.",
            )

        node_progress = await get_node_verification_progress(
            self.session,
            owner_subject,
            teaching_session.source_id,
            core_concepts=rubric.core_concepts,
        )
        prior_verified_indices = (
            list(node_progress.verified_pillar_indices)
            if (node_progress and not node_progress.is_grounded)
            else []
        )

        session_source_id = teaching_session.source_id
        matched_prior_nodes = list(teaching_session.matched_prior_nodes or [])

        acquired = await self.repository.try_begin_evaluation(
            session_id, owner_subject, stale_after_seconds=120
        )
        if not acquired:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Session evaluation is already in progress.",
            )

        # Commit evaluating status so concurrent requests see status == "evaluating"
        await self.session.commit()
        self.session.expire(teaching_session)

        turns_data: list[dict[str, Any]] = [
            {"role": t.role, "content": t.content, "flagged_jargon": t.flagged_jargon}
            for t in turns
        ]

        try:
            evaluation = await self.groq_client.evaluate_session(
                source_title=rubric.title,
                domain=rubric.domain,
                core_concepts=rubric.core_concepts,
                causal_claims=rubric.causal_claims,
                target_jargon=rubric.target_jargon,
                common_misconceptions=rubric.common_misconceptions,
                turns=turns_data,
                prior_verified_indices=prior_verified_indices,
                matched_prior_nodes=matched_prior_nodes,
            )

            prior_set: set[int] = set(prior_verified_indices)
            verified_set: set[int] = {
                int(v.pillar_index)
                for v in evaluation.pillar_verdicts
                if v.status in ("solid", "previously_verified")
            }
            newly_verified_set = verified_set - prior_set
            newly_verified_count = len(newly_verified_set)
            verified_indices = sorted(verified_set)
            total_pillars = len(rubric.core_concepts)

            verified_points = [
                v.pillar_name
                for v in evaluation.pillar_verdicts
                if v.status in ("solid", "previously_verified")
            ]

            evaluated_at = datetime.now(UTC)

            node_status = await record_session_evaluation_in_graph(
                self.session,
                self.groq_client,
                owner_subject=owner_subject,
                source_id=session_source_id,
                session_id=session_id,
                concept_name=rubric.title,
                domain=rubric.domain,
                verified_pillar_indices=verified_indices,
                total_pillars=total_pillars,
                misconception_caught=evaluation.misconception_caught,
                unresolved_jargon=evaluation.unresolved_jargon,
                stress_test_passed=evaluation.stress_test_passed,
                debrief_summary=evaluation.debrief_summary,
                verified_points=verified_points,
                referenced_prior_node_ids=evaluation.referenced_prior_node_ids,
            )

            teaching_session = await self.repository.get_session_for_owner(
                session_id, owner_subject
            )
            if teaching_session is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Teaching session was not found.",
                )

            teaching_session.status = "completed"
            teaching_session.node_status = node_status
            teaching_session.evaluating_started_at = None
            teaching_session.feedback_summary = evaluation.debrief_summary
            teaching_session.misconception_caught = evaluation.misconception_caught
            teaching_session.unresolved_jargon = evaluation.unresolved_jargon
            teaching_session.stress_test_passed = evaluation.stress_test_passed
            teaching_session.referenced_prior_node_ids = evaluation.referenced_prior_node_ids
            teaching_session.evaluated_at = evaluated_at
            teaching_session.total_pillars = total_pillars
            teaching_session.pillar_verdicts = [v.model_dump() for v in evaluation.pillar_verdicts]
            teaching_session.covered_pillar_indices = verified_indices

            await self.session.commit()

        except BaseException as exc:
            try:
                await self.session.rollback()
            except Exception as rollback_err:
                logger.warning("Rollback failed during evaluation recovery: %s", rollback_err)
            try:
                await self.session.execute(
                    update(TeachingSession)
                    .where(
                        TeachingSession.id == session_id,
                        TeachingSession.owner_subject == owner_subject,
                        TeachingSession.status == "evaluating",
                    )
                    .values(
                        status="active",
                        evaluating_started_at=None,
                        updated_at=datetime.now(UTC),
                    )
                )
                await self.session.commit()
            except Exception as recovery_err:
                logger.error("Failed to recover session status to active: %s", recovery_err)
                try:
                    await self.session.rollback()
                except Exception:
                    pass

            if isinstance(exc, HTTPException):
                raise exc
            if isinstance(exc, GroqServiceError):
                raise HTTPException(
                    status_code=exc.status_code,
                    detail=exc.message,
                ) from exc
            if isinstance(exc, Exception):
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to complete session evaluation.",
                ) from exc
            raise

        telemetry_resp = await self.get_vault_telemetry(owner_subject)
        verdicts_resp = [
            PillarVerdictResponse(
                pillar_index=v.pillar_index,
                pillar_name=v.pillar_name,
                status=v.status,
                evidence_quote=v.evidence_quote,
                gap_note=v.gap_note,
            )
            for v in evaluation.pillar_verdicts
        ]

        return SessionEvaluationResponse(
            session_id=teaching_session.id,
            source_id=teaching_session.source_id,
            status="completed",
            node_status=node_status,
            grounded=node_status in ("grounded", "synthesized"),
            misconception_caught=evaluation.misconception_caught,
            unresolved_jargon=evaluation.unresolved_jargon,
            stress_test_passed=evaluation.stress_test_passed,
            debrief_summary=evaluation.debrief_summary,
            evaluated_at=evaluated_at,
            covered_pillars_count=len(teaching_session.covered_pillar_indices),
            total_pillars=total_pillars,
            newly_verified_pillars_count=newly_verified_count,
            pillar_verdicts=verdicts_resp,
            referenced_prior_node_ids=evaluation.referenced_prior_node_ids,
            vault_telemetry=telemetry_resp,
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

        items: list[SessionResponse] = []
        for r in page_rows:
            node_status: NodeEpistemicStatus | None = None
            if r.status == "completed":
                node_status = _resolve_completed_node_status(r)
            items.append(
                SessionResponse(
                    id=r.id,
                    source_id=r.source_id,
                    source_title=source_map.get(r.source_id, ("", "tech"))[0],
                    domain=source_map.get(r.source_id, ("", "tech"))[1],
                    status=r.status,
                    comprehension_stage=r.comprehension_stage,
                    node_status=node_status,
                    covered_pillars_count=r.covered_pillars_count,
                    total_pillars=r.total_pillars,
                    ready_to_verify=r.ready_to_verify,
                    stress_test_passed=r.stress_test_passed,
                    created_at=r.created_at,
                    updated_at=r.updated_at,
                )
            )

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

        rubric = await get_rubric_for_judge(self.session, teaching_session.source_id, owner_subject)
        pillars = rubric.core_concepts if rubric else []
        topic_hooks = rubric.topic_hooks if rubric else []
        common_misconceptions = rubric.common_misconceptions if rubric else []
        total_pillars = len(pillars)
        effective_total_pillars = (
            total_pillars if total_pillars > 0 else teaching_session.total_pillars
        )

        node_progress = await get_node_verification_progress(
            self.session, owner_subject, teaching_session.source_id, core_concepts=pillars
        )
        prior_verified_indices = (
            list(node_progress.verified_pillar_indices)
            if (node_progress and not node_progress.is_grounded)
            else []
        )

        turns = await self.repository.list_turns_for_session(session_id)
        existing_user_turns = sum(1 for t in turns if t.role == "user")
        max_user_turns = _compute_max_user_turns(effective_total_pillars)
        if existing_user_turns >= max_user_turns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Session has reached the maximum turn budget.",
            )

        expected_max_order = turns[-1].turn_order if turns else 0
        history: list[dict[str, str]] = [{"role": t.role, "content": t.content} for t in turns]
        transcript_so_far: list[dict[str, Any]] = [
            {"role": t.role, "content": t.content} for t in turns
        ] + [{"role": "user", "content": clean_content}]

        user_turn_count = existing_user_turns + 1
        prior_stress_test_passed = bool(teaching_session.stress_test_passed)

        state_blob = dict(teaching_session.pillar_states or {})
        existing_pillar_map = cast(dict[str, str], dict(state_blob.get("pillars", {})))
        probe_counts = cast(dict[str, int], dict(state_blob.get("pillar_probe_counts", {})))
        analogy_asked = bool(state_blob.get("analogy_asked", False))
        matched_prior_nodes = list(teaching_session.matched_prior_nodes or [])

        resumed_pillars = (
            node_progress.verified_pillar_names
            if (
                node_progress
                and not node_progress.is_grounded
                and node_progress.verified_pillar_names
            )
            else None
        )

        # Close read transaction before external Groq calls
        if self.session.in_transaction():
            await self.session.commit()

        # Sequential 2-Step Pipeline:
        # Step 1: Silent Director (llama-3.1-8b-instant)
        try:
            if pillars:
                director = await self.groq_client.analyze_turn_director(
                    core_concepts=pillars,
                    topic_hooks=topic_hooks,
                    target_jargon=source_context.target_jargon,
                    common_misconceptions=common_misconceptions,
                    prior_verified_indices=prior_verified_indices,
                    existing_pillar_states=existing_pillar_map,
                    matched_prior_nodes=matched_prior_nodes,
                    transcript=transcript_so_far,
                    input_mode=input_mode,
                    user_turn_count=user_turn_count,
                    max_user_turns=max_user_turns,
                )
            else:
                director = DirectorTurnPayload()

            # Deterministic Python Guardrails
            rank = {"untouched": 0, "shaky": 1, "solid": 2, "previously_verified": 3}
            prior_set = set(prior_verified_indices)
            merged_pillar_map: dict[str, str] = {}
            for i in range(total_pillars):
                key = str(i)
                if i in prior_set:
                    merged_pillar_map[key] = "previously_verified"
                else:
                    prev_s = existing_pillar_map.get(key, "untouched")
                    dir_s = director.pillar_states.get(key, "untouched")
                    if dir_s == "previously_verified":
                        dir_s = "solid"
                    merged_pillar_map[key] = (
                        dir_s if rank.get(dir_s, 0) >= rank.get(prev_s, 0) else prev_s
                    )

            effective_stress_test_passed = bool(
                prior_stress_test_passed or director.stress_test_passed
            )

            next_directive = director.next_directive
            target_idx = director.target_pillar_index
            target_hook = director.target_topic_hook
            analogous_prior_node: dict[str, Any] | None = None

            if (
                target_idx is not None
                and 0 <= target_idx < total_pillars
                and next_directive
                in ("PROBE_MECHANISM_GAP", "CALL_OUT_JARGON", "NUDGE_MISSING_SCOPE")
            ):
                cnt = int(probe_counts.get(str(target_idx), 0))
                if cnt >= 2 or director.stalled_on_pillar:
                    alt_idx = next(
                        (
                            j
                            for j in range(total_pillars)
                            if j != target_idx
                            and merged_pillar_map.get(str(j), "untouched") in ("untouched", "shaky")
                            and int(probe_counts.get(str(j), 0)) < 2
                        ),
                        None,
                    )
                    if alt_idx is not None:
                        next_directive = "PARK_STALLED_AND_MOVE_ON"
                        target_idx = alt_idx
                        target_hook = topic_hooks[alt_idx] if alt_idx < len(topic_hooks) else None
                        probe_counts[str(alt_idx)] = int(probe_counts.get(str(alt_idx), 0)) + 1
                    else:
                        next_directive = "WRAP_UP_FOR_VERIFICATION"
                        target_idx = None
                        target_hook = None
                else:
                    probe_counts[str(target_idx)] = cnt + 1

            has_solid_or_shaky = any(
                merged_pillar_map.get(str(i)) in ("solid", "shaky") for i in range(total_pillars)
            )
            all_solid = total_pillars > 0 and all(
                merged_pillar_map.get(str(i)) in ("solid", "previously_verified")
                for i in range(total_pillars)
            )

            if next_directive == "ASK_CROSS_CONCEPT_ANALOGY":
                if not analogy_asked and matched_prior_nodes and has_solid_or_shaky:
                    analogy_asked = True
                    matched_by_id = {str(n.get("id")): n for n in matched_prior_nodes}
                    if director.referenced_prior_node_id in matched_by_id:
                        analogous_prior_node = matched_by_id[director.referenced_prior_node_id]
                    else:
                        analogous_prior_node = matched_prior_nodes[0]
                else:
                    next_directive = "ASK_COUNTERFACTUAL" if all_solid else "PROBE_MECHANISM_GAP"

            if all_solid and not effective_stress_test_passed and user_turn_count < max_user_turns:
                if matched_prior_nodes and not analogy_asked:
                    next_directive = "ASK_CROSS_CONCEPT_ANALOGY"
                    analogy_asked = True
                    analogous_prior_node = matched_prior_nodes[0]
                else:
                    next_directive = "ASK_COUNTERFACTUAL"

            ready_to_verify = (all_solid and effective_stress_test_passed) or (
                user_turn_count >= max_user_turns
            )
            if ready_to_verify:
                next_directive = "WRAP_UP_FOR_VERIFICATION"

            word_count = len(clean_content.split())
            if word_count < 6:
                if not ready_to_verify:
                    next_directive = "PROBE_MECHANISM_GAP"
                target_hook = None
            elif next_directive == "NUDGE_MISSING_SCOPE" and (
                user_turn_count < 2 or not has_solid_or_shaky
            ):
                next_directive = "PROBE_MECHANISM_GAP"
                target_hook = None

            # Strict Epistemic Isolation:
            # - target_topic_hook ONLY passed when directive == "NUDGE_MISSING_SCOPE"
            # - analogous_prior_node ONLY passed when directive == "ASK_CROSS_CONCEPT_ANALOGY"
            student_hook = target_hook if next_directive == "NUDGE_MISSING_SCOPE" else None
            student_analogy = (
                analogous_prior_node if next_directive == "ASK_CROSS_CONCEPT_ANALOGY" else None
            )

            # Step 2: Epistemically Isolated Student AI (llama-3.3-70b-versatile)
            student_payload = await self.groq_client.generate_student_turn(
                source_title=source_context.title,
                domain=source_context.domain,
                target_jargon=source_context.target_jargon,
                history=history,
                latest_user_explanation=clean_content,
                input_mode=input_mode,
                resumed_verified_pillars=resumed_pillars,
                director_directive=next_directive,
                target_topic_hook=student_hook,
                analogous_prior_node=student_analogy,
            )
        except GroqServiceError as err:
            raise HTTPException(
                status_code=err.status_code,
                detail=err.message,
            ) from err

        if ready_to_verify:
            final_stage = "ready_for_evaluation"
        elif student_payload.comprehension_stage == "ready_for_evaluation":
            final_stage = "probing_mechanisms" if user_turn_count > 1 else "grasping_basics"
        else:
            final_stage = student_payload.comprehension_stage

        combined_jargon = sorted(set(director.flagged_jargon) | set(student_payload.flagged_jargon))
        missing_hooks = _compute_missing_topic_hooks(merged_pillar_map, topic_hooks, total_pillars)

        if director.suspected_misconception:
            flagged_tension: str | None = director.suspected_misconception
        elif combined_jargon:
            flagged_tension = f"Unexplained terms: {', '.join(combined_jargon)}"
        else:
            flagged_tension = None

        covered_indices = [
            i
            for i in range(total_pillars)
            if merged_pillar_map.get(str(i)) in ("solid", "previously_verified")
        ]

        locked_session, current_max_order = await self._lock_active_session_for_turn_write(
            session_id=session_id,
            owner_subject=owner_subject,
            expected_max_order=expected_max_order,
        )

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
            flagged_jargon=combined_jargon,
            input_mode="text",
            turn_order=current_max_order + 2,
        )
        await self.repository.create_turn(student_turn)

        if locked_session.total_pillars == 0 and total_pillars > 0:
            locked_session.total_pillars = total_pillars
        locked_session.pillar_states = {
            "pillars": merged_pillar_map,
            "pillar_probe_counts": probe_counts,
            "analogy_asked": analogy_asked,
            "flagged_tension": flagged_tension,
        }
        locked_session.covered_pillar_indices = covered_indices
        locked_session.stress_test_passed = effective_stress_test_passed
        locked_session.ready_to_verify = ready_to_verify
        locked_session.comprehension_stage = final_stage

        await self.session.commit()
        await self.session.refresh(user_turn)
        await self.session.refresh(student_turn)

        return TurnExchangeResponse(
            user_turn=SessionTurnResponse.model_validate(user_turn),
            student_turn=SessionTurnResponse.model_validate(student_turn),
            comprehension_stage=locked_session.comprehension_stage,
            covered_pillars_count=len(covered_indices),
            total_pillars=locked_session.total_pillars,
            ready_to_verify=ready_to_verify,
            missing_topic_hooks=missing_hooks,
            flagged_tension=flagged_tension,
            can_continue_in_session=user_turn_count < max_user_turns,
            user_turn_count=user_turn_count,
            max_user_turns=max_user_turns,
            stress_test_passed=effective_stress_test_passed,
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

        raw_content_type = (
            "audio/webm" if audio_file.content_type is None else audio_file.content_type
        )
        base_content_type = raw_content_type.split(";", 1)[0].strip().lower()
        if base_content_type not in ALLOWED_AUDIO_MIME_TYPES:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Unsupported audio media type: {base_content_type or 'unknown'}.",
            )

        audio_bytes = await audio_file.read(MAX_AUDIO_BYTES + 1)
        if not audio_bytes:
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

        # Close read transaction before external Whisper STT call
        if self.session.in_transaction():
            await self.session.commit()

        try:
            transcript = await self.groq_client.transcribe_audio(
                audio_bytes=audio_bytes,
                filename=filename,
                content_type=base_content_type,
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
