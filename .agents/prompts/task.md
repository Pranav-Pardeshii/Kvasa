# Task Contract: Phase 6 — Obsidian + Feynman Epistemic Refactor

## Goal

Refactor Kvasa from a percentage/XP-scored platform into an honest **Obsidian + Feynman Cognitive Studio**:

1. **Eliminate all percentage scores (`0–100`) and gamified XP/Level/Streak mechanics** across database, API, prompts, and UI.
2. **Replace percentage grading with Evidence-Based Epistemic Verification**: per-mechanism verdicts (`solid`, `shaky`, `untouched`, `previously_verified` with transcript evidence) plus 3 binary epistemic gates (`misconception_caught`, `unresolved_jargon`, `stress_test_passed`).
3. **Introduce an honest 4-tier Knowledge Graph node lifecycle**: `misaligned` → `forming` → `grounded` → `synthesized` (with segmented pillar rings and connection-scaled node radii instead of `%` badges).
4. **Replace parallel blind Student AI + `check_pillar_progress` with a sequential Silent Director (`llama-3.1-8b-instant`) → Student AI (`llama-3.3-70b-versatile`) pipeline**, enforcing dynamic question budgets, stress-test verification, 2-turn stall escape hatches, and non-spoiler `topic_hooks`.
5. **Add a zero-spoiler Pre-Flight Checkpoint** inside Teaching Studio so users can close missing gaps in the *same session* via `POST /api/v1/sessions/{session_id}/nudge`, or lock the session to reveal the full Epistemic Debrief.
6. **Replace fake 64-dim SHA-256 feature hashing and `LIMIT 5` recency queries** with a fast `llama-3.1-8b-instant` semantic catalog selector over `grounded`/`synthesized` node summaries (returning `[]` when no genuine connection exists), and expand curated seed data with interrelated clusters.
7. **Fix existing bugs**: resumed-session Judge grading penalizing previously verified pillars, 4-way mastery split-brain, `StudentBrainMeter` `||` premature-ready bug, and `get_node_detail` omitting pillar arrays.

## Explicit User Authorizations (Overrides `AGENTS.md` Stop-Gates)

The project owner has explicitly approved the following for this task:

- Writing Alembic migration `0008_epistemic_verification.py` (with `down_revision = "0007_pillar_mastery"`).
- Breaking/updating public API contracts under `/api/v1/sources`, `/api/v1/sessions`, and `/api/v1/graph`, and regenerating `frontend/openapi/openapi.json`.
- Recording `ADR-016` in `docs/DECISIONS.md` superseding percentage/XP scoring and fake SHA-256 embeddings from `ADR-014` and `ADR-015`.
- Replacing obsolete percentage/XP/SHA-256 unit and integration tests with comprehensive tests for the new epistemic verification contracts (never weakening auth, tenant isolation, concurrency, or error-handling tests).
- **Zero new Python or npm dependencies are approved.** Use only packages already installed in `backend/pyproject.toml` and `frontend/package.json`.

---

## Authoritative Architecture & Data Contracts

### 1. Environment Configuration (`backend/app/core/config.py` & `.env.example`)

- Add `groq_director_model: str = "llama-3.1-8b-instant"` to `Settings`.
- Add `APP_GROQ_DIRECTOR_MODEL=llama-3.1-8b-instant` to `.env.example` (must pass `tests/test_env_example.py`).

### 2. Rubric & Curated Seed Data (`sources` module)

- **Database (`rubrics` table):** Add `topic_hooks: Mapped[list[Any]]` (`JSONB`, `nullable=False`, `server_default=text("'[]'::jsonb")`), aligned 1:1 by index with `core_concepts`.
  - Every `topic_hook` MUST be a neutral 2–5 word surface question area (e.g., `"preventing election ties"`, `"DNA cleavage trigger"`) containing **ZERO mechanism or answer leakage**.
