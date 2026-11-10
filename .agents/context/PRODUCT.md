# Product Context: Kvasa

**Product:** Kvasa (`kvasa`) — Open-Source Learn-by-Teaching AI Platform  
**Target Platform:** Modern Web Application (FastAPI + React/TypeScript + Tailwind CSS + PostgreSQL/pgvector)  
**Document Purpose:** Authoritative product context defining core concepts, user personas, pedagogical mechanics, and module terminology for developers and coding agents.

---

## 1. Product Philosophy: The Digital Feynman Technique

Most online learning is passive: reading articles, bookmarking threads, and watching video essays create an **illusion of competence**. True mastery requires active mental retrieval, causal synthesis, and the discipline of simple articulation.

Physicist Richard Feynman articulated this principle: *“If you cannot explain something simply to a novice, you do not understand it.”*

**Kvasa** digitizes this philosophy through a multi-agent architectural separation:
1. An **epistemically isolated Student AI** that knows nothing about the source text and acts as an inquisitive novice learner.
2. A hidden **Ground-Truth Rubric** extracted during content ingestion.
3. An objective **Judge Agent** that grades the user's explanation against the hidden rubric after the teaching session concludes.
4. A personal, evolving **Knowledge Graph** that visually models mastered concepts and their semantic connections over time.

---

## 2. Core Components & Plain English Terminology

To maintain clarity across all user interfaces, backend services, and documentation, the following standardized terminology must be used:

### 2.1 Curated Feed
- **What it is:** A built-in library of high-signal, foundational articles and essays across 5 key domains: **tech**, **science**, **psychology**, **economics**, and **philosophy**.
- **User experience:** Users browse domain tabs, preview read times and key themes, and read full articles in a distraction-free, high-contrast editorial Reader before initiating a teaching session.

### 2.2 Source Ingestion
- **What it is:** The pipeline that allows users to bring in their own reading material.
- **Mechanics:**
  - **URL Ingestion:** Users submit a public article link, converted into clean Markdown via Jina Reader (`https://r.jina.ai/<url>`) with content sanitization.
  - **Raw Text Fallback:** When articles are paywalled or Jina is unreachable, users paste raw Markdown and provide a title.
  - Ingestion triggers automatic, background extraction of the hidden Ground-Truth Rubric.

### 2.3 Ground-Truth Rubric
- **What it is:** A structured assessment framework extracted from the source material by an LLM upon ingestion.
- **Key attributes:**
  - `core_concepts`: Essential ideas that must be explained.
  - `causal_claims`: Why and how things work (cause-and-effect relationships).
  - `target_jargon`: Technical vocabulary that should either be avoided or clearly defined in plain terms.
  - `common_misconceptions`: Frequent intuitive errors or false assumptions.
- **Strict Privacy Rule:** The Ground-Truth Rubric is **never** exposed to the user or to the Student AI during the teaching session. It is only provided to the Judge Agent during post-session evaluation.

### 2.4 Student AI (Epistemically Isolated Learner)
- **What it is:** The conversational partner in the Teaching Studio.
- **Epistemic Isolation Contract:**
  - The Student AI has **no knowledge** of the source text or the hidden rubric.
  - Its prompt context contains only:
    1. The conversation history of the current teaching session.
    2. Selected concept nodes already marked `mastered` in the user's existing Knowledge Graph (simulating prior knowledge built together).
- **Behavior:**
  - Eager, naive, and curious.
  - When the user uses undefined jargon, the Student AI highlights the term (`flagged_jargon`) and asks for an analogy or a simpler explanation.
  - When the user makes an abrupt leap in logic, the Student AI asks Socratic follow-up questions to expose the gap.
  - Does **not** lecture, correct, or complete sentences for the user.

### 2.5 Voice Teaching Studio
- **What it is:** The interactive session environment where users teach via keyboard or natural speech.
- **Voice input:** Audio is recorded via the browser and sent as `multipart/form-data` to the backend, where Groq Whisper (`whisper-large-v3-turbo`) transcribes the speech into text with near-instantaneous speed.
- The transcribed turn is appended to the dialogue and processed by the Student AI.

### 2.6 Judge Agent
- **What it is:** An independent evaluation agent that assesses the completed teaching session.
- **Mechanics:**
  - Operates strictly after the user ends the session or clicks "Evaluate Session".
  - Compares the entire dialogue against the hidden Ground-Truth Rubric.
  - Produces 4 quantitative sub-scores (0–100):
    - `accuracy_score`: Did the user make correct assertions?
    - `clarity_score`: Was the explanation easy to follow with good analogies?
    - `jargon_simplicity_score`: Did the user explain or avoid unnecessary jargon?
    - `completeness_score`: Were all core concepts and causal mechanisms covered?
  - Calculates an `overall_score` (weighted average), lists `covered_points` and `missed_points`, and delivers an actionable `feedback_summary`.
  - Awards XP and updates the user's Student Level.

### 2.7 Knowledge Graph
- **What it is:** A persistent, interactive visual network of the user's acquired knowledge stored in PostgreSQL with `pgvector`.
- **Mastery threshold:** When a teaching session scores `overall_score >= 70`, the concept is minted as `mastered`.
- **Semantic Edges:** The backend automatically computes vector embeddings for the new concept, finds semantically related concepts in the user's past graph, and generates `concept_edges` with clear explanations of how the two ideas relate.
- **Mastery states:**
  - `mastered`: Successfully explained with overall score >= 70.
  - `partial`: Explored but missed key causal claims or scored < 70.
  - `misconception`: Identified uncorrected false claims requiring review.

---

## 3. Target User Personas

### Persona A: The Deep-Diving Engineer (Alex)
- **Profile:** Software engineer wanting to master distributed systems, databases, and compiler design.
- **Pain Point:** Reads whitepapers and engineering blogs but forgets architectural details within two weeks.
- **Workflow:** Ingests research papers via Jina Reader, enters the Teaching Studio, and explains consensus algorithms or memory models using voice turns on their evening walk.

### Persona B: The Polymath Student (Maya)
- **Profile:** University student studying cognitive science and economics.
- **Pain Point:** Overwhelmed by jargon and struggle to connect cross-disciplinary principles.
- **Workflow:** Browses the Curated Feed, reads foundational essays, teaches the Student AI, and inspects their Knowledge Graph to see connections between behavioral economics and neural heuristics.

---

## 4. Key Architectural Guarantees

1. **Strict Epistemic Isolation:** The system prompt for the Student AI is completely decoupled from the rubric extraction and source text.
2. **Zero-Leak Rubrics:** Client API endpoints for sessions and turns strictly omit rubric data. Rubrics are only read server-side during judge evaluation.
3. **Per-User Multi-Tenancy:** Every user entity (`sources`, `sessions`, `turns`, `concept_nodes`, `concept_edges`, `user_profiles`) is bounded by `owner_subject` derived from verified Supabase JWT claims (`sub`). Any cross-user access attempts return HTTP 404 (concealment).
4. **Lightweight Native Execution:** Direct HTTP communication via `httpx` to Groq and Jina Reader keeps the backend fast, transparent, and free of heavyweight orchestration frameworks.

