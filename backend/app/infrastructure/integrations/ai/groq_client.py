import asyncio
import json
import logging
import math
import time
from collections.abc import Awaitable, Callable, Sequence
from datetime import UTC
from email.utils import parsedate_to_datetime
from typing import Any, NoReturn, cast

import httpx

from app.infrastructure.integrations.ai.prompts import (
    CATALOG_SELECTOR_SYSTEM_PROMPT,
    DIRECTOR_SYSTEM_PROMPT,
    GRAPH_SYNTHESIS_SYSTEM_PROMPT,
    JUDGE_SYSTEM_PROMPT,
    RUBRIC_SYSTEM_PROMPT,
    STUDENT_SYSTEM_PROMPT,
    build_catalog_selector_prompt,
    build_director_turn_prompt,
    build_graph_synthesis_prompt,
    build_judge_evaluation_prompt,
    build_rubric_user_prompt,
    build_student_turn_prompt,
)
from app.infrastructure.integrations.ai.rubric_fallback import (
    ComprehensionStage,
    ConceptEdgeDraft,
    DirectorDirective,
    DirectorTurnPayload,
    GraphSynthesisPayload,
    JudgeEvaluationPayload,
    PillarStateValue,
    PillarVerdict,
    RubricPayload,
    StudentTurnPayload,
)

logger = logging.getLogger(__name__)

_TRANSIENT_RETRY_STATUS_CODES: frozenset[int] = frozenset({429, 502, 503, 504})
_DEFAULT_BACKOFF_SECONDS: tuple[float, ...] = (1.0, 2.0)
_MAX_TRANSIENT_RETRIES = 2
_MAX_RETRY_AFTER_SECONDS = 5.0

SleepFn = Callable[[float], Awaitable[None]]
ClockFn = Callable[[], float]