- **`RUBRIC_SYSTEM_PROMPT`:** Allow `2 to 6` `core_concepts` based on article density (do not force 4). Require a matching `topic_hooks` array of the exact same length. Validate/align length in `GroqClient.extract_rubric()`.
- **Epistemic Isolation:** `core_concepts`, `causal_claims`, and `common_misconceptions` MUST NEVER be returned to the client during active sessions or passed into `generate_student_turn`. `topic_hooks` are ONLY exposed for unaddressed pillars inside the Pre-Flight Checkpoint / Director nudge—never the mechanisms themselves.
- **Curated Clusters (`curated_data.py`):**
  - Add `topic_hooks` (aligned 1:1 with `core_concepts`) to all 5 existing curated articles, and upgrade existing bare-noun `core_concepts` to clear falsifiable propositions.
  - Add **3 interrelated curated articles** (with deterministic UUIDs and full rubrics + `topic_hooks`) so users organically trigger real cross-concept questions and graph edges:
    1. `tech`: *Write-Ahead Logging (WAL) and Crash Durability* (bridges naturally to Raft)
    2. `tech`: *The CAP Theorem and Network Partitions* (bridges naturally to Raft & WAL)
    3. `psychology`: *Spaced Repetition and the Forgetting Curve* (bridges naturally to Illusion of Competence & Testing Effect)

### 3. Sequential Silent Director → Student AI Pipeline (`sessions` + `ai`)

Replace the parallel `asyncio.gather(student_task, progress_task)` in `SessionService.submit_turn()` with a **2-step sequential pipeline** (closing DB read transactions BEFORE external Groq calls):

#### Step 1: Silent Director (`GroqClient.analyze_turn_director`, model=`groq_director_model`)

Inputs: `core_concepts`, `topic_hooks`, `target_jargon`, `common_misconceptions`, `prior_verified_indices`, `existing_pillar_states`, `matched_prior_nodes`, `transcript_including_latest_turn`, `input_mode`, `user_turn_count`, `max_user_turns`.

Output (`DirectorTurnPayload`):

```json
{
  "pillar_states": {
    "0": "solid",
    "1": "shaky",
    "2": "untouched"
  },
  "flagged_jargon": ["quorum"],
  "suspected_misconception": null,
  "stress_test_passed": false,
  "stalled_on_pillar": false,
  "next_directive": "CALL_OUT_JARGON | PROBE_MECHANISM_GAP | ASK_COUNTERFACTUAL | ASK_CROSS_CONCEPT_ANALOGY | NUDGE_MISSING_SCOPE | PARK_STALLED_AND_MOVE_ON | WRAP_UP_FOR_VERIFICATION",
  "target_pillar_index": 1,
  "target_topic_hook": "preventing election ties",
  "referenced_prior_node_id": null
}
```

**Deterministic Python Guardrails in `SessionService` (DO NOT leave stopping logic solely to the LLM):**

- `max_user_turns = min(8, max(4, 2 * total_pillars))` (cognitive fatigue ceiling).
- **High-water pillar state merge:** `previously_verified` stays `previously_verified`; `solid` never silently regresses to `untouched` within a session.
- **Per-pillar micro-budget:** Track `pillar_probe_counts` in `teaching_session.pillar_states` JSONB. Never probe the same pillar more than **2 times**; if `probe_count >= 2` or `stalled_on_pillar == True`, override directive to `PARK_STALLED_AND_MOVE_ON` (or `WRAP_UP_FOR_VERIFICATION` if no other untouched pillars remain).
- **Minimum 1 stress-test:** Even if all N pillars are `solid` on Turn 1, if `not stress_test_passed` and `user_turn_count < max_user_turns`, force `next_directive = "ASK_COUNTERFACTUAL"` (or `"ASK_CROSS_CONCEPT_ANALOGY"` if `matched_prior_nodes` is non-empty and not yet asked in this session).
- **Cross-concept analogy cap:** Trigger `ASK_CROSS_CONCEPT_ANALOGY` **at most once per session**, and **ONLY** when `matched_prior_nodes` is non-empty and at least 1 pillar of the current topic is already `solid` or `shaky`.
- **Authoritative `ready_to_verify` flag:**
  - `all_solid = total_pillars > 0 and all(state in ("solid", "previously_verified") for all indices 0..N-1)`
  - `ready_to_verify = (all_solid and stress_test_passed) or (user_turn_count >= max_user_turns)`
  - If `ready_to_verify` is `True`, override `next_directive = "WRAP_UP_FOR_VERIFICATION"`.
  - If `ready_to_verify` is `False`, **forbid** `comprehension_stage = "ready_for_evaluation"` (clamp to `"probing_mechanisms"` or `"grasping_basics"`).
