"""Pure deterministic domain logic for Silent Director guardrails and session turns.

Contains zero FastAPI, SQLAlchemy, or network I/O dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.infrastructure.integrations.ai.rubric_fallback import (
    ComprehensionStage,
    DirectorDirective,
    DirectorTurnPayload,
)

_PILLAR_RANK: dict[str, int] = {
    "untouched": 0,
    "shaky": 1,
    "solid": 2,
    "previously_verified": 3,
}

_STALL_ELIGIBLE_DIRECTIVES: frozenset[str] = frozenset(
    {"PROBE_MECHANISM_GAP", "CALL_OUT_JARGON", "NUDGE_MISSING_SCOPE"}
)


@dataclass(frozen=True)
class GuardedDirectorDecision:
    """Authoritative post-guardrail Director decision for a teaching turn."""

    merged_pillar_map: dict[str, str]
    probe_counts: dict[str, int]
    analogy_asked: bool
    effective_stress_test_passed: bool
    next_directive: DirectorDirective
    target_pillar_index: int | None
    target_topic_hook: str | None
    student_hook: str | None
    student_analogy: dict[str, Any] | None
    ready_to_verify: bool
    has_solid_or_shaky: bool
    all_solid: bool
    covered_indices: list[int]
    missing_topic_hooks: list[str]


def compute_max_user_turns(total_pillars: int) -> int:
    """Compute bounded maximum user turns scaled to rubric pillar count."""
    return min(8, max(4, 2 * total_pillars))


def compute_missing_topic_hooks(
    pillar_map: dict[str, str],
    topic_hooks: list[str],
    total_pillars: int,
) -> list[str]:
    """Return neutral topic hooks for pillars still untouched or shaky."""
    missing: list[str] = []
    for i in range(total_pillars):
        if pillar_map.get(str(i), "untouched") in ("untouched", "shaky") and i < len(topic_hooks):
            missing.append(topic_hooks[i])
    return missing


def resolve_comprehension_stage(
    *,
    ready_to_verify: bool,
    student_stage: ComprehensionStage,
    user_turn_count: int,
) -> ComprehensionStage:
    """Clamp Student AI comprehension_stage against authoritative session readiness."""
    if ready_to_verify:
        return "ready_for_evaluation"
    if student_stage == "ready_for_evaluation":
        return "probing_mechanisms" if user_turn_count > 1 else "grasping_basics"
    return student_stage


def apply_director_guardrails(
    *,
    director: DirectorTurnPayload,
    total_pillars: int,
    topic_hooks: list[str],
    prior_verified_indices: list[int],
    existing_pillar_states: dict[str, str],
    probe_counts: dict[str, int],
    analogy_asked: bool,
    prior_stress_test_passed: bool,
    matched_prior_nodes: list[dict[str, Any]],
    user_content: str,
    user_turn_count: int,
    max_user_turns: int,
) -> GuardedDirectorDecision:
    """Apply deterministic pedagogical and epistemic isolation guardrails to Director output."""
    prior_set = set(prior_verified_indices)
    merged_pillar_map: dict[str, str] = {}
    for i in range(total_pillars):
        key = str(i)
        if i in prior_set:
            merged_pillar_map[key] = "previously_verified"
        else:
            prev_state = existing_pillar_states.get(key, "untouched")
            dir_state = director.pillar_states.get(key, "untouched")
            if dir_state == "previously_verified":
                dir_state = "solid"
            merged_pillar_map[key] = (
                dir_state
                if _PILLAR_RANK.get(dir_state, 0) >= _PILLAR_RANK.get(prev_state, 0)
                else prev_state
            )

    effective_stress_test_passed = bool(prior_stress_test_passed or director.stress_test_passed)
    next_directive: DirectorDirective = director.next_directive
    target_idx = director.target_pillar_index
    target_hook = director.target_topic_hook
    analogous_prior_node: dict[str, Any] | None = None
    next_probe_counts = dict(probe_counts)
    next_analogy_asked = analogy_asked

    if (
        target_idx is not None
        and 0 <= target_idx < total_pillars
        and next_directive in _STALL_ELIGIBLE_DIRECTIVES
    ):
        cnt = int(next_probe_counts.get(str(target_idx), 0))
        if cnt >= 2 or director.stalled_on_pillar:
            alt_idx = next(
                (
                    j
                    for j in range(total_pillars)
                    if j != target_idx
                    and merged_pillar_map.get(str(j), "untouched") in ("untouched", "shaky")
                    and int(next_probe_counts.get(str(j), 0)) < 2
                ),
                None,
            )
            if alt_idx is not None:
                next_directive = "PARK_STALLED_AND_MOVE_ON"
                target_idx = alt_idx
                target_hook = topic_hooks[alt_idx] if alt_idx < len(topic_hooks) else None
                next_probe_counts[str(alt_idx)] = int(next_probe_counts.get(str(alt_idx), 0)) + 1
            else:
                next_directive = "WRAP_UP_FOR_VERIFICATION"
                target_idx = None
                target_hook = None
        else:
            next_probe_counts[str(target_idx)] = cnt + 1

    has_solid_or_shaky = any(
        merged_pillar_map.get(str(i)) in ("solid", "shaky") for i in range(total_pillars)
    )
    all_solid = total_pillars > 0 and all(
        merged_pillar_map.get(str(i)) in ("solid", "previously_verified")
        for i in range(total_pillars)
    )

    if next_directive == "ASK_CROSS_CONCEPT_ANALOGY":
        if not next_analogy_asked and matched_prior_nodes and has_solid_or_shaky:
            next_analogy_asked = True
            matched_by_id = {str(n.get("id")): n for n in matched_prior_nodes}
            if director.referenced_prior_node_id in matched_by_id:
                analogous_prior_node = matched_by_id[director.referenced_prior_node_id]
            else:
                analogous_prior_node = matched_prior_nodes[0]
        else:
            next_directive = "ASK_COUNTERFACTUAL" if all_solid else "PROBE_MECHANISM_GAP"

    if all_solid and not effective_stress_test_passed and user_turn_count < max_user_turns:
        if matched_prior_nodes and not next_analogy_asked:
            next_directive = "ASK_CROSS_CONCEPT_ANALOGY"
            next_analogy_asked = True
            analogous_prior_node = matched_prior_nodes[0]
        else:
            next_directive = "ASK_COUNTERFACTUAL"

    ready_to_verify = (all_solid and effective_stress_test_passed) or (
        user_turn_count >= max_user_turns
    )
    if ready_to_verify:
        next_directive = "WRAP_UP_FOR_VERIFICATION"

    word_count = len(user_content.strip().split())
    if word_count < 6:
        if not ready_to_verify:
            next_directive = "PROBE_MECHANISM_GAP"
        target_hook = None
    elif next_directive == "NUDGE_MISSING_SCOPE" and (
        user_turn_count < 2 or not has_solid_or_shaky
    ):
        next_directive = "PROBE_MECHANISM_GAP"
        target_hook = None

    # Strict Epistemic Isolation:
    # - target_topic_hook ONLY passed when directive == "NUDGE_MISSING_SCOPE"
    # - analogous_prior_node ONLY passed when directive == "ASK_CROSS_CONCEPT_ANALOGY"
    student_hook = target_hook if next_directive == "NUDGE_MISSING_SCOPE" else None
    student_analogy = (
        analogous_prior_node if next_directive == "ASK_CROSS_CONCEPT_ANALOGY" else None
    )

    covered_indices = [
        i
        for i in range(total_pillars)
        if merged_pillar_map.get(str(i)) in ("solid", "previously_verified")
    ]
    missing_topic_hooks = compute_missing_topic_hooks(merged_pillar_map, topic_hooks, total_pillars)

    return GuardedDirectorDecision(
        merged_pillar_map=merged_pillar_map,
        probe_counts=next_probe_counts,
        analogy_asked=next_analogy_asked,
        effective_stress_test_passed=effective_stress_test_passed,
        next_directive=next_directive,
        target_pillar_index=target_idx,
        target_topic_hook=target_hook,
        student_hook=student_hook,
        student_analogy=student_analogy,
        ready_to_verify=ready_to_verify,
        has_solid_or_shaky=has_solid_or_shaky,
        all_solid=all_solid,
        covered_indices=covered_indices,
        missing_topic_hooks=missing_topic_hooks,
    )


__all__ = [
    "GuardedDirectorDecision",
    "apply_director_guardrails",
    "compute_max_user_turns",
    "compute_missing_topic_hooks",
    "resolve_comprehension_stage",
]
