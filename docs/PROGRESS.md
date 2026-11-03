# Project Progress & Handoff

**Purpose:** Maintain a concise, factual snapshot of the current project state so that coding agents can resume work across sessions without reconstructing the entire development history.

> This document is a living project handoff, not a chronological implementation diary. Update it when meaningful milestones are completed, when the current task changes, or when a session ends with unfinished work.

---

## 1. Project Status

- **Current status:** Not started
- **Current milestone:** Project initialization
- **Last updated:** Not yet initialized
- **Current branch:** Not yet established

Replace these values when starting a new project.

## 2. Project Snapshot

**Product:** Not yet defined.

**Current objective:** Complete the project-specific PRD and establish the initial implementation plan.

**Overall implementation state:** Not started.

Summarize the current state in a few sentences. Include only information that helps another agent understand where the project stands.

## 3. Completed Milestones

Record meaningful completed milestones.

| Milestone | Status | Verification |
|---|---|---|
| Project-specific PRD | Pending | Not verified |
| Architecture review | Pending | Not verified |
| Frontend scaffold | Pending | Not verified |
| Backend scaffold | Pending | Not verified |
| Authentication | Pending | Not verified |
| Database integration | Pending | Not verified |
| Reference feature | Pending | Not verified |
| CI quality gates | Pending | Not verified |
| Deployment validation | Pending | Not verified |

Update this table based on actual project progress. Do not mark a milestone complete merely because its files or code have been created.

## 4. Current Work

- **Active task:** Complete the project-specific PRD.
- **Objective:** Establish reviewed product requirements before implementation.
- **Relevant files:** `docs/PRD.md`
- **Current branch:** Not yet established.

Describe the task currently being worked on, its intended outcome and any relevant context.

## 5. Immediate Next Actions

Record the next few concrete actions in execution order.

1. Complete and review the project-specific PRD.
2. Resolve critical open questions.
3. Review relevant architectural requirements.
4. Prepare the first implementation plan.

Keep this section focused on actionable work, not an entire long-term roadmap.

## 6. Known Issues and Blockers

Record unresolved problems that materially affect development.

| Issue | Impact | Status | Next action |
|---|---|---|---|
| None recorded | — | — | — |

Include relevant error messages, affected files and reproduction steps when available.

Do not list hypothetical problems as actual blockers.

## 7. Outstanding Decisions

Record important decisions that still need resolution.

| Decision | Context | Required action |
|---|---|---|
| None recorded | — | — |

Do not duplicate accepted decisions from `DECISIONS.md`.

Once a decision is made, record it in `DECISIONS.md` and remove it from this section.

## 8. Verification Snapshot

Record the latest meaningful verification results.

| Verification | Last result | Notes |
|---|---|---|
| Frontend tests | Not run | |
| Backend tests | Not run | |
| Type checks | Not run | |
| Lint checks | Not run | |
| Database migrations | Not run | |
| API contract checks | Not run | |
| E2E tests | Not run | |
| Production build | Not run | |

Only report results that were actually observed.

Include the relevant command or CI run when useful.

A previous passing test result does not prove that the current code still passes after subsequent changes.

## 9. Important Handoff Context

Record information that another agent would otherwise struggle to reconstruct.

Examples:

- Incomplete implementation details.
- Non-obvious technical constraints.
- Important known limitations.
- Temporary workarounds.
- Relevant test environment configuration without exposing secrets.
- Specific files or modules that require attention.

Do not duplicate the architecture or other technical documentation.

## 10. Handoff Rules

All agents maintaining this document must follow these rules:

1. Keep it concise and factual.
2. Update it at meaningful milestones and before handing off unfinished work.
3. Clearly distinguish completed, in-progress and pending work.
4. Never mark work complete without verification.
5. Include failed checks and unresolved blockers.
6. Remove stale information when the project state changes.
7. Do not duplicate technical specifications or architectural decisions.
8. Do not turn this document into a chronological log of every code modification.
9. Preserve useful context for unfinished tasks.
10. When there is no meaningful change, do not rewrite the document just to update its timestamp.

**The objective is simple: another agent should be able to read this document, inspect the relevant code and resume work without guessing what happened in the previous session.**