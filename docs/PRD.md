# Product Requirements Document

**Status:** Authoritative Product Specification  
**Product:** Kvasa (Open-Source Learn-by-Teaching AI Platform)  
**Version:** 2.0.0 (Obsidian + Feynman Epistemic Refactor)  
**Last Updated:** 2026-11-28  

---

## 1. Product Summary

**Working name:** Kvasa (`kvasa`)  
**One-sentence description:** An open-source learn-by-teaching AI platform that turns passive readers into deep masters through the Feynman Technique, epistemically isolated student dialogue, evidence-based epistemic verification, and an interactive personal Knowledge Graph.  
**Product type/platform:** Responsive Web Application (FastAPI backend + React/Vite/TypeScript frontend + PostgreSQL Recursive CTE graph traversal + Groq Sequential Silent Director / Student AI / Epistemic Judge).  
**Primary outcome for the user:** Transform superficial understanding into verified conceptual mastery by teaching an AI student, defending boundary stress-tests, receiving evidence-based epistemic verification (zero percentages or XP), and growing a visual Knowledge Graph of interconnected concepts.

Kvasa digitizes the Feynman Technique: the most effective way to learn is to teach someone else in plain, jargon-free language. Users select or ingest reading material, then step into a teaching studio where an epistemically isolated Student AI acts as a curious learner guided behind a one-way mirror by a Silent Director (`llama-3.1-8b-instant`). When the user relies on unexplained jargon or skips causal mechanisms, the Student AI probes gently—and a zero-spoiler Pre-Flight Checkpoint lets the user close missing gaps in the same session via `/nudge` before locking the session. After verification, an independent Principal Epistemic Judge grades each mechanism (`solid`, `shaky`, `untouched`, `previously_verified`) and three binary epistemic gates (`misconception_caught`, `unresolved_jargon`, `stress_test_passed`), updating the user's personal Knowledge Graph (`misaligned`, `forming`, `grounded`, `synthesized`).

---

## 2. Problem and Evidence

**Problem being solved:**  
Learners suffer from the "illusion of competence." Highlighting articles, saving bookmarks, and passively reading generate a false sense of understanding that dissolves when put to the test. Conversely, standard AI tutors act as authoritative lecturers, lecturing the user and reinforcing passive consumption rather than active mental retrieval and synthesis.

**Who experiences it:**  
Self-directed learners, engineering students, software developers, domain researchers, and knowledge workers who consume high volumes of dense articles and papers but struggle with long-term retention and conceptual synthesis.

**Current alternatives/workarounds:**  
- **Passive read-it-later apps (Pocket, Readwise Reader, Instapaper):** Collect and highlight texts with zero retention verification.
- **Flashcard tools (Anki, Quizlet):** Test isolated rote memorization rather than causal reasoning, mental models, and deep conceptual connections.
- **Conversational AI chatbots (ChatGPT, Claude):** Act as all-knowing teachers who summarize and lecture, robbing the user of active recall and articulation.
- **Human study partners:** Inconsistent, time-consuming to coordinate, and rarely available on-demand for specific technical materials.

**Evidence or source of the problem:**  
Decades of cognitive science research demonstrate the Testing Effect and the Protégé Effect: individuals develop deeper conceptual models and retain significantly more knowledge when they explain material to a novice rather than reviewing it passively.

---

## 3. Target Users and Roles

### Primary User: The Inquiring Learner
- **Role:** Authenticated User (single tenant per user).
- **Goals and key tasks:**
  - Browse curated intellectual material or import custom articles via public URL or raw markdown.
  - Deeply understand complex topics by teaching them in plain, conversational English or voice audio.
  - Identify personal blind spots, unexamined assumptions, and reliance on buzzwords.
  - Track conceptual mastery over time through an evolving personal Knowledge Graph.
- **Constraints:** Often learning in focused 15-to-30 minute study blocks; requires clear feedback without condescending commentary or unnecessary gamification friction.
- **Data access:** Access is strictly scoped to the authenticated user's own sources, rubrics, teaching sessions, turns, concept nodes, concept edges, and profile stats.
- **Actions permitted:** Browse curated feed, ingest URLs, paste markdown, initiate teaching sessions, submit text and voice turns, trigger session evaluations, view/filter personal Knowledge Graph.