class GroqServiceError(Exception):
    def __init__(self, message: str, status_code: int = 503) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class GroqClient:
    _default_transport: httpx.AsyncBaseTransport | None = None
    _default_sleep: SleepFn | None = None

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "llama-3.3-70b-versatile",
        director_model: str = "llama-3.1-8b-instant",
        stt_model: str = "whisper-large-v3-turbo",
        base_url: str = "https://api.groq.com/openai/v1",
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
        http_client: httpx.AsyncClient | None = None,
        sleep: SleepFn | None = None,
        clock: ClockFn | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.director_model = director_model
        self.stt_model = stt_model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.transport = transport if transport is not None else self._default_transport
        self.http_client = http_client
        self.sleep = sleep
        self.clock = clock or time.time

    async def _post_request(self, url: str, **kwargs: Any) -> httpx.Response:
        effective_transport = (
            self.transport if self.transport is not None else self._default_transport
        )
        if effective_transport is not None or self.http_client is None:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                transport=effective_transport,
            ) as client:
                return await client.post(url, **kwargs)
        return await self.http_client.post(url, timeout=self.timeout, **kwargs)

    def _resolve_sleep(self) -> SleepFn:
        if self.sleep is not None:
            return self.sleep
        if self._default_sleep is not None:
            return self._default_sleep
        return asyncio.sleep

    def _compute_retry_delay(self, response: httpx.Response, attempt: int) -> float:
        default_delay = (
            _DEFAULT_BACKOFF_SECONDS[attempt]
            if attempt < len(_DEFAULT_BACKOFF_SECONDS)
            else _DEFAULT_BACKOFF_SECONDS[-1]
        )
        raw_retry_after = response.headers.get("Retry-After")
        if raw_retry_after is None:
            return default_delay
        cleaned = raw_retry_after.strip()
        if not cleaned:
            return default_delay
        try:
            numeric_delay = float(cleaned)
            if math.isfinite(numeric_delay):
                return min(_MAX_RETRY_AFTER_SECONDS, max(0.0, numeric_delay))
        except ValueError:
            pass
        try:
            parsed_dt = parsedate_to_datetime(cleaned)
            if parsed_dt.tzinfo is None:
                parsed_dt = parsed_dt.replace(tzinfo=UTC)
            now_ts = self.clock()
            delta = parsed_dt.timestamp() - now_ts
            return min(_MAX_RETRY_AFTER_SECONDS, max(0.0, delta))
        except (TypeError, ValueError):
            return default_delay

    async def _post_with_retry(self, url: str, **kwargs: Any) -> httpx.Response:
        sleep_fn = self._resolve_sleep()
        for attempt in range(_MAX_TRANSIENT_RETRIES + 1):
            response = await self._post_request(url, **kwargs)
            if (
                response.status_code in _TRANSIENT_RETRY_STATUS_CODES
                and attempt < _MAX_TRANSIENT_RETRIES
            ):
                delay = self._compute_retry_delay(response, attempt)
                logger.warning(
                    "Groq AI transient HTTP %s; retrying attempt %d/%d in %.2fs",
                    response.status_code,
                    attempt + 1,
                    _MAX_TRANSIENT_RETRIES,
                    delay,
                )
                await sleep_fn(delay)
                continue
            response.raise_for_status()
            return response
        raise RuntimeError("Unreachable retry loop termination.")  # pragma: no cover

    @staticmethod
    def _raise_for_http_status_error(err: httpx.HTTPStatusError, *, context: str) -> NoReturn:
        logger.error(
            "Groq AI %s HTTP error %s: %s",
            context,
            err.response.status_code,
            err.response.text,
        )
        if err.response.status_code == 429:
            raise GroqServiceError(
                "Groq AI rate limit exceeded. Please wait a moment and try again.",
                status_code=429,
            ) from err
        raise GroqServiceError(
            "Groq AI service returned an upstream error. Please try again shortly.",
            status_code=503,
        ) from err

    @staticmethod
    def _parse_json_object(raw_text: str) -> dict[str, Any]:
        """Strip optional markdown code fences and parse JSON object."""
        text = raw_text.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        try:
            parsed_any: Any = json.loads(text)
            if not isinstance(parsed_any, dict):
                logger.error("Groq AI returned non-dict JSON: %s", raw_text)
                raise GroqServiceError(
                    "Groq AI returned an invalid response format. Please retry.",
                    status_code=502,
                )
            result: dict[str, Any] = cast(dict[str, Any], parsed_any)
            return result
        except (json.JSONDecodeError, Exception) as err:
            if isinstance(err, GroqServiceError):
                raise
            logger.error("Failed to parse Groq AI JSON response: %s; error: %s", raw_text, err)
            raise GroqServiceError(
                "Groq AI returned an invalid response format. Please retry.",
                status_code=502,
            ) from err

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        model: str | None = None,
    ) -> dict[str, Any]:
        """Reusable JSON completion helper using Groq's OpenAI-compatible endpoint."""
        if not self.api_key or not self.api_key.strip():
            logger.warning("APP_GROQ_API_KEY is not configured.")
            raise GroqServiceError(
                "Groq AI service is not configured. Please set APP_GROQ_API_KEY in the backend environment.",
                status_code=503,
            )

        resolved_model = model or self.model
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        body: dict[str, Any] = {
            "model": resolved_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": temperature,
        }
        if "gpt-oss" in resolved_model.lower():
            body["reasoning_effort"] = "low"

        try:
            try:
                response = await self._post_with_retry(url, headers=headers, json=body)
            except httpx.HTTPStatusError as err:
                if (
                    err.response.status_code == 400
                    and "json_validate_failed" in err.response.text
                    and "response_format" in body
                ):
                    logger.warning(
                        "Groq AI json_validate_failed for model %s; retrying without response_format.",
                        resolved_model,
                    )
                    fallback_body = {k: v for k, v in body.items() if k != "response_format"}
                    response = await self._post_with_retry(url, headers=headers, json=fallback_body)
                else:
                    raise
            data = response.json()
            choices = data.get("choices", [])
            if not choices:
                logger.error("Empty choices returned by Groq AI: %s", data)
                raise GroqServiceError(
                    "Groq AI returned an empty response. Please retry.",
                    status_code=502,
                )
            raw_content = str(choices[0].get("message", {}).get("content", ""))
            return self._parse_json_object(raw_content)
        except httpx.TimeoutException as err:
            logger.error("Groq AI request timed out: %s", err)
            raise GroqServiceError(
                "Groq AI request timed out. Please try again.",
                status_code=503,
            ) from err
        except httpx.HTTPStatusError as err:
            self._raise_for_http_status_error(err, context="chat")
        except httpx.RequestError as err:
            logger.error("Groq AI request error: %s", err)
            raise GroqServiceError(
                "Unable to reach Groq AI service. Please check network connectivity.",
                status_code=503,
            ) from err

    async def extract_rubric(self, title: str, content_markdown: str) -> RubricPayload:
        """Extract Feynman Rubric (with aligned topic_hooks) from source article using Groq LLM."""
        user_prompt = build_rubric_user_prompt(title, content_markdown)
        parsed = await self.complete_json(
            system_prompt=RUBRIC_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.1,
        )

        try:
            concepts = [str(c).strip() for c in parsed.get("core_concepts", []) if str(c).strip()]
            raw_hooks = [str(h).strip() for h in parsed.get("topic_hooks", []) if str(h).strip()]
            claims = [str(c).strip() for c in parsed.get("causal_claims", []) if str(c).strip()]
            jargon = [
                str(j).strip().lower() for j in parsed.get("target_jargon", []) if str(j).strip()
            ]
            misconceptions = [
                str(m).strip() for m in parsed.get("common_misconceptions", []) if str(m).strip()
            ]

            if not concepts or not claims:
                logger.error(
                    "Groq AI returned incomplete rubric items: concepts=%d, claims=%d",
                    len(concepts),
                    len(claims),
                )
                raise GroqServiceError(
                    "Groq AI returned incomplete rubric extraction. Please retry.",
                    status_code=502,
                )

            # Enforce 1:1 alignment between topic_hooks and core_concepts without leaking core_concepts
            aligned_hooks: list[str] = []
            for i in range(len(concepts)):
                if i < len(raw_hooks):
                    aligned_hooks.append(raw_hooks[i][:80])
                else:
                    aligned_hooks.append(f"core mechanism {i + 1}")

            return RubricPayload(
                core_concepts=concepts,
                topic_hooks=aligned_hooks,
                causal_claims=claims,
                target_jargon=jargon,
                common_misconceptions=misconceptions,
            )
        except Exception as err:
            if isinstance(err, GroqServiceError):
                raise
            logger.error("Invalid rubric schema returned by Groq AI: %s; error: %s", parsed, err)
            raise GroqServiceError(
                "Groq AI returned an invalid rubric format. Please retry.",
                status_code=502,
            ) from err

    async def analyze_turn_director(
        self,
        *,
        core_concepts: list[str],
        topic_hooks: list[str],
        target_jargon: list[str],
        common_misconceptions: list[str],
        prior_verified_indices: list[int],
        existing_pillar_states: dict[str, str],
        matched_prior_nodes: list[dict[str, Any]],
        transcript: list[dict[str, Any]],
        input_mode: str,
        user_turn_count: int,
        max_user_turns: int,
        causal_claims: Sequence[str] = (),
    ) -> DirectorTurnPayload:
        """Analyze turn progress behind the one-way mirror using fast director model."""
        prompt = build_director_turn_prompt(
            core_concepts=core_concepts,
            causal_claims=causal_claims,
            topic_hooks=topic_hooks,
            target_jargon=target_jargon,
            common_misconceptions=common_misconceptions,
            prior_verified_indices=prior_verified_indices,
            existing_pillar_states=existing_pillar_states,
            matched_prior_nodes=matched_prior_nodes,
            transcript=transcript,
            input_mode=input_mode,
            user_turn_count=user_turn_count,
            max_user_turns=max_user_turns,
        )
        parsed = await self.complete_json(
            system_prompt=DIRECTOR_SYSTEM_PROMPT,
            user_prompt=prompt,
            temperature=0.1,
            model=self.director_model,
        )

        valid_states: set[PillarStateValue] = {
            "solid",
            "shaky",
            "untouched",
            "previously_verified",
        }
        valid_directives: set[DirectorDirective] = {
            "CALL_OUT_JARGON",
            "PROBE_MECHANISM_GAP",
            "ASK_COUNTERFACTUAL",
            "ASK_CROSS_CONCEPT_ANALOGY",
            "NUDGE_MISSING_SCOPE",
            "PARK_STALLED_AND_MOVE_ON",
            "WRAP_UP_FOR_VERIFICATION",
        }

        num_pillars = len(core_concepts)
        raw_evidence = parsed.get("pillar_evidence", {})
        pillar_evidence: dict[str, str] = {}
        if isinstance(raw_evidence, dict):
            raw_ev_dict = cast(dict[str, Any], raw_evidence)
            for k, v in raw_ev_dict.items():
                try:
                    idx = int(k)
                except (ValueError, TypeError):
                    continue
                if 0 <= idx < num_pillars and isinstance(v, str) and v.strip():
                    pillar_evidence[str(idx)] = v.strip()

        raw_states = parsed.get("pillar_states", {})
        pillar_states: dict[str, PillarStateValue] = {}
        if isinstance(raw_states, dict):
            raw_dict = cast(dict[str, Any], raw_states)
            for k, v in raw_dict.items():
                try:
                    idx = int(k)
                except (ValueError, TypeError):
                    continue
                if 0 <= idx < num_pillars:
                    val_str = str(v).strip().lower()
                    state_val: PillarStateValue = (
                        val_str if val_str in valid_states else "untouched"  # type: ignore[assignment]
                    )
                    pillar_states[str(idx)] = state_val

        for i in range(num_pillars):
            key = str(i)
            if i in prior_verified_indices:
                if pillar_states.get(key) not in ("shaky", "solid"):
                    pillar_states[key] = "previously_verified"
            elif key not in pillar_states:
                pillar_states[key] = "untouched"

        flagged_jargon = [
            str(j).strip().lower() for j in parsed.get("flagged_jargon", []) if str(j).strip()
        ]
        raw_misconception = parsed.get("suspected_misconception")
        suspected_misconception = (
            raw_misconception.strip()
            if isinstance(raw_misconception, str) and raw_misconception.strip()
            else None
        )

        raw_directive = str(parsed.get("next_directive", "PROBE_MECHANISM_GAP")).strip().upper()
        next_directive: DirectorDirective = (
            raw_directive if raw_directive in valid_directives else "PROBE_MECHANISM_GAP"  # type: ignore[assignment]
        )

        target_pillar_index: int | None = None
        raw_target_idx = parsed.get("target_pillar_index")
        if raw_target_idx is not None:
            try:
                idx_val = int(str(raw_target_idx))
                if 0 <= idx_val < num_pillars:
                    target_pillar_index = idx_val
            except (ValueError, TypeError):
                target_pillar_index = None

        target_topic_hook: str | None = None
        if target_pillar_index is not None and target_pillar_index < len(topic_hooks):
            target_topic_hook = topic_hooks[target_pillar_index]
        elif isinstance(raw_hook := parsed.get("target_topic_hook"), str) and raw_hook.strip():
            target_topic_hook = raw_hook.strip()

        raw_ref_id = parsed.get("referenced_prior_node_id")
        ref_id = raw_ref_id.strip() if isinstance(raw_ref_id, str) and raw_ref_id.strip() else None

        return DirectorTurnPayload(
            pillar_evidence=pillar_evidence,
            pillar_states=pillar_states,
            flagged_jargon=flagged_jargon,
            suspected_misconception=suspected_misconception,
            stress_test_passed=bool(parsed.get("stress_test_passed", False)),
            stalled_on_pillar=bool(parsed.get("stalled_on_pillar", False)),
            next_directive=next_directive,
            target_pillar_index=target_pillar_index,
            target_topic_hook=target_topic_hook,
            referenced_prior_node_id=ref_id,
        )

    async def generate_student_turn(
        self,
        source_title: str,
        domain: str,
        target_jargon: list[str],
        history: list[dict[str, str]],
        latest_user_explanation: str,
        input_mode: str = "text",
        resumed_verified_pillars: list[str] | None = None,
        director_directive: str = "PROBE_MECHANISM_GAP",
        target_topic_hook: str | None = None,
        analogous_prior_node: dict[str, Any] | None = None,
        repair_note: str | None = None,
        active_flagged_jargon: list[str] | None = None,
    ) -> StudentTurnPayload:
        """Generate epistemically isolated Student AI dialogue turn."""
        user_prompt = build_student_turn_prompt(
            source_title=source_title,
            domain=domain,
            target_jargon=target_jargon,
            history=history,
            latest_user_explanation=latest_user_explanation,
            input_mode=input_mode,
            resumed_verified_pillars=resumed_verified_pillars,
            director_directive=director_directive,
            target_topic_hook=target_topic_hook,
            analogous_prior_node=analogous_prior_node,
            repair_note=repair_note,
            active_flagged_jargon=active_flagged_jargon,
        )

        parsed = await self.complete_json(
            system_prompt=STUDENT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.3,
        )

        try:
            reply = str(parsed.get("reply", "")).strip()
            flagged = [
                str(j).strip().lower() for j in parsed.get("flagged_jargon", []) if str(j).strip()
            ]
            raw_stage = parsed.get("comprehension_stage", "confused")
            valid_stages: set[ComprehensionStage] = {
                "confused",
                "grasping_basics",
                "probing_mechanisms",
                "ready_for_evaluation",
            }
            stage: ComprehensionStage = (
                raw_stage if raw_stage in valid_stages else "confused"  # type: ignore[assignment]
            )

            # Sanity clamp: if the latest user explanation has fewer than 6 words (unless explicit nudge),
            # never allow comprehension_stage to advance to probing_mechanisms or ready_for_evaluation
            word_count = len(latest_user_explanation.strip().split())
            if (
                director_directive != "NUDGE_MISSING_SCOPE"
                and word_count < 6
                and stage in ("probing_mechanisms", "ready_for_evaluation")
            ):
                stage = "confused"

            return StudentTurnPayload(
                reply=reply or "Wait, could you explain that in simpler terms?",
                flagged_jargon=flagged,
                comprehension_stage=stage,
            )
        except Exception as err:
            logger.error(
                "Invalid Student turn schema returned by Groq AI: %s; error: %s",
                parsed,
                err,
            )
            raise GroqServiceError(
                "Groq AI returned an invalid response format. Please retry.",
                status_code=502,
            ) from err

    async def evaluate_session(
        self,
        source_title: str,
        domain: str,
        core_concepts: list[str],
        causal_claims: list[str],
        target_jargon: list[str],
        common_misconceptions: list[str],
        turns: list[dict[str, Any]],
        prior_verified_indices: list[int] | None = None,
        matched_prior_nodes: list[dict[str, Any]] | None = None,
    ) -> JudgeEvaluationPayload:
        """Evaluate a teaching session against the hidden Ground-Truth Rubric (zero percentages)."""
        user_prompt = build_judge_evaluation_prompt(
            source_title=source_title,
            domain=domain,
            core_concepts=core_concepts,
            causal_claims=causal_claims,
            target_jargon=target_jargon,
            common_misconceptions=common_misconceptions,
            turns=turns,
            prior_verified_indices=prior_verified_indices,
            matched_prior_nodes=matched_prior_nodes,
        )

        parsed = await self.complete_json(
            system_prompt=JUDGE_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.1,
        )

        try:
            prior_set = set(prior_verified_indices or [])
            valid_statuses: set[PillarStateValue] = {
                "solid",
                "shaky",
                "untouched",
                "previously_verified",
            }
            num_pillars = len(core_concepts)
            raw_verdicts: list[object] = (
                parsed.get("pillar_verdicts", [])
                if isinstance(parsed.get("pillar_verdicts"), list)
                else []
            )
            pillar_verdicts_map: dict[int, PillarVerdict] = {}

            for item in raw_verdicts:
                if not isinstance(item, dict):
                    continue
                item_dict = cast(dict[str, Any], item)
                try:
                    idx_val = item_dict.get("pillar_index")
                    if idx_val is None:
                        continue
                    p_idx = int(str(idx_val))
                    if not (0 <= p_idx < num_pillars):
                        continue
                    raw_status = str(item_dict.get("status", "untouched")).strip().lower()
                    status_literal: PillarStateValue = (
                        raw_status if raw_status in valid_statuses else "untouched"  # type: ignore[assignment]
                    )
                    if p_idx in prior_set and status_literal == "untouched":
                        status_literal = "previously_verified"

                    name = str(item_dict.get("pillar_name", "")).strip() or core_concepts[p_idx]
                    raw_quote = item_dict.get("evidence_quote")
                    quote = (
                        raw_quote.strip()
                        if isinstance(raw_quote, str) and raw_quote.strip()
                        else None
                    )
                    gap_note = (
                        str(item_dict.get("gap_note", "")).strip()
                        or "Evaluated against teaching transcript."
                    )
                    pillar_verdicts_map[p_idx] = PillarVerdict(
                        pillar_index=p_idx,
                        pillar_name=name,
                        status=status_literal,
                        evidence_quote=quote,
                        gap_note=gap_note,
                    )
                except (ValueError, TypeError):
                    continue

            pillar_verdicts: list[PillarVerdict] = []
            for i, concept in enumerate(core_concepts):
                if i in pillar_verdicts_map:
                    pillar_verdicts.append(pillar_verdicts_map[i])
                elif i in prior_set:
                    pillar_verdicts.append(
                        PillarVerdict(
                            pillar_index=i,
                            pillar_name=concept,
                            status="previously_verified",
                            evidence_quote=None,
                            gap_note="Verified in an earlier teaching session.",
                        )
                    )
                else:
                    pillar_verdicts.append(
                        PillarVerdict(
                            pillar_index=i,
                            pillar_name=concept,
                            status="untouched",
                            evidence_quote=None,
                            gap_note="Not yet covered in this session.",
                        )
                    )

            raw_misconception = parsed.get("misconception_caught")
            misconception_caught = (
                raw_misconception.strip()
                if isinstance(raw_misconception, str) and raw_misconception.strip()
                else None
            )
            unresolved_jargon = [
                str(j).strip().lower()
                for j in parsed.get("unresolved_jargon", [])
                if str(j).strip()
            ]
            stress_test_passed = bool(parsed.get("stress_test_passed", False))
            debrief_summary = (
                str(parsed.get("debrief_summary", "")).strip()
                or "Verification completed against the Ground-Truth Rubric."
            )

            allowed_prior_ids = {
                str(n.get("id")) for n in (matched_prior_nodes or []) if n.get("id")
            }
            raw_ref_ids = parsed.get("referenced_prior_node_ids", [])
            referenced_prior_node_ids: list[str] = []
            if isinstance(raw_ref_ids, list):
                for rid in cast(list[object], raw_ref_ids):
                    rid_str = str(rid).strip()
                    if rid_str in allowed_prior_ids and rid_str not in referenced_prior_node_ids:
                        referenced_prior_node_ids.append(rid_str)

            return JudgeEvaluationPayload(
                pillar_verdicts=pillar_verdicts,
                misconception_caught=misconception_caught,
                unresolved_jargon=unresolved_jargon,
                stress_test_passed=stress_test_passed,
                debrief_summary=debrief_summary,
                referenced_prior_node_ids=referenced_prior_node_ids,
            )
        except Exception as err:
            logger.error(
                "Invalid Judge evaluation schema returned by Groq AI: %s; error: %s",
                parsed,
                err,
            )
            raise GroqServiceError(
                "Groq AI returned an invalid response format. Please retry.",
                status_code=502,
            ) from err

    async def select_relevant_prior_nodes(
        self,
        *,
        new_title: str,
        new_domain: str,
        new_context: str,
        catalog_nodes: list[dict[str, Any]],
        max_results: int = 2,
    ) -> list[dict[str, Any]]:
        """Select 0 to max_results genuinely related prior nodes using fast director model."""
        if not catalog_nodes:
            return []

        prompt = build_catalog_selector_prompt(
            new_title=new_title,
            new_domain=new_domain,
            new_context=new_context,
            catalog_nodes=catalog_nodes,
            max_results=max_results,
        )
        parsed = await self.complete_json(
            system_prompt=CATALOG_SELECTOR_SYSTEM_PROMPT,
            user_prompt=prompt,
            temperature=0.1,
            model=self.director_model,
        )

        raw_ids = parsed.get("selected_node_ids", [])
        if not isinstance(raw_ids, list):
            return []

        catalog_by_id = {str(n.get("id")): n for n in catalog_nodes if n.get("id")}
        selected: list[dict[str, Any]] = []
        seen: set[str] = set()
        for item in cast(list[object], raw_ids):
            nid = str(item).strip()
            if nid in catalog_by_id and nid not in seen:
                seen.add(nid)
                selected.append(catalog_by_id[nid])
                if len(selected) >= max_results:
                    break
        return selected

    async def synthesize_graph_connections(
        self,
        new_concept_title: str,
        new_concept_domain: str,
        debrief_summary: str,
        verified_points: list[str],
        candidate_past_nodes: list[dict[str, Any]],
    ) -> GraphSynthesisPayload:
        """Synthesize node summary and semantic edges between new concept and candidate past nodes."""
        user_prompt = build_graph_synthesis_prompt(
            new_concept_title=new_concept_title,
            new_concept_domain=new_concept_domain,
            debrief_summary=debrief_summary,
            verified_points=verified_points,
            candidate_past_nodes=candidate_past_nodes,
        )

        parsed = await self.complete_json(
            system_prompt=GRAPH_SYNTHESIS_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.2,
        )

        try:
            node_summary = str(parsed.get("node_summary", "")).strip()
            if not node_summary:
                node_summary = (
                    debrief_summary.strip() or f"{new_concept_title} core mechanisms grounded."
                )

            raw_edges: list[object] = cast(list[object], parsed.get("edges", []))
            valid_relations = {
                "prerequisite_for",
                "causal_mechanism",
                "analogous_structure",
                "contrasts_with",
                "extends",
            }

            candidate_id_set = {str(c.get("id")) for c in candidate_past_nodes}
            edges: list[ConceptEdgeDraft] = []

            for edge_any in raw_edges:
                if not isinstance(edge_any, dict):
                    continue
                edge_dict = cast(dict[str, Any], edge_any)
                target_id = str(edge_dict.get("target_node_id", "")).strip()
                if candidate_id_set and target_id not in candidate_id_set:
                    continue
                rel_type = str(edge_dict.get("relation_type", "extends")).strip().lower()
                if rel_type not in valid_relations:
                    rel_type = "extends"
                explanation = str(edge_dict.get("explanation", "")).strip()
                if not explanation:
                    explanation = (
                        f"Semantic connection between {new_concept_title} and related concept."
                    )
                try:
                    raw_w = edge_dict.get("weight", 0.75)
                    weight = max(0.1, min(1.0, float(cast(float, raw_w))))
                except (ValueError, TypeError):
                    weight = 0.75

                edges.append(
                    ConceptEdgeDraft(
                        target_node_id=target_id,
                        relation_type=rel_type,
                        explanation=explanation,
                        weight=weight,
                    )
                )

            return GraphSynthesisPayload(
                node_summary=node_summary,
                edges=edges,
            )
        except Exception as err:
            logger.error(
                "Invalid Graph synthesis schema returned by Groq AI: %s; error: %s",
                parsed,
                err,
            )
            raise GroqServiceError(
                "Groq AI returned an invalid response format. Please retry.",
                status_code=502,
            ) from err

    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str = "audio.webm",
        content_type: str = "audio/webm",
    ) -> str:
        """Transcribe audio turn using Groq Whisper (whisper-large-v3-turbo)."""
        if not self.api_key or not self.api_key.strip():
            logger.warning("APP_GROQ_API_KEY is not configured.")
            raise GroqServiceError(
                "Groq AI service is not configured. Please set APP_GROQ_API_KEY in the backend environment.",
                status_code=503,
            )

        url = f"{self.base_url}/audio/transcriptions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }
        files = {
            "file": (filename, audio_bytes, content_type),
        }
        data = {
            "model": self.stt_model,
            "response_format": "json",
        }

        try:
            response = await self._post_with_retry(url, headers=headers, files=files, data=data)
            result = response.json()
            return str(result.get("text", "")).strip()
        except httpx.TimeoutException as err:
            logger.error("Groq AI audio request timed out: %s", err)
            raise GroqServiceError(
                "Groq AI request timed out. Please try again.",
                status_code=503,
            ) from err
        except httpx.HTTPStatusError as err:
            self._raise_for_http_status_error(err, context="audio")
        except httpx.RequestError as err:
            logger.error("Groq AI audio request error: %s", err)
            raise GroqServiceError(
                "Unable to reach Groq AI service. Please check network connectivity.",
                status_code=503,
            ) from err


__all__ = [
    "ComprehensionStage",
    "ConceptEdgeDraft",
    "DirectorTurnPayload",
    "GraphSynthesisPayload",
    "GroqClient",
    "GroqServiceError",
    "JudgeEvaluationPayload",
    "PillarVerdict",
    "RubricPayload",
    "StudentTurnPayload",
]
