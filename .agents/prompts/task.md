# Task Contract

## Goal

Execute Slice 2 for Kvasa: implement the `sessions` module (`FR-004`, `FR-005`, `FR-006`, `FR-010`) featuring the epistemically isolated Student AI (`llama-3.3-70b-versatile`), real-time Jargon Detector & Socratic questioning, Groq Whisper (`whisper-large-v3-turbo`) voice audio transcription turns, and the frontend Cognitive Studio Teaching Studio UI.

## Acceptance checks

1. Migration `0004_teaching_sessions_and_turns.py` (`down_revision = '0003_sources_and_rubrics'`) creates `teaching_sessions` and `session_turns` with `ON DELETE CASCADE` and proper ownership/session indexes.
2. `POST /api/v1/sessions` creates a new `TeachingSession` for a curated or caller-owned source and seeds the Student AI's opening naive greeting turn (`AC-004`, `AC-010`).
3. `POST /api/v1/sessions/{session_id}/turns` submits a user text explanation turn, invokes the Student AI without holding a DB transaction open during LLM inference, records `flagged_jargon` and updated `comprehension_stage`, and returns the turn pair (`AC-004`, `AC-005`).
4. Epistemic isolation is strictly enforced and verified by an automated test proving that `source.content_markdown`, `rubric.core_concepts`, `rubric.causal_claims`, and `rubric.common_misconceptions` are NEVER included in the prompt sent to the Student AI (`AC-003`, `AC-004`).
5. `POST /api/v1/sessions/{session_id}/voice-turns` accepts `multipart/form-data` audio uploads, transcribes audio via `GroqClient.transcribe_audio` (`whisper-large-v3-turbo` with deterministic offline fallback when `groq_api_key` is unset), and processes the transcribed text as a teaching turn (`AC-006`).
6. Cross-user access to `GET /api/v1/sessions`, `GET /api/v1/sessions/{session_id}`, `POST /api/v1/sessions/{session_id}/turns`, or `POST /api/v1/sessions/{session_id}/voice-turns` returns HTTP 404 (`AC-010`).
7. The React frontend implements the Cognitive Studio Teaching Studio view (accessible directly from "Teach This Concept" in `SourcesPage`), featuring the dialogue arena, inline Coral (`#F43F5E`) flagged jargon chips, live Student Brain Meter (`comprehension_stage`), and voice recording / text input controls, with passing Vitest tests.
8. `python scripts/check.py` passes with 0 failures and 0 skipped tests.

## Files allowed to change

- `.agents/prompts/task.md`
- `backend/app/api/v1/router.py`
- `backend/app/infrastructure/database/model_registry.py`
- `backend/app/infrastructure/integrations/ai/**`
- `backend/app/modules/sources/public.py`
- `backend/app/modules/sources/repository.py`
- `backend/app/modules/sources/service.py`
- `backend/app/modules/sessions/**`
- `backend/migrations/versions/0004_teaching_sessions_and_turns.py`
- `backend/tests/**`
- `frontend/src/styles.css`
- `frontend/src/app/router.tsx`
- `frontend/src/features/sources/**`
- `frontend/src/features/sessions/**`
- `docs/PROGRESS.md`

## Files forbidden

- `backend/migrations/versions/0001_initial.py`
- `backend/migrations/versions/0002_projects.py`
- `backend/migrations/versions/0003_sources_and_rubrics.py`
- `docs/DESIGN.md`
- `docs/ARCHITECTURE.md`
- `docs/API.md`
- `docs/DATABASE.md`
- `docs/TESTING.md`

## Out of scope

- Post-session Judge Agent scoring, XP/Level calculation, and `pgvector` Knowledge Graph synthesis (scheduled for Slices 3 & 4).
- Adding new external packages unless `python-multipart` is required by FastAPI for `UploadFile` (`multipart/form-data`).

## Verify with

- `python scripts/check.py`