---

## 4. Goals and Non-Goals

### Product Goals
1. **Epistemic Isolation:** Ensure the Student AI never possesses the source text or hidden rubric, forcing the user to supply all foundational knowledge.
2. **Jargon Detection & Socratic Prompting:** Provide realistic conversational resistance whenever the user uses unexplained technical terms or leaps over causal steps.
3. **Objective Epistemic Verification:** Evaluate teaching turns against an extracted hidden rubric using an independent Judge Agent, rendering evidence-quoted per-mechanism verdicts and three binary epistemic gates without arbitrary percentage scores or gamified XP.
4. **Autonomous Knowledge Synthesis:** Automatically track concepts across `misaligned`, `forming`, `grounded`, and `synthesized` states in PostgreSQL, using semantic catalog selection (`llama-3.1-8b-instant`) and LLM edge synthesis (`llama-3.3-70b-versatile`) with retroactive `"synthesized"` promotion.
5. **Frictionless Voice & Text Input:** Support natural speech-to-text input via Groq Whisper alongside keyboard input.

### Explicit Non-Goals
1. **Multiplayer / Social Networking (v1):** No public profiles, peer-to-peer chat, or community leaderboards in this release.
2. **AI Lecturing Mode:** The AI will never switch roles to explain the material to the user during a teaching session.
3. **Complex LMS Integrations:** No SCORM, Canvas, or enterprise LMS exports in the initial release.
4. **Dedicated Mobile Apps:** Native iOS/Android apps are out of scope; a fully responsive mobile web experience is delivered.

---

## 5. Success Metrics

| Metric | Definition/formula | Baseline | Target | Measurement method | Time window |
|---|---|---|---|---|---|
| Ingestion Success Rate | Successful ingestions / Total ingestion attempts | 0% | >= 95% | Application logs | First 30 days |
| Teaching Session Completion | Evaluated sessions / Initiated sessions | 0% | >= 70% | Database session statuses | First 30 days |
| Concept Grounding Ratio | Sessions reaching grounded or synthesized / Total evaluated | 0% | >= 50% | Database node statuses | First 30 days |
| Voice Ingestion Reliability | Successful audio transcriptions / Audio submissions | 0% | >= 98% | API telemetry | First 30 days |
| Per-User Isolation Audit | Unauthorized cross-user data leaks | 0 | 0 (Strict) | Automated security tests | Ongoing |

---

## 6. User Journeys

### Journey 1: Discover & Read
1. **Starting condition:** Authenticated user navigates to the Curated Feed.
2. **User action:** The user selects a category (tech, science, psychology, economics, philosophy) and clicks an article card.
3. **System response:** The application renders the full article in a clean, high-contrast editorial Reader view with estimated read time and key metadata.
4. **Outcome:** User completes the reading and clicks "Teach this Concept" to launch the studio.

### Journey 2: Custom Source Ingestion
1. **Starting condition:** Authenticated user has an external URL or raw markdown text.
2. **User action:** Submits a public URL or pastes raw markdown with a title into the Ingestion modal.
3. **System response:** Backend fetches content via Jina Reader (`https://r.jina.ai/<url>`) or validates pasted markdown. Backend runs the Rubric Extractor via Groq to generate the hidden Ground-Truth Rubric.
4. **Failure branch:** If Jina Reader fails (timeout/network error) or the URL is invalid, the user receives an actionable error with immediate fallback to paste raw text.
5. **Outcome:** Source and Rubric are stored in the database, and the user is redirected to the Reader or Teaching Studio.

### Journey 3: Interactive Teaching Session (Text & Voice)
1. **Starting condition:** User initiates a Teaching Session for an ingested source.
2. **User action:** User types an opening explanation or clicks the microphone icon to submit a voice audio turn.
3. **System response:** If audio is sent, the backend transcribes it via Groq Whisper (`whisper-large-v3-turbo`). The Student AI (powered by Groq `llama-3.3-70b-versatile`) evaluates the turn against the conversation context and existing mastered graph nodes. It responds as an inquisitive student, asking for clarification on unexplained jargon or probing causal mechanisms.
4. **Outcome:** Dialogue continues across multiple turns until the user feels confident and clicks "Evaluate Session".