- **Missing hooks & tension for Pre-Flight Checkpoint:**
  - `missing_topic_hooks`: ordered list of `topic_hooks[i]` for every pillar `i` whose state is `"untouched"` or `"shaky"`.
  - `flagged_tension`: concise, spoiler-free warning if `suspected_misconception` or `flagged_jargon` is unresolved, else `None`.
  - `can_continue_in_session`: `user_turn_count < max_user_turns`.

#### Step 2: Epistemically Isolated Student AI (`GroqClient.generate_student_turn`, model=`groq_llm_model`)

- Still NEVER receives `content_markdown`, `core_concepts`, `causal_claims`, or `common_misconceptions`.
- Receives ONLY: `source_title`, `domain`, `target_jargon`, `history`, `latest_user_explanation`, `input_mode`, `resumed_verified_pillars`, `director_directive`, optional `target_topic_hook` (ONLY when directive is `NUDGE_MISSING_SCOPE`), and optional single `analogous_prior_node` (`{concept_name, summary}`, ONLY when directive is `ASK_CROSS_CONCEPT_ANALOGY`).
- Retains Anti-Repetition, Voice STT Tolerance, and Strict Anti-Lecturer ("never validate as factually correct, never supply missing facts") guardrails.

### 4. Pre-Flight Checkpoint & In-Session Nudge Endpoint

- Add `POST /api/v1/sessions/{session_id}/nudge` (protected by `CurrentPrincipal` + `enforce_ai_rate_limit`):
  - Validates session ownership (404 concealment), `status == "active"` (400 if not active), and `can_continue_in_session` (400 if at fatigue ceiling).
  - Selects the first unaddressed/shaky pillar's `topic_hook` (or unresolved tension), calls Student AI with `directive = "NUDGE_MISSING_SCOPE"` and that `topic_hook`, persists the new `"student"` turn, and returns `NudgeResponse` (`student_turn`, `ready_to_verify`, `missing_topic_hooks`, `flagged_tension`, `can_continue_in_session`).
- Frontend Pre-Flight Checkpoint behavior when user clicks **"Finish & Verify"**:
  - If `ready_to_verify === true` OR `!can_continue_in_session`: call `POST /api/v1/sessions/{id}/evaluate` immediately.
  - Otherwise: open the **Pre-Flight Checkpoint Modal** instantly (0 extra API calls) showing `X of N mechanisms solid`, neutral `missing_topic_hooks`, and any `flagged_tension`, with two actions:
    - **Keep Teaching (Primary)** → calls `POST /api/v1/sessions/{id}/nudge`, closes modal, appends the Student's targeted naive question to the live dialogue.
    - **End Session & Reveal Debrief (Secondary)** → calls `POST /api/v1/sessions/{id}/evaluate`, locks the session (`completed`), saves progress (`forming`/`misaligned`/`grounded`), and reveals the full Epistemic Debrief.

### 5. Zero-Percentage Judge Agent & Honest Node Lifecycle

#### Judge Contract (`GroqClient.evaluate_session`, model=`groq_llm_model`)

- Pass `prior_verified_indices` explicitly to `build_judge_evaluation_prompt`. Instruct the Judge NOT to penalize or mark `"untouched"` any pillar already verified in a prior session—grade only remaining pillars (and emit `"previously_verified"` for prior indices unless the user explicitly contradicted them in this session).
- Output (`JudgeEvaluationPayload`) — **ZERO integer percentage scores**:
  - `pillar_verdicts`: list of `{pillar_index: int, pillar_name: str, status: "solid" | "shaky" | "untouched" | "previously_verified", evidence_quote: str | None, gap_note: str}`
  - `misconception_caught`: `str | None` (exact false belief vs. reality if asserted and uncorrected; else `null`)
  - `unresolved_jargon`: `list[str]` (terms used as unexplained crutches in this session)
  - `stress_test_passed`: `bool` (whether the teacher coherently defended a counterfactual/edge-case or cross-concept probe)
  - `debrief_summary`: `str` (2–4 sentences of sharp, calm mentor synthesis)
  - `referenced_prior_node_ids`: `list[str]` (subset of `matched_prior_nodes` IDs that the teacher *actually* bridged coherently during the session)

#### Single Authoritative Node Status Function (`determine_node_status` in `knowledge_graph/domain.py`)

Used identically by `KnowledgeGraphService`, `SessionService`, and API responses (NO split-brain):

- Inputs: `verified_pillar_indices: list[int]`, `total_pillars: int`, `misconception_caught: str | None`, `unresolved_jargon: list[str]`, `stress_test_passed: bool`, `existing_status: str | None`, `has_synthesized_bridge: bool`.
- Rules:
  1. If `misconception_caught` is non-empty AND `existing_status not in ("grounded", "synthesized")`: return `"misaligned"`.
  2. If `existing_status == "synthesized"`: return `"synthesized"`.
  3. If `existing_status == "grounded"`: return `"synthesized"` if `has_synthesized_bridge` else `"grounded"`.
  4. All pillars verified (`total_pillars > 0 and len(verified_pillar_indices) >= total_pillars`) **AND** `not misconception_caught` **AND** `len(unresolved_jargon) == 0` **AND** `stress_test_passed`: return `"synthesized"` if `has_synthesized_bridge` else `"grounded"`.
  5. Otherwise: return `"forming"`.
- **Node Creation:** Every evaluated session upserts the `ConceptNode` immediately (`misaligned`, `forming`, `grounded`, or `synthesized`).
- **Semantic Edge Synthesis:** Runs ONLY when node status is `"grounded"` or `"synthesized"`.
- **Retroactive Synthesized Promotion:** When a user coherently bridges a `matched_prior_node` (confirmed in `referenced_prior_node_ids`) AND the current session reaches `"grounded"`/`"synthesized"`, promote that referenced prior `"grounded"` node to `"synthesized"` as well.

### 6. Real Concept Matching (Kill SHA-256 Fake Embeddings & `LIMIT 5` Recency)

- Delete `compute_semantic_embedding` and `cosine_similarity` from `backend/app/modules/knowledge_graph/domain.py`.
- Drop `embedding` and `mastery_score` columns from `concept_nodes`.
- Add `GroqClient.select_relevant_prior_nodes(new_title, new_domain, new_context, catalog_nodes)` using `groq_director_model` (`llama-3.1-8b-instant`):
  - Queries up to 150 of the user's `grounded` / `synthesized` nodes (`id`, `concept_name`, `domain`, `summary`).
  - Returns **0 to 2** genuinely related nodes (strict prompt rule: *"Return `[]` if no deep structural, causal, or analogous connection exists. NEVER force a weak connection."*).
  - Used in TWO places:
    1. **`create_session()`**: Runs once at session start (passing `source_title`, `domain`, and `topic_hooks` — still no full article spoiler for Student) and stores 0–2 `{id, concept_name, summary}` on `teaching_session.matched_prior_nodes`.
    2. **`record_session_evaluation()`**: Runs when a node reaches `grounded` / `synthesized` to pick up to 3 genuine candidate nodes for `synthesize_graph_connections()`.

### 7. Delete All XP / Level / Streak / Percentage Bloat (Obsidian + Feynman)

- **Database Migration `0008_epistemic_verification.py`:**
  - Drop `user_profiles` table entirely (remove `UserProfile` model and its entry in `model_registry.py`).
  - On `rubrics`: add `topic_hooks` JSONB (`server_default='[]'::jsonb`).
  - On `teaching_sessions`:
    - Drop `accuracy_score`, `clarity_score`, `jargon_simplicity_score`, `completeness_score`, `overall_score`, `xp_awarded`, `covered_points`, `missed_points`.
    - Add `pillar_states` JSONB (`'{}'::jsonb`), `misconception_caught` Text (nullable), `unresolved_jargon` JSONB (`'[]'::jsonb`), `stress_test_passed` Boolean (`false`), `ready_to_verify` Boolean (`false`), `matched_prior_nodes` JSONB (`'[]'::jsonb`), `referenced_prior_node_ids` JSONB (`'[]'::jsonb`).
  - On `concept_nodes`:
    - Drop `mastery_score`, `embedding`.
    - Rename `mastered_pillar_indices` → `verified_pillar_indices`.
    - Data-migrate existing statuses (`mastered` → `grounded`, `partial` → `forming`, `misconception` → `misaligned`) and update server default to `'forming'`.
  - Write a clean, reversible `downgrade()`.
- **Vault Telemetry (`VaultTelemetryResponse`):**
  - Repurpose `GET /api/v1/sessions/profile` (and `KnowledgeGraphResponse.vault_telemetry`) to return real-time SQL-computed telemetry (zero denormalized drift):
    `{ owner_subject, grounded_count, synthesized_count, forming_count, misaligned_count, total_synapses, sessions_completed }`.

### 8. Frontend Obsidian + Feynman UI Overhaul

Preserve the existing zinc-obsidian palette (`#09090B` canvas, `#121215` panel, `#18181B` elevated, `#27272A` borders), semantic colors (Emerald `#10B981`, Amber `#F59E0B`, Coral `#F43F5E`), Lucide icons only (**zero emojis**), no box-inside-box clutter, no eyebrow labels, and `font-mono` strictly for ratios/counts/timers:

1. **Sidebar (`sources-page.tsx`):** Delete XP / Level progress bar. Replace with calm **Vault Telemetry** (`X Grounded • Y Forming • Z Synapses`, where clicking `Forming` switches directly to Knowledge Graph filtered to `forming`).
2. **`StudentBrainMeter`:**
   - Remove the broken `stage === "ready_for_evaluation" || ...` logic. Drive readiness strictly from backend `ready_to_verify`.
   - Render blind segmented progress bar (`X / N Core Mechanisms Solid`) without leaking unaddressed pillar text.
3. **`TeachingStudio`:**
   - Rename header action button to **"Finish & Verify"**.
   - Implement the **Pre-Flight Checkpoint Modal** (zero spoilers: displays `missing_topic_hooks` + `flagged_tension` + **"Keep Teaching"** calling `/nudge` vs **"End Session & Reveal Debrief"** calling `/evaluate`).
   - Fix `useEffect` dependency hygiene when switching sessions.
4. **Epistemic Debrief (`evaluation-scorecard.tsx`):**
   - Delete all 4 circular `%` SVG gauges, overall `/100` score, `+XP`, and `Level`.
   - Render:
     - Honest status banner (`Model Grounded`, `Concept Synthesized`, `Model Forming — X of N Solid`, or `Misconception Caught`).
     - 3 Binary Epistemic Gate Pills (*Misconception Check*, *Plain Language Check*, *Stress-Test Check*).
     - Judge Mentor Synthesis (`debrief_summary`).
     - **Mechanism Breakdown**: each pillar with `Solid` / `Shaky` / `Untouched` / `Previously Verified` badge, user evidence quote (when solid), and exact causal gap note (when shaky/untouched).
     - Footer CTAs: **"View in Knowledge Graph"**, **"View Socratic Dialogue"**, **"Re-read Source & Continue"** (if not grounded/synthesized—opens Reader directly without hunting in Graph), **"Reinforce Remaining Gaps"** (starts focused continuation session), **"Back to Feed"**.
5. **`KnowledgeGraphCanvas`:**
   - Rename HUD filter pills to `All`, `Synthesized`, `Grounded`, `Forming`, `Misaligned`.
   - Remove `LVL` and `XP` from top HUD telemetry; show `Grounded`, `Forming`, `Synapses`.
   - Replace `{node.mastery_score}%` inside SVG nodes with `X/N` for `forming`/`misaligned` and a crisp check/link SVG indicator for `grounded`/`synthesized`.
   - Render a **segmented SVG ring** around each node matching `total_pillars` (emerald segments for verified indices, subtle zinc for remaining).
   - Scale node radius by `edge_count` (connection centrality), not a fake percentage.
   - Update Node Inspector to show `X / N Mechanisms Verified`, status badge, core synthesis, connected synapses, and `"Continue & Ground"` / `"Reinforce Concept"` CTA. Fix `get_node_detail` to return `verified_pillar_indices`, `total_pillars`, and `edge_count`.
6. **`SessionHistory`:** Remove `85/100` and `+XP` badges. Show honest epistemic status pills (`Synthesized`, `Grounded`, `Forming`, `Misaligned`, `In Progress`) and `X/N Solid` ratio.

---

## Phased Execution Plan

Execute strictly in order. Verify each phase before starting the next:

### Phase 6A — Backend Schema, AI Pipeline, API & Tests

1. Update `config.py` and `.env.example`.
2. Create migration `0008_epistemic_verification.py`, update ORM models & `model_registry.py`.
3. Update `sources` (`curated_data.py`, `models.py`, `public.py`, `service.py`).
4. Rewrite `prompts.py`, `rubric_fallback.py`, `groq_client.py` (Rubric `topic_hooks`, Silent Director, Student AI, Zero-% Judge with `prior_verified_indices`, Catalog Selector).
5. Update `knowledge_graph` (`domain.py`, `models.py`, `repository.py`, `service.py`, `schemas.py`, `public.py`, `router.py`).
6. Update `sessions` (`models.py`, `repository.py`, `schemas.py`, `service.py`, `router.py` including `POST /{session_id}/nudge`).
7. Update `backend/tests/conftest.py` mock transport and all backend unit/integration tests.
8. Run `alembic upgrade head`, `alembic check`, `pytest --cov=app`, `ruff check .`, `ruff format --check .`, `pyright`.

### Phase 6B — OpenAPI Sync & Frontend Obsidian + Feynman UI & Tests

1. Run `uv run --locked python scripts/export_openapi.py` from `backend/`.
2. Update `backend/tests/unit/test_openapi_contract.py` expected paths and verify `pytest tests/unit/test_openapi_contract.py` passes.
3. Update TypeScript API contracts (`sessions-api.ts`, `graph-types.ts`).
4. Refactor `student-brain-meter.tsx`, `teaching-studio.tsx`, `evaluation-scorecard.tsx`, `knowledge-graph-canvas.tsx`, `session-history.tsx`, `sources-page.tsx`.
5. Update and expand Vitest suites (`sessions.test.tsx`, `knowledge-graph.test.tsx`, `sources.test.tsx`).
6. Run `pnpm typecheck`, `pnpm format:check`, `pnpm test:run`, `pnpm build`.

### Phase 6C — Documentation & Full Repository Verification Gate

1. Add `ADR-016` to `docs/DECISIONS.md` and mark superseded sections of `ADR-014` and `ADR-015`.
2. Update `docs/PRD.md`, `README.md`, and `docs/PROGRESS.md` to reflect the Obsidian + Feynman epistemic verification architecture.
3. Run `python scripts/check.py` from repo root (with `APP_TEST_DATABASE_URL` configured so 0 tests are skipped) and inspect browser rendering if dev server is available.

---

## Acceptance Checks

1. Zero occurrences of `mastery_score`, `xp_awarded`, `student_level`, `xp_to_next_level`, `accuracy_score`, `clarity_score`, `jargon_simplicity_score`, `completeness_score`, `overall_score`, or `compute_semantic_embedding` remain in application code (`backend/app/**`, `frontend/src/**`).
2. `alembic upgrade head` and `alembic check` succeed cleanly with zero schema drift against PostgreSQL, and `alembic downgrade 0007_pillar_mastery && alembic upgrade head` passes cleanly.
3. Strict Epistemic Isolation test proves Student AI prompt NEVER contains `content_markdown`, `core_concepts`, `causal_claims`, or `common_misconceptions`, and ONLY receives a single `target_topic_hook` when `next_directive == "NUDGE_MISSING_SCOPE"`.
4. Pre-Flight Checkpoint & `/nudge` integration test proves: clicking "Finish & Verify" at `2/4` solid does NOT leak answers, calling `/nudge` appends a Student question on the missing `topic_hook` while keeping `status == "active"`, and user can finish all `4/4` in the same session to reach `"grounded"`.
5. Resumed-session Judge test proves: when Pillars `0` and `1` were verified in Session 1, Session 2's Judge marks them `"previously_verified"` and does NOT penalize the teacher for skipping them.
6. Dual-gate Grounding test proves: `4/4` solid pillars with an unresolved jargon crutch, active misconception, or failed stress-test stays `"forming"` / `"misaligned"` (NOT `"grounded"`), and passing all gates promotes to `"grounded"` and synthesizes edges.
7. Synthesized promotion test proves: coherently bridging a prior `"grounded"` node in a later session promotes that prior node to `"synthesized"`.
8. Cross-user tenant isolation (HTTP 404 concealment on sources, sessions, `/nudge`, `/evaluate`, graph nodes) and rate limiting (HTTP 429 on AI routes including `/nudge`) pass.
9. `frontend/openapi/openapi.json` matches live FastAPI schema (`test_openapi_contract.py` passes).
10. Frontend tests verify zero `%` gauges, zero XP/Level text, segmented SVG rings on graph nodes, Pre-Flight Checkpoint modal ("Keep Teaching" vs "End Session & Reveal Debrief"), and Epistemic Debrief rendering.
11. `python scripts/check.py` passes all 8 gates with 0 errors and 0 skipped tests.

---

## Files Allowed to Change

- `.env.example`
- `backend/app/core/config.py`
- `backend/app/infrastructure/database/model_registry.py`
- `backend/app/infrastructure/integrations/ai/**`
- `backend/app/modules/sources/**`
- `backend/app/modules/sessions/**`
- `backend/app/modules/knowledge_graph/**`
- `backend/migrations/versions/0008_epistemic_verification.py` (new)
- `backend/tests/**`
- `frontend/openapi/openapi.json` (generated via `export_openapi.py` only)
- `frontend/src/features/sources/**`
- `frontend/src/features/sessions/**`
- `frontend/src/features/knowledge-graph/**`
- `docs/DECISIONS.md`, `docs/PRD.md`, `docs/PROGRESS.md`, `README.md`

## Files Forbidden

- `backend/migrations/versions/0001_*.py` through `0007_*.py` (never edit applied migrations)
- `backend/app/infrastructure/auth/supabase.py` (do not alter JWT/JWKS verification)
- `backend/app/core/middleware.py`, `backend/app/core/exceptions.py`, `backend/app/core/rate_limit.py`
- `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, `frontend/pnpm-lock.yaml` (no dependency changes)
- `scripts/check.py`, `compose.yaml`
- `docs/ARCHITECTURE.md`, `docs/API.md`, `docs/DATABASE.md`, `docs/DESIGN.md`, `docs/TESTING.md`, `docs/CAPABILITIES.md`, `AGENTS.md`

## Out of Scope

- Installing `pgvector`, `openapi-typescript`, `shadcn/ui`, `zod`, `playwright`, or any package marked `Planned-NOT installed` in `docs/CAPABILITIES.md`.
- Spaced-repetition time-decay (`fading` status) — deferred to a future phase.
- Multi-user sharing, authentication changes, or deployment infrastructure.

## Verify With

```bash
# 1. Database migrations & drift check (against local dev & test PostgreSQL)
cd backend
uv run --locked alembic upgrade head
uv run --locked alembic check

# 2. Export deterministic OpenAPI schema
uv run --locked python scripts/export_openapi.py

# 3. Full cross-platform verification gate (with APP_TEST_DATABASE_URL set so 0 tests skip)
cd ..
python scripts/check.py
```