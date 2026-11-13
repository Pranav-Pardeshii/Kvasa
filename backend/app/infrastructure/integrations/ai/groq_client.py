import json
import logging
from typing import Any, cast

import httpx

from app.infrastructure.integrations.ai.prompts import (
    JUDGE_SYSTEM_PROMPT,
    RUBRIC_SYSTEM_PROMPT,
    STUDENT_SYSTEM_PROMPT,
    build_judge_evaluation_prompt,
    build_rubric_user_prompt,
    build_student_turn_prompt,
)
from app.infrastructure.integrations.ai.rubric_fallback import (
    ComprehensionStage,
    JudgeEvaluationPayload,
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
                raw_text = data["choices"][0]["message"]["content"]
                return self._parse_json_object(raw_text)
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
        """Extract a structured Ground-Truth Rubric using Groq LLM."""
        user_prompt = build_rubric_user_prompt(title, content_markdown)
        parsed = await self.complete_json(
            system_prompt=RUBRIC_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.2,
        )

        try:
            return RubricPayload(
                core_concepts=list(parsed.get("core_concepts", [])) or [title],
                causal_claims=list(parsed.get("causal_claims", [])),
                target_jargon=list(parsed.get("target_jargon", [])),
                common_misconceptions=list(parsed.get("common_misconceptions", [])),
            )
        except Exception as err:
            logger.error(
                "Invalid Rubric schema returned by Groq AI: %s; error: %s",
                parsed,
                err,
            )
            raise GroqServiceError(
                "Groq AI returned an invalid response format. Please retry.",
                status_code=502,
            ) from err

    async def generate_student_turn(
        self,
        source_title: str,
        domain: str,
        target_jargon: list[str],
        history: list[dict[str, str]],
        latest_user_explanation: str,
    ) -> StudentTurnPayload:
        """Generate epistemically isolated Student AI dialogue turn."""
        user_prompt = build_student_turn_prompt(
            source_title=source_title,
            domain=domain,
            target_jargon=target_jargon,
            history=history,
            latest_user_explanation=latest_user_explanation,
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
    "GroqClient",
    "GroqServiceError",
    "JudgeEvaluationPayload",
    "RubricPayload",
    "StudentTurnPayload",
]