### Journey 4: Pre-Flight Checkpoint, Epistemic Verification & Knowledge Graph Update
1. **Starting condition:** User clicks "Finish & Verify" in Teaching Studio.
2. **Pre-Flight Checkpoint:** If mechanisms remain unaddressed and turn budget permits, a zero-spoiler Pre-Flight Checkpoint modal shows `X of N` mechanisms solid and neutral 2–5 word `topic_hooks`, letting the user either click "Keep Teaching" (`POST /nudge`) or "End Session & Reveal Debrief".
3. **System response:** Judge Agent compares dialogue turns against the hidden Ground-Truth Rubric (marking previously verified pillars `"previously_verified"` without penalty). It produces per-mechanism verdicts with verbatim `evidence_quote` and `gap_note`, three binary gates (`misconception_caught`, `unresolved_jargon`, `stress_test_passed`), and a sharp `debrief_summary`.
4. **Grounding & Synthesis branch:** When all mechanisms are verified, no misconception exists, no unresolved jargon remains, and the stress-test passed, the concept node becomes `"grounded"` (or `"synthesized"` if semantic edges are synthesized or prior nodes bridged, promoting bridged `"grounded"` prior nodes to `"synthesized"` as well).
5. **Forming / Misaligned branch:** Incomplete sessions persist verified pillar progress as `"forming"` (or `"misaligned"` if an uncorrected misconception was caught), enabling seamless continuation or source re-reading.

### Journey 5: Knowledge Graph Exploration
1. **Starting condition:** User opens the Knowledge Graph tab.
2. **User action:** User filters nodes by status (`mastered`, `partial`, `misconception`) or domain, and clicks on an individual node.
3. **System response:** The graph highlights the node, displays connected concept edges with relationship explanations, reveals current mastery score, and links to the underlying teaching session.
4. **Outcome:** User discovers cross-domain knowledge bridges and identifies areas needing reinforcement.

---

## 7. Functional Requirements

| ID | Priority | Actor | Requirement / Observable Behavior | Preconditions and Permissions | Acceptance Criteria |
|---|---|---|---|---|---|
| **FR-001** | Must | Authenticated User | Browse built-in Curated Reader Feed across 5 domains (tech, science, psychology, economics, philosophy) and read full article markdown in-app. | User is authenticated. | AC-001 |
| **FR-002** | Must | Authenticated User | Ingest new sources via public URL (using Jina Reader `https://r.jina.ai/<url>` with content validation) or fallback to raw pasted content_markdown and title. | User is authenticated; valid payload provided. | AC-002 |
| **FR-003** | Must | Authenticated User | Automatically extract a hidden Ground-Truth Rubric (`core_concepts`, `causal_claims`, `target_jargon`, `common_misconceptions`) upon source ingestion, never exposed to Student AI or client. | Source successfully ingested; backend processing. | AC-003 |
| **FR-004** | Must | Authenticated User | Conduct a Teaching Session where Student AI responds as an epistemically isolated learner with anti-repetition, STT phonetic tolerance, finite closure, and silent blind `X / N` pillar progress tracking. | User is authenticated and owns source. | AC-004 |
| **FR-005** | Must | Authenticated User | Flag unexplained jargon (`flagged_jargon`) or ask naive Socratic questions when user introduces undefined terms or flawed causal claims, without revealing rubric answers. | Active Teaching Session turn. | AC-005 |
| **FR-006** | Must | Authenticated User | Submit voice audio (`multipart/form-data`) in a Teaching Session, transcribed via Groq Whisper (`whisper-large-v3-turbo`) and processed as a regular teaching turn. | Active Teaching Session; valid audio file. | AC-006 |
| **FR-007** | Must | Authenticated User | Evaluate Teaching Session via Judge Agent, providing zero-percentage per-mechanism verdicts (`solid`, `shaky`, `untouched`, `previously_verified`), 3 binary epistemic gates (`misconception_caught`, `unresolved_jargon`, `stress_test_passed`), and mentor debrief summary. | Active Teaching Session with at least 1 user turn. | AC-007 |
| **FR-008** | Must | Authenticated User | Persist incremental `verified_pillar_indices` on `concept_nodes` across sessions via single authoritative `determine_node_status()`, promoting to `grounded`/`synthesized` and synthesizing `concept_edges` when all gates pass. | Teaching Session evaluated. | AC-008 |
| **FR-009** | Must | Authenticated User | View and filter interactive Knowledge Graph displaying nodes by status (`synthesized`, `grounded`, `forming`, `misaligned`) with segmented pillar rings, connection-scaled radii, semantic edges, and real-time SQL Vault Telemetry. | User is authenticated. | AC-009 |
| **FR-010** | Must | Authenticated User | Strict per-user data isolation based on verified Supabase JWT `sub`. Cross-user access to any source, rubric, session, or node returns HTTP 404. | Authenticated request. | AC-010 |

