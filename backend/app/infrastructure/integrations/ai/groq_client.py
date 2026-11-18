import json
import logging
from typing import Any, Literal, cast

import httpx

from app.infrastructure.integrations.ai.prompts import (
    GRAPH_SYNTHESIS_SYSTEM_PROMPT,
    JUDGE_SYSTEM_PROMPT,
    PILLAR_PROGRESS_SYSTEM_PROMPT,
    RUBRIC_SYSTEM_PROMPT,
    STUDENT_SYSTEM_PROMPT,
    build_graph_synthesis_prompt,
    build_judge_evaluation_prompt,
    build_pillar_progress_prompt,
    build_rubric_user_prompt,
    build_student_turn_prompt,
)
from app.infrastructure.integrations.ai.rubric_fallback import (
    ComprehensionStage,
    ConceptEdgeDraft,
    GraphSynthesisPayload,
    JudgeEvaluationPayload,
    PillarVerdict,
    RubricPayload,
    StudentTurnPayload,
)

logger = logging.getLogger(__name__)


class GroqServiceError(Exception):
    def __init__(self, message: str, status_code: int = 503) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class GroqClient:
    _default_transport: httpx.AsyncBaseTransport | None = None

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "llama-3.3-70b-versatile",
        stt_model: str = "whisper-large-v3-turbo",
        base_url: str = "https://api.groq.com/openai/v1",
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.stt_model = stt_model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.transport = transport if transport is not None else self._default_transport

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
    ) -> dict[str, Any]:
        """Reusable JSON completion helper using Groq's OpenAI-compatible endpoint."""
        if not self.api_key or not self.api_key.strip():
            logger.warning("APP_GROQ_API_KEY is not configured.")
            raise GroqServiceError(
                "Groq AI service is not configured. Please set APP_GROQ_API_KEY in the backend environment.",
                status_code=503,
            )

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": temperature,
        }

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                transport=self.transport,
            ) as client:
                response = await client.post(url, headers=headers, json=body)
                response.raise_for_status()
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
            logger.error(
                "Groq AI HTTP error %s: %s",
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
        except httpx.RequestError as err:
            logger.error("Groq AI request error: %s", err)
            raise GroqServiceError(
                "Unable to reach Groq AI service. Please check network connectivity.",
                status_code=503,
            ) from err

    async def extract_rubric(self, title: str, content_markdown: str) -> RubricPayload:
        """Extract Feynman Rubric from source article using Groq LLM."""
        user_prompt = build_rubric_user_prompt(title, content_markdown)
        parsed = await self.complete_json(
            system_prompt=RUBRIC_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.1,
        )

        try:
            concepts = [str(c).strip() for c in parsed.get("core_concepts", []) if str(c).strip()]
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

            return RubricPayload(
                core_concepts=concepts,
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

    async def generate_student_turn(
        self,
        source_title: str,
        domain: str,
        target_jargon: list[str],
        history: list[dict[str, str]],
        latest_user_explanation: str,
        prior_mastered_concepts: list[str] | None = None,
        input_mode: str = "text",
        resumed_mastered_pillars: list[str] | None = None,
    ) -> StudentTurnPayload:
        """Generate epistemically isolated Student AI dialogue turn."""
        user_prompt = build_student_turn_prompt(
            source_title=source_title,
            domain=domain,
            target_jargon=target_jargon,
            history=history,
            latest_user_explanation=latest_user_explanation,
            prior_mastered_concepts=prior_mastered_concepts,
            input_mode=input_mode,
            resumed_mastered_pillars=resumed_mastered_pillars,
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
            stage: ComprehensionStage = raw_stage if raw_stage in valid_stages else "confused"

            # Sanity clamp: if the latest user explanation has fewer than 6 words,
            # never allow comprehension_stage to advance to probing_mechanisms or ready_for_evaluation
            word_count = len(latest_user_explanation.strip().split())
            if word_count < 6 and stage in ("probing_mechanisms", "ready_for_evaluation"):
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

    async def check_pillar_progress(
        self,
        core_concepts: list[str],
        transcript: list[dict[str, Any]],
    ) -> list[int]:
        """Silently check which core concept pillars have been covered in transcript."""
        if not core_concepts:
            return []
        prompt = build_pillar_progress_prompt(core_concepts, transcript)
        try:
            parsed = await self.complete_json(
                system_prompt=PILLAR_PROGRESS_SYSTEM_PROMPT,
                user_prompt=prompt,
                temperature=0.1,
            )
            raw_indices: list[object] = (
                parsed.get("covered_indices", [])
                if isinstance(parsed.get("covered_indices"), list)
                else []
            )
            valid_indices: list[int] = []
            num_pillars = len(core_concepts)
            for item in raw_indices:
                try:
                    idx = int(str(item))
                    if 0 <= idx < num_pillars and idx not in valid_indices:
                        valid_indices.append(idx)
                except (ValueError, TypeError):
                    continue
            valid_indices.sort()
            return valid_indices
        except Exception as err:
            logger.warning("Silent pillar progress check failed: %s", err)
            return []

    async def evaluate_session(
        self,
        source_title: str,
        domain: str,
        core_concepts: list[str],
        causal_claims: list[str],
        target_jargon: list[str],
        common_misconceptions: list[str],
        turns: list[dict[str, Any]],
    ) -> JudgeEvaluationPayload:
        """Evaluate a teaching session against the hidden Ground-Truth Rubric using Groq LLM."""
        user_prompt = build_judge_evaluation_prompt(
            source_title=source_title,
            domain=domain,
            core_concepts=core_concepts,
            causal_claims=causal_claims,
            target_jargon=target_jargon,
            common_misconceptions=common_misconceptions,
            turns=turns,
        )

        parsed = await self.complete_json(
            system_prompt=JUDGE_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.1,
        )

        try:

            def clamp(val: Any) -> int:
                try:
                    return max(0, min(100, int(val)))
                except (ValueError, TypeError):
                    return 0

            accuracy = clamp(parsed.get("accuracy_score", 0))
            clarity = clamp(parsed.get("clarity_score", 0))
            jargon_simplicity = clamp(parsed.get("jargon_simplicity_score", 0))
            completeness = clamp(parsed.get("completeness_score", 0))
            overall = clamp(parsed.get("overall_score", 0))

            covered = [str(p).strip() for p in parsed.get("covered_points", []) if str(p).strip()]
            missed = [str(p).strip() for p in parsed.get("missed_points", []) if str(p).strip()]
            feedback = str(parsed.get("feedback_summary", "")).strip()

            # Parse and clamp pillar verdicts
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
                    raw_status = str(item_dict.get("status", "missed")).strip().lower()
                    status_literal: Literal["mastered", "partial", "missed"]
                    if raw_status in ("mastered", "partial", "missed"):
                        status_literal = raw_status
                    else:
                        status_literal = "missed"
                    name = str(item_dict.get("pillar_name", "")).strip() or core_concepts[p_idx]
                    reason = (
                        str(item_dict.get("reason", "")).strip() or "Evaluated against transcript."
                    )
                    pillar_verdicts_map[p_idx] = PillarVerdict(
                        pillar_index=p_idx,
                        pillar_name=name,
                        status=status_literal,
                        reason=reason,
                    )
                except (ValueError, TypeError):
                    continue

            pillar_verdicts: list[PillarVerdict] = []
            for i, concept in enumerate(core_concepts):
                if i in pillar_verdicts_map:
                    pillar_verdicts.append(pillar_verdicts_map[i])
                else:
                    default_status: Literal["mastered", "partial", "missed"] = "missed"
                    if not raw_verdicts and overall >= 70:
                        default_status = "mastered"
                    elif not raw_verdicts and overall >= 50:
                        default_status = "partial"
                    pillar_verdicts.append(
                        PillarVerdict(
                            pillar_index=i,
                            pillar_name=concept,
                            status=default_status,
                            reason="Evaluated from session dialogue.",
                        )
                    )

            return JudgeEvaluationPayload(
                accuracy_score=accuracy,
                clarity_score=clarity,
                jargon_simplicity_score=jargon_simplicity,
                completeness_score=completeness,
                overall_score=overall,
                covered_points=covered,
                missed_points=missed,
                feedback_summary=feedback
                or "Evaluation completed against the Ground-Truth Rubric.",
                pillar_verdicts=pillar_verdicts,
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

    async def synthesize_graph_connections(
        self,
        new_concept_title: str,
        new_concept_domain: str,
        feedback_summary: str,
        covered_points: list[str],
        candidate_past_nodes: list[dict[str, Any]],
    ) -> GraphSynthesisPayload:
        """Synthesize node summary and semantic edges between new concept and candidate past nodes."""
        user_prompt = build_graph_synthesis_prompt(
            new_concept_title=new_concept_title,
            new_concept_domain=new_concept_domain,
            feedback_summary=feedback_summary,
            covered_points=covered_points,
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
                    feedback_summary.strip() or f"{new_concept_title} core mechanisms mastered."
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
            async with httpx.AsyncClient(
                timeout=self.timeout,
                transport=self.transport,
            ) as client:
                response = await client.post(url, headers=headers, files=files, data=data)
                response.raise_for_status()
                result = response.json()
                return str(result.get("text", "")).strip()
        except httpx.TimeoutException as err:
            logger.error("Groq AI audio request timed out: %s", err)
            raise GroqServiceError(
                "Groq AI request timed out. Please try again.",
                status_code=503,
            ) from err
        except httpx.HTTPStatusError as err:
            logger.error(
                "Groq AI audio HTTP error %s: %s",
                err.response.status_code,
                err.response.text,
            )
            raise GroqServiceError(
                "Groq AI service returned an upstream error. Please try again shortly.",
                status_code=503,
            ) from err
        except httpx.RequestError as err:
            logger.error("Groq AI audio request error: %s", err)
            raise GroqServiceError(
                "Unable to reach Groq AI service. Please check network connectivity.",
                status_code=503,
            ) from err


__all__ = [
    "ComprehensionStage",
    "ConceptEdgeDraft",
    "GraphSynthesisPayload",
    "GroqClient",
    "GroqServiceError",
    "JudgeEvaluationPayload",
    "RubricPayload",
    "StudentTurnPayload",
]
