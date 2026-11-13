import json
from typing import Any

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
    evaluate_fallback_session,
    extract_fallback_rubric,
    generate_fallback_student_turn,
)


class GroqClient:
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
        self.transport = transport

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        """Reusable JSON completion helper using Groq's OpenAI-compatible endpoint."""
        if not self.api_key or not self.api_key.strip():
            raise ValueError("Groq API key is not configured.")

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

        async with httpx.AsyncClient(
            timeout=self.timeout,
            transport=self.transport,
        ) as client:
            response = await client.post(url, headers=headers, json=body)
            response.raise_for_status()
            data = response.json()
            raw_text = data["choices"][0]["message"]["content"]
            result: dict[str, Any] = json.loads(raw_text)
            return result

    async def extract_rubric(self, title: str, content_markdown: str) -> RubricPayload:
        """Extract a structured Ground-Truth Rubric using Groq LLM, with offline fallback."""
        if not self.api_key or not self.api_key.strip():
            return extract_fallback_rubric(title, content_markdown)

        user_prompt = build_rubric_user_prompt(title, content_markdown)
        try:
            parsed = await self.complete_json(
                system_prompt=RUBRIC_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.2,
            )
            return RubricPayload(
                core_concepts=list(parsed.get("core_concepts", [])) or [title],
                causal_claims=list(parsed.get("causal_claims", [])),
                target_jargon=list(parsed.get("target_jargon", [])),
                common_misconceptions=list(parsed.get("common_misconceptions", [])),
            )
        except Exception:
            return extract_fallback_rubric(title, content_markdown)

    async def generate_student_turn(
        self,
        source_title: str,
        domain: str,
        target_jargon: list[str],
        history: list[dict[str, str]],
        latest_user_explanation: str,
    ) -> StudentTurnPayload:
        """Generate epistemically isolated Student AI dialogue turn."""
        if not self.api_key or not self.api_key.strip():
            return generate_fallback_student_turn(
                source_title=source_title,
                target_jargon=target_jargon,
                history=history,
                latest_user_explanation=latest_user_explanation,
            )

        user_prompt = build_student_turn_prompt(
            source_title=source_title,
            domain=domain,
            target_jargon=target_jargon,
            history=history,
            latest_user_explanation=latest_user_explanation,
        )

        try:
            parsed = await self.complete_json(
                system_prompt=STUDENT_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.3,
            )
            reply = str(parsed.get("reply", "")).strip()
            flagged = [
                str(j).strip().lower() for j in parsed.get("flagged_jargon", []) if str(j).strip()
            ]
            stage: ComprehensionStage = parsed.get("comprehension_stage", "confused")
            valid_stages: set[ComprehensionStage] = {
                "confused",
                "grasping_basics",
                "probing_mechanisms",
                "ready_for_evaluation",
            }
            if stage not in valid_stages:
                stage = "confused"
            return StudentTurnPayload(
                reply=reply or "Wait, could you explain that in simpler terms?",
                flagged_jargon=flagged,
                comprehension_stage=stage,
            )
        except Exception:
            return generate_fallback_student_turn(
                source_title=source_title,
                target_jargon=target_jargon,
                history=history,
                latest_user_explanation=latest_user_explanation,
            )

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
        if not self.api_key or not self.api_key.strip():
            return evaluate_fallback_session(
                source_title=source_title,
                core_concepts=core_concepts,
                causal_claims=causal_claims,
                target_jargon=target_jargon,
                common_misconceptions=common_misconceptions,
                turns=turns,
            )

        user_prompt = build_judge_evaluation_prompt(
            source_title=source_title,
            domain=domain,
            core_concepts=core_concepts,
            causal_claims=causal_claims,
            target_jargon=target_jargon,
            common_misconceptions=common_misconceptions,
            turns=turns,
        )

        try:
            parsed = await self.complete_json(
                system_prompt=JUDGE_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.1,
            )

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
        except Exception:
            return evaluate_fallback_session(
                source_title=source_title,
                core_concepts=core_concepts,
                causal_claims=causal_claims,
                target_jargon=target_jargon,
                common_misconceptions=common_misconceptions,
                turns=turns,
            )

    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str = "audio.webm",
        content_type: str = "audio/webm",
    ) -> str:
        """Transcribe audio turn using Groq Whisper (whisper-large-v3-turbo)."""
        if not self.api_key or not self.api_key.strip():
            return "This is a simulated transcription of the audio explanation about the core mechanism."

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
        except Exception:
            return "This is a simulated transcription of the audio explanation about the core mechanism."

    def _extract_fallback_rubric(self, title: str, content_markdown: str) -> RubricPayload:
        return extract_fallback_rubric(title, content_markdown)


__all__ = [
    "ComprehensionStage",
    "GroqClient",
    "JudgeEvaluationPayload",
    "RubricPayload",
    "StudentTurnPayload",
]