---

## 8. Acceptance Criteria

### AC-001 — Curated Reader Feed Browsing & Reading (FR-001)
- **Given** an authenticated user accessing the curated feed endpoint or UI,
- **When** they request curated articles filtered by domain (tech, science, psychology, economics, philosophy),
- **Then** the system returns the pre-seeded curated article list matching that domain,
- **And** selecting an article displays its full markdown body, title, domain, and estimated reading time without network errors.

### AC-002 — Ingest Source via URL or Raw Text (FR-002)
- **Given** an authenticated user providing a valid public URL,
- **When** they submit the URL for ingestion,
- **Then** the backend requests markdown from Jina Reader (`https://r.jina.ai/<url>`), validates that non-empty markdown content is returned, saves the `source` record with `owner_subject = user.sub`, and triggers rubric extraction.
- **Given** an unreachable URL or timeout from Jina Reader,
- **When** ingestion fails,
- **Then** the backend returns an HTTP 422/502 with a clear error and allows immediate submission of raw `content_markdown` and `title`.
- **Given** an authenticated user submitting raw `title` and `content_markdown`,
- **When** submitted,
- **Then** the system saves the user-owned source and triggers rubric extraction.

### AC-003 — Hidden Ground-Truth Rubric Extraction (FR-003)
- **Given** an ingested source with valid content markdown,
- **When** the backend extracts the Ground-Truth Rubric,
- **Then** it creates a `rubric` record containing structured JSON arrays for `core_concepts`, `causal_claims`, `target_jargon`, and `common_misconceptions`,
- **And** the rubric is never returned in client API responses during active teaching sessions,
- **And** the rubric is never injected into the Student AI's system prompt or context window.

### AC-004 — Epistemically Isolated Student AI Session & Silent Pillar Progress (FR-004)
- **Given** an authenticated user with an ingested source,
- **When** they start or resume a Teaching Session and post an explanation,
- **Then** the backend seeds already-mastered pillars if resuming a partial node and prompts the Student AI with conversation turns, prior mastered concepts, and resumed pillar names without leaking unmastered rubric items,
- **And** the Student AI enforces anti-repetition, STT phonetic error tolerance in voice mode, and finite closure after 3-4 substantive turns,
- **And** the backend concurrently tracks silent `covered_pillars_count` and `total_pillars` (`X / N`) without exposing unmastered rubric texts in client responses.

### AC-005 — Socratic Questioning & Jargon Flagging (FR-005)
- **Given** a user message in a Teaching Session containing undefined technical terms or an abrupt logical leap,
- **When** the Student AI responds,
- **Then** the response includes `flagged_jargon` identifying the unexplained words,
- **And** the Student AI asks a clarifying Socratic question prompting the user to explain the term in simple words or illustrate with an analogy.

### AC-006 — Voice Audio Submission via Groq Whisper (FR-006)
- **Given** an active Teaching Session,
- **When** the user submits an audio file (`multipart/form-data`, e.g., webm/mp3/wav),
- **Then** the backend sends the audio buffer to Groq Whisper (`whisper-large-v3-turbo`) via native HTTPX,
- **And** receives the transcribed text, records the turn as a user turn, and processes it through the Student AI, returning the transcript and student response to the client.

### AC-007 — Judge Evaluation, Per-Pillar Verdicts & Anti-Farming XP (FR-007)
- **Given** a Teaching Session with at least one teaching turn,
- **When** the user requests evaluation,
- **Then** the Judge Agent receives the full conversation history and the hidden Ground-Truth Rubric,
- **And** returns an evaluation payload containing cognitive sub-scores (`accuracy`, `clarity`, `jargon_simplicity`, `completeness`, `overall_score`), `covered_points`, `missed_points`, `feedback_summary`, and structured `pillar_verdicts` (`pillar_index`, `pillar_name`, `status`, `reason`),
- **And** awards anti-farming XP based on newly mastered pillars in this session plus completion bonuses, rolling back cleanly and resetting status to `active` if evaluation errors occur.

### AC-008 — Incremental Concept Node & Semantic Edge Synthesis (FR-008)
- **Given** an evaluated Teaching Session,
- **When** evaluation completes,
- **Then** the backend updates the user's `concept_node` by merging newly mastered pillar indices using a high-water union with existing `mastered_pillar_indices`,
- **And** marks `status = "mastered"` when all `total_pillars` are mastered (or overall_score >= 70),
- **And** synthesizes and persists semantic `concept_edges` to related past nodes upon full concept mastery.

### AC-009 — Interactive Knowledge Graph Visualization & Filtering (FR-009)
- **Given** an authenticated user requesting their Knowledge Graph,
- **When** they fetch the graph data or filter by status (`mastered`, `partial`, `misconception`) or domain,
- **Then** the API returns the user's nodes, edges, current XP, and Student Level,
- **And** selecting an edge exposes the semantic explanation linking the two concepts.

### AC-010 — Per-User Data Isolation & 404 Concealment (FR-010)
- **Given** two authenticated users (User A and User B),
- **When** User B attempts to read, modify, or evaluate User A's sources, sessions, rubrics, turns, or graph nodes,
- **Then** the backend returns HTTP 404 Not Found (not 403 Forbidden) to conceal the existence of private resources,
- **And** unauthenticated requests return HTTP 401 Unauthorized.

---

## 9. Domain Entities and Data Ownership

| Entity | Purpose | Owner / Tenant | Important Attributes | Sensitive Data / Retention Rules |
|---|---|---|---|---|
| **Source** | Stores curated and user-ingested articles or texts. | User (`owner_subject`) or Global (Curated: `owner_subject = NULL`) | `id`, `owner_subject`, `title`, `url`, `domain`, `content_markdown`, `is_curated`, `created_at` | Content is preserved until user deletion. |
| **Rubric** | Hidden ground-truth rubric extracted from a source. | Linked to `Source` (shares ownership) | `id`, `source_id`, `core_concepts`, `topic_hooks`, `causal_claims`, `target_jargon`, `common_misconceptions`, `created_at` | **Sensitive:** `core_concepts`/`causal_claims`/`common_misconceptions` must NEVER be returned to client or Student AI; neutral `topic_hooks` only for Pre-Flight/nudge. |
| **TeachingSession** | State and outcome of an interactive teaching session. | User (`owner_subject`) | `id`, `owner_subject`, `source_id`, `status` (`active`, `evaluating`, `completed`), `pillar_states`, `misconception_caught`, `unresolved_jargon`, `stress_test_passed`, `ready_to_verify`, `matched_prior_nodes`, `referenced_prior_node_ids`, `feedback_summary`, `created_at`, `updated_at` | Retained for learning history and graph lineage. |
| **SessionTurn** | An individual dialogue message within a session. | Linked to `TeachingSession` | `id`, `session_id`, `role` (`user`, `student`, `judge`), `content`, `flagged_jargon`, `input_mode`, `turn_order`, `created_at` | Raw audio is processed ephemerally or stored securely. |
| **ConceptNode** | Epistemic concept node in the user's personal graph. | User (`owner_subject`) | `id`, `owner_subject`, `concept_name`, `domain`, `status` (`misaligned`, `forming`, `grounded`, `synthesized`), `summary`, `verified_pillar_indices`, `total_pillars`, `last_session_id`, `created_at`, `updated_at` | Strictly isolated per user. |
| **ConceptEdge** | Semantic directed relationship connecting two concept nodes. | User (`owner_subject`) | `id`, `owner_subject`, `source_node_id`, `target_node_id`, `relation_type`, `explanation`, `weight`, `created_at` | Strictly isolated per user. |

---

## 10. Access and Permission Matrix

| Role / Principal | Resource | Read | Create | Update | Delete | Conditions |
|---|---|:---:|:---:|:---:|:---:|---|
| **Authenticated User** | Own Source | Yes | Yes | Yes | Yes | `source.owner_subject == jwt.sub` |
| **Authenticated User** | Curated Sources | Yes | No | No | No | `source.is_curated == true` |
| **Authenticated User** | Other User's Source | No | No | No | No | Returns HTTP 404 |
| **Authenticated User** | Hidden Rubric | No* | No | No | No | *Only Judge Agent accesses rubric internally; never client |
| **Authenticated User** | Own Teaching Session | Yes | Yes | Yes | Yes | `session.owner_subject == jwt.sub` |
| **Authenticated User** | Other User's Session | No | No | No | No | Returns HTTP 404 |
| **Authenticated User** | Own Concept Nodes/Edges | Yes | Yes | Yes | Yes | `node.owner_subject == jwt.sub` |
| **Authenticated User** | Other User's Graph Nodes | No | No | No | No | Returns HTTP 404 |
| **Anonymous** | Any Resource | No | No | No | No | Returns HTTP 401 |

---

## 11. States and Transitions

### 11.1 Source Ingestion Lifecycle
```
[User Submits URL/Text] 
         │
         ▼
    [Ingesting] ───(Fetch / Validate Markdown)───► [Rubric Extracting] ───► [Ready]
         │                                                │
         └─────────────(Fetch Failure)────────────────────┴───(LLM Error)──► [Failed]
```
- **Guards:** URL must be valid HTTP/HTTPS; returned markdown must be non-empty (>50 characters).
- **Fallback:** Failed URL fetch enables manual markdown fallback.

### 11.2 Teaching Session Lifecycle
```
[User Starts Session] ──► [Active] ───(User & Student Turns)───► [Active]
                               │
                       (Evaluate Triggered)
                               ▼
                        [Evaluating] ───(Judge Scoring)───► [Completed]
                                                                  │
                                                     ┌────────────┴────────────┐
                                                     ▼                         ▼
                                           Score >= 70 (Mastered)     Score < 70 (Partial)
                                           [Graph Nodes & Edges]      [Review Feedback]
```

### 11.3 Concept Node Epistemic States
- **misaligned:** Active uncorrected misconception caught before the node reached `grounded`/`synthesized`.
- **forming:** Partial mechanism coverage or failed plain-language/stress-test gate.
- **grounded:** All mechanisms verified + no misconception + plain language + stress-test passed.
- **synthesized:** Grounded concept with synthesized semantic edges or coherently bridged prior nodes.

---

## 12. Non-Functional Requirements

| Area | Requirement | Measurement / Acceptance Method |
|---|---|---|
| **Performance (Inference)** | Student AI conversational turn latency p95 < 2.5s | Telemetry on Groq API roundtrips |
| **Performance (STT)** | Audio transcription latency p95 < 1.8s for 30s audio clips | Groq Whisper endpoint timing |
| **Security** | Zero leakage of Ground-Truth Rubric to client or Student AI | Contract integration tests inspecting outgoing payloads |
| **Security** | Per-user multi-tenant isolation via Supabase JWT | Integration tests asserting 404 on cross-user ID traversal |
| **Accessibility** | WCAG 2.2 AA compliant contrast, full keyboard navigation, aria-labels | Automated axe-core / Playwright accessibility checks |
| **Resilience** | Graceful degradation on external API outage (Groq / Jina) | Clear user-facing error messages and non-crashing state |

---

## 13. Integrations and External Dependencies

| Integration | Purpose | Data Exchanged | Required / Optional | Failure Behavior |
|---|---|---|---|---|
| **Groq LLM (`llama-3.3-70b-versatile`)** | Powers Student AI dialogues and Judge Agent evaluations via native HTTPX | System prompts, dialogue history, rubric JSON | Required | HTTP 503 error with retry prompt |
| **Groq Whisper (`whisper-large-v3-turbo`)** | Transcribes voice audio teaching turns | Binary audio buffer -> transcribed text | Optional (voice mode only) | Error notification allowing text retry |
| **Jina Reader (`https://r.jina.ai/<url>`)** | Converts public article URLs to clean markdown | Public URL -> Markdown text | Optional (URL mode only) | HTTP 422/502 with fallback to raw markdown |
| **Supabase Auth** | User authentication and JWT verification | JWT Bearer token containing `sub` | Required | HTTP 401 Unauthorized |
| **PostgreSQL** | Relational data, JSONB L2-normalized 64-dim feature vectors, and recursive CTE graph traversal | Relational records, 64-dim normalized feature vectors | Required | Application readiness check fails |

---

## 14. UX, Content, and Design Constraints

- **Design System:** Follows the "Cognitive Studio" visual system documented in `.agents/context/DESIGN.md`.
- **Canvas Color:** Dark obsidian-slate (`#0B0F17`) for the Knowledge Graph canvas and application shell.
- **Reader Surface:** High-contrast editorial surface with serif/sans typography optimized for readability.
- **Semantic Node Mastery Tokens:**
  - Emerald (`#10B981`) for `mastered`
  - Amber (`#F59E0B`) for `partial`
  - Coral (`#F43F5E`) for `jargon` / `misconception`
- **Iconography Rule:** Lucide icons only (via `lucide-react`). **Zero emojis** in UI icons, action buttons, or status badges.
- **Language:** Plain, clear English across all internal components, routes, and UI features (Curated Feed, Student AI, Judge Agent, Knowledge Graph).

---

## 15. Scope

### In Scope for this Release
- Built-in Curated Reader Feed across 5 domains (tech, science, psychology, economics, philosophy) with in-app Reader (FR-001).
- Public URL ingestion via Jina Reader and raw markdown paste fallback (FR-002).
- Hidden Ground-Truth Rubric automated extraction (FR-003).
- Epistemically isolated Student AI teaching sessions (FR-004).
- Real-time Socratic questioning and jargon flagging (FR-005).
- Voice audio teaching submissions via Groq Whisper (FR-006).
- Judge Agent evaluation, score breakdown, XP, and Student Level progression (FR-007).
- Automatic concept node and semantic concept edge persistence in PostgreSQL (FR-008).
- Interactive Knowledge Graph visualization and filtering (FR-009).
- Strict per-user data isolation with HTTP 404 concealment (FR-010).

### Out of Scope
- Multi-user collaboration, shared rooms, or public community feeds.
- Third-party spaced repetition exports (Anki .apkg sync).
- Native desktop (Electron) or native mobile (React Native) builds.
- Self-hosted LLM inference pipelines (relying on Groq cloud API).

---

## 16. Constraints and Assumptions

| Type | Statement | Impact if Wrong | Validation / Owner |
|---|---|---|---|
| **Constraint** | Groq API keys must be available for LLM inference and Whisper transcription | Backend calls fail | Verified via environment configuration |
| **Constraint** | Supabase Auth provides verified JWT `sub` as tenant identity | Broken data isolation | Verified via auth dependency tests |
| **Assumption** | Users will primarily teach through focused 3-to-10 turn sessions | If sessions are much longer, context limits need compaction | Token tracking in telemetry |
| **Assumption** | Jina Reader handles standard public articles without bot blocks | May fail on aggressive paywalls | Fallback to raw markdown paste provided |

---

## 17. Risks and Open Questions

| ID | Question / Risk | Why it Matters | Blocks Implementation? | Owner / Next Action |
|---|---|---|---|---|
| **RSK-001** | Student AI inadvertently guessing rubric concepts | Breaks epistemic isolation | No | System prompt isolation verified in tests |
| **RSK-002** | Heavy audio file upload latency | User experience in voice teaching | No | Groq Whisper turbo handles streaming/short audio efficiently |
| **RSK-003** | PostgreSQL graph query complexity at high node counts | Query performance on deep graphs | No | Single-user graph scale (<10,000 nodes) easily serviced by indexed queries |

---

## 18. Release Acceptance

The release is acceptable when:
1. All functional requirements (`FR-001` through `FR-010`) are implemented and pass all acceptance checks (`AC-001` through `AC-010`).
2. Per-user data isolation is verified through cross-user security integration tests asserting HTTP 404.
3. The Student AI is proven never to receive the source text or hidden rubric.
4. Voice audio turns transcribe accurately via Groq Whisper and trigger seamless Student responses.
5. The Knowledge Graph renders mastered, partial, and misconception nodes with semantic edges using the Cognitive Studio palette.
6. `python scripts/check.py` passes with zero errors, zero warnings, and zero skipped tests.
