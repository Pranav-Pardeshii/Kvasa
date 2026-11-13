# Task Contract: Remove Hardcoded AI Fallbacks, Enforce Fail-Fast HTTP 503 on Groq Errors & Standardize `APP_GROQ_API_KEY`

## Goal
1. **Remove all fake/hardcoded AI fallbacks** (`extract_fallback_rubric`, `generate_fallback_student_turn`, `evaluate_fallback_session`, and simulated audio transcription). Kvasa is an AI-native platform; returning fabricated student dialogue or fake judge scores when the LLM is unreachable misleads users and violates `docs/PRD.md` §13.
2. **Fail fast with HTTP 503 (`application/problem+json`)**: When `APP_GROQ_API_KEY` is missing or Groq returns an upstream error/timeout, raise a typed `GroqServiceError` that translates to HTTP `503 Service Unavailable` with a clear, actionable message—without persisting partial/corrupted turns in the database.
3. **Standardize on `APP_GROQ_API_KEY`**: Enforce a single canonical env var name (`APP_GROQ_API_KEY`) across `config.py`, `.env.example`, `README.md`, and `docs/DECISIONS.md`.
4. **Test via HTTP Transport Mocking (`docs/TESTING.md` §11.3)**: Move deterministic test responses into `backend/tests/` via `httpx.MockTransport` fixtures so production code contains zero fake fallback logic while automated tests remain 100% deterministic and offline-capable.
5. **Fix UI Duplicate Button**: Remove the duplicate squished `"Evaluate Session"` button inside the left-column `StudentBrainMeter` card so only the primary Studio Header action button triggers evaluation.

## Acceptance Checks
- **Zero Fake Fallbacks in Production Code:**
  - `backend/app/infrastructure/integrations/ai/` contains only real Groq API calls and Pydantic payload schemas (`RubricPayload`, `StudentTurnPayload`, `JudgeEvaluationPayload`).
  - Calling `extract_rubric`, `generate_student_turn`, `evaluate_session`, or `transcribe_audio` without a valid `APP_GROQ_API_KEY` or when Groq fails raises `GroqServiceError` -> HTTP `503 Service Unavailable` (`code: "service_unavailable"` in RFC 9457 Problem Details).
- **Single Canonical Env Variable (`APP_GROQ_API_KEY`):**
  - `.env.example`, `README.md`, and `docs/DECISIONS.md` all consistently document `APP_GROQ_API_KEY`.
  - `.env` (if present locally) uses `APP_GROQ_API_KEY`.
- **Resilient Live LLM Parsing & Prompt Guardrails:**
  - `GroqClient.complete_json` strips optional markdown code fences before `json.loads()` and logs upstream HTTP/parsing errors clearly via `logger.error` / `logger.warning`.
  - `STUDENT_SYSTEM_PROMPT` includes a strict low-effort/greeting guard so if a user sends `"hi"` or a 1-word message, the Student AI stays in `"confused"` and asks them to explain the concept.
- **Deterministic Mock Transport in Tests:**
  - `backend/tests/` uses `httpx.MockTransport` (or dependency-injected `GroqClient` with mock transport) to test rubric extraction, student turns, voice transcription, and judge evaluation, PLUS explicit tests verifying HTTP `503` when `APP_GROQ_API_KEY` is missing or Groq fails.

## Files Allowed to Change
- `.env.example`
- `README.md`
- `docs/DECISIONS.md`
- `docs/PROGRESS.md`
- `backend/app/core/config.py`
- `backend/app/infrastructure/integrations/ai/groq_client.py`
- `backend/app/infrastructure/integrations/ai/prompts.py`
- `backend/app/infrastructure/integrations/ai/rubric_fallback.py`
- `backend/app/modules/sources/service.py`
- `backend/app/modules/sessions/service.py`
- `backend/tests/conftest.py`
- `backend/tests/test_env_example.py`
- `backend/tests/unit/test_integrations.py`
- `backend/tests/unit/test_student_ai.py`
- `backend/tests/unit/test_judge_ai.py`
- `backend/tests/integration/test_sources_api.py`
- `backend/tests/integration/test_sessions_api.py`
- `frontend/src/features/sessions/components/student-brain-meter.tsx`
- `frontend/src/features/sessions/components/sessions.test.tsx`

## Files Forbidden to Change
- `backend/app/infrastructure/auth/supabase.py`
- `backend/app/core/exceptions.py`
- `backend/app/core/middleware.py`
- `backend/migrations/**`
- `scripts/check.py`

## Out of Scope
- Slice 4 Knowledge Graph (`concept_nodes`, `concept_edges`, `pgvector`).

## Verify With
- `python scripts/check.py` (all 8 steps passing with 0 skipped tests)