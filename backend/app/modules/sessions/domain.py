"""Pure deterministic domain logic for Silent Director guardrails and session turns.

Contains zero FastAPI, SQLAlchemy, or network I/O dependencies.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, cast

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

_STAGE_RANK: dict[str, int] = {
    "confused": 0,
    "grasping_basics": 1,
    "probing_mechanisms": 2,
    "ready_for_evaluation": 3,
}

_STALL_ELIGIBLE_DIRECTIVES: frozenset[str] = frozenset(
    {"PROBE_MECHANISM_GAP", "CALL_OUT_JARGON", "NUDGE_MISSING_SCOPE"}
)

_SCOPE_META_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pat, re.IGNORECASE)
    for pat in (
        r"\bwhat(?:'s|\s+is|\s+else\s+is)?\s+left\b",
        r"\bwhat\s+(?:remains|is\s+remaining|else\s+remains)\b",
        r"\bwhat\s+else\b",
        r"\bwhat\s+(?:should|do)\s+i\s+(?:explain|cover|teach)\b",
        r"\bwhat\s+(?:haven't|have\s+not|have\s+i\s+not)\s+(?:i|we)\s+covered\b",
        r"\bwhat(?:'s|\s+is|\s+am\s+i)\s+(?:still\s+)?missing\b",
    )
)

_PUSHBACK_OR_DENIAL_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pat, re.IGNORECASE)
    for pat in (
        r"\bnever\s+(?:used|said|mentioned|brought\s+up)\b",
        r"\bdid(?:n't|\s+not)\s+(?:say|use|mention|bring\s+up)\b",
        r"\bwhere\s+(?:did|does)\b.{0,80}\bcome\s+from\b",
        r"\bwhat\s+the\s+(?:heck|hell)\b",
        r"\bwhat\s+are\s+you\s+talking\s+about\b",
        r"\bwhy\s+(?:are\s+you|did\s+you)\s+(?:asking|bringing\s+up|talking)\s+about\b",
        r"\byou\s+(?:made|brought)\s+(?:that|it)\s+up\b",
    )
)


@dataclass(frozen=True)
class GuardedDirectorDecision:
    """Authoritative post-guardrail Director decision for a teaching turn."""

    merged_pillar_map: dict[str, str]
    probe_counts: dict[str, int]
    analogy_asked: bool
    stress_test_asked: bool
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
    grounded_jargon: list[str]
    repair_note: str | None
    call_out_jargon_count: int


def _contains_whole_term(text: str, term: str) -> bool:
    clean = term.strip()
    if not clean or not text:
        return False
    pattern = rf"(?<!\w){re.escape(clean)}(?!\w)"
    return re.search(pattern, text, re.IGNORECASE) is not None


def is_scope_meta_question(text: str) -> bool:
    """Detect whether the teacher is asking what topics or mechanisms remain."""
    cleaned = text.strip()
    if not cleaned:
        return False
    return any(pattern.search(cleaned) is not None for pattern in _SCOPE_META_PATTERNS)


def is_pushback_or_confusion(text: str) -> bool:
    """Detect explicit denial or conversational pushback against a prior Student turn."""
    cleaned = text.strip()
    if not cleaned:
        return False
    return any(pattern.search(cleaned) is not None for pattern in _PUSHBACK_OR_DENIAL_PATTERNS)


def _is_previously_accepted_by_student(
    term: str,
    prior_turns: Sequence[dict[str, Any]],
) -> bool:
    """Return True if term appeared in an earlier user turn and the following student turn did not flag it."""
    saw_user_with_term = False
    for turn in prior_turns:
        role = str(turn.get("role", ""))
        content = str(turn.get("content", ""))
        if role == "user":
            if _contains_whole_term(content, term):
                saw_user_with_term = True
        elif role == "student" and saw_user_with_term:
            raw_flagged = turn.get("flagged_jargon")
            flagged_items = (
                cast(Sequence[object], raw_flagged)
                if isinstance(raw_flagged, (list, tuple))
                else ()
            )
            flagged = {str(j).strip().lower() for j in flagged_items if str(j).strip()}
            if term not in flagged:
                return True
            saw_user_with_term = False
    return False


def filter_grounded_jargon(
    candidates: Sequence[str],
    teacher_text: str,
    prior_student_turns: Sequence[str],
    prior_user_turns: Sequence[str],
    prior_turns: Sequence[dict[str, Any]] = (),
) -> list[str]:
    """Keep only unresolved jargon actually introduced by the teacher in the current message."""
    if not candidates or is_pushback_or_confusion(teacher_text):
        return []

    prior_student_blob = "\n".join(prior_student_turns)
    prior_user_blob = "\n".join(prior_user_turns)
    grounded: list[str] = []
    seen: set[str] = set()

    for raw_term in candidates:
        term = raw_term.strip().lower()
        if not term or term in seen:
            continue
        if not _contains_whole_term(teacher_text, term):
            continue
        if _contains_whole_term(prior_student_blob, term) and not _contains_whole_term(
            prior_user_blob, term
        ):
            continue
        if prior_turns and _is_previously_accepted_by_student(term, prior_turns):
            continue
        seen.add(term)
        grounded.append(term)

    return grounded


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
    previous_stage: ComprehensionStage = "confused",
    covered_pillars_count: int = 0,
) -> ComprehensionStage:
    """Clamp Student AI comprehension_stage against authoritative readiness and monotonic floor."""
    if ready_to_verify:
        return "ready_for_evaluation"

    clamped_student: ComprehensionStage = (
        ("probing_mechanisms" if user_turn_count > 1 else "grasping_basics")
        if student_stage == "ready_for_evaluation"
        else student_stage
    )

    floor: ComprehensionStage = (
        "probing_mechanisms" if previous_stage == "ready_for_evaluation" else previous_stage
    )
    if covered_pillars_count > 0 and _STAGE_RANK.get(floor, 0) < _STAGE_RANK["grasping_basics"]:
        floor = "grasping_basics"

    return (
        clamped_student
        if _STAGE_RANK.get(clamped_student, 0) >= _STAGE_RANK.get(floor, 0)
        else floor
    )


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
    stress_test_asked: bool = False,
    prior_student_turns: Sequence[str] = (),
    prior_user_turns: Sequence[str] = (),
    prior_turns: Sequence[dict[str, Any]] = (),
    call_out_jargon_count: int = 0,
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

    missing_topic_hooks = compute_missing_topic_hooks(merged_pillar_map, topic_hooks, total_pillars)
    first_missing_idx = next(
        (
            i
            for i in range(total_pillars)
            if merged_pillar_map.get(str(i), "untouched") in ("untouched", "shaky")
            and i < len(topic_hooks)
        ),
        None,
    )
    first_missing_hook = topic_hooks[first_missing_idx] if first_missing_idx is not None else None

    effective_stress_test_passed = prior_stress_test_passed or (
        stress_test_asked and director.stress_test_passed
    )
    next_directive: DirectorDirective = director.next_directive
    target_idx = director.target_pillar_index
    target_hook = director.target_topic_hook
    analogous_prior_node: dict[str, Any] | None = None
    next_probe_counts = dict(probe_counts)
    next_analogy_asked = analogy_asked
    next_call_out_jargon_count = call_out_jargon_count
    repair_note: str | None = None

    grounded_jargon = filter_grounded_jargon(
        director.flagged_jargon,
        user_content,
        prior_student_turns,
        prior_user_turns,
        prior_turns=prior_turns,
    )
    is_resumed_session = len(prior_verified_indices) > 0
    scope_question = is_scope_meta_question(user_content)
    pushback = is_pushback_or_confusion(user_content)
    bypass_short_and_turn1_clamps = False

    if pushback:
        grounded_jargon = []
        repair_note = (
            "The teacher pushed back or expressed confusion about a term or analogy from a prior "
            "Student message. Calmly apologize briefly without repeating the disputed term or "
            "mirroring frustration, and invite them to explain in plain words"
        )
        if first_missing_hook:
            repair_note += f" (specifically regarding '{first_missing_hook}')."
            next_directive = "NUDGE_MISSING_SCOPE"
            target_idx = first_missing_idx
            target_hook = first_missing_hook
            bypass_short_and_turn1_clamps = True
        else:
            repair_note += "."
            next_directive = "PROBE_MECHANISM_GAP"
            target_hook = None
    elif scope_question and missing_topic_hooks and (user_turn_count >= 2 or is_resumed_session):
        grounded_jargon = []
        next_directive = "NUDGE_MISSING_SCOPE"
        target_idx = first_missing_idx
        target_hook = missing_topic_hooks[0]
        bypass_short_and_turn1_clamps = True
    elif next_directive == "CALL_OUT_JARGON" and not grounded_jargon:
        if missing_topic_hooks and (user_turn_count >= 2 or is_resumed_session):
            next_directive = "NUDGE_MISSING_SCOPE"
            target_idx = first_missing_idx
            target_hook = missing_topic_hooks[0]
        else:
            next_directive = "PROBE_MECHANISM_GAP"
            target_hook = None

    has_solid_or_shaky = any(
        merged_pillar_map.get(str(i)) in ("solid", "shaky") for i in range(total_pillars)
    )
    all_solid = total_pillars > 0 and all(
        merged_pillar_map.get(str(i)) in ("solid", "previously_verified")
        for i in range(total_pillars)
    )
    has_blocking_jargon = bool(grounded_jargon) and user_turn_count < max_user_turns

    if (
        has_blocking_jargon
        and next_directive != "CALL_OUT_JARGON"
        and next_call_out_jargon_count < 2
    ):
        next_directive = "CALL_OUT_JARGON"

    if next_directive == "CALL_OUT_JARGON":
        if next_call_out_jargon_count >= 2:
            alt_idx = next(
                (
                    j
                    for j in range(total_pillars)
                    if j != target_idx
                    and merged_pillar_map.get(str(j), "untouched") in ("untouched", "shaky")
                    and next_probe_counts.get(str(j), 0) < 2
                ),
                None,
            )
            if alt_idx is not None:
                next_directive = "PARK_STALLED_AND_MOVE_ON"
                target_idx = alt_idx
                target_hook = topic_hooks[alt_idx] if alt_idx < len(topic_hooks) else None
                next_probe_counts[str(alt_idx)] = next_probe_counts.get(str(alt_idx), 0) + 1
            elif missing_topic_hooks and (user_turn_count >= 2 or is_resumed_session):
                next_directive = "NUDGE_MISSING_SCOPE"
                target_idx = first_missing_idx
                target_hook = missing_topic_hooks[0]
            elif all_solid:
                next_directive = "ASK_COUNTERFACTUAL"
                target_idx = None
                target_hook = None
            else:
                next_directive = "PROBE_MECHANISM_GAP"
                target_idx = None
                target_hook = None
        else:
            next_call_out_jargon_count += 1

    if (
        not bypass_short_and_turn1_clamps
        and target_idx is not None
        and 0 <= target_idx < total_pillars
        and next_directive in _STALL_ELIGIBLE_DIRECTIVES
    ):
        cnt = next_probe_counts.get(str(target_idx), 0)
        if cnt >= 2 or director.stalled_on_pillar:
            alt_idx = next(
                (
                    j
                    for j in range(total_pillars)
                    if j != target_idx
                    and merged_pillar_map.get(str(j), "untouched") in ("untouched", "shaky")
                    and next_probe_counts.get(str(j), 0) < 2
                ),
                None,
            )
            if alt_idx is not None:
                next_directive = "PARK_STALLED_AND_MOVE_ON"
                target_idx = alt_idx
                target_hook = topic_hooks[alt_idx] if alt_idx < len(topic_hooks) else None
                next_probe_counts[str(alt_idx)] = next_probe_counts.get(str(alt_idx), 0) + 1
            elif not has_blocking_jargon:
                next_directive = "WRAP_UP_FOR_VERIFICATION"
                target_idx = None
                target_hook = None
            elif all_solid:
                next_directive = "ASK_COUNTERFACTUAL"
                target_idx = None
                target_hook = None
            else:
                next_directive = "PROBE_MECHANISM_GAP"
                target_idx = None
                target_hook = None
        else:
            next_probe_counts[str(target_idx)] = cnt + 1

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

    if (
        all_solid
        and not effective_stress_test_passed
        and user_turn_count < max_user_turns
        and next_directive not in ("ASK_CROSS_CONCEPT_ANALOGY", "CALL_OUT_JARGON")
    ):
        if matched_prior_nodes and not next_analogy_asked:
            next_directive = "ASK_CROSS_CONCEPT_ANALOGY"
            next_analogy_asked = True
            analogous_prior_node = matched_prior_nodes[0]
        else:
            next_directive = "ASK_COUNTERFACTUAL"

    ready_to_verify = (all_solid and effective_stress_test_passed and not has_blocking_jargon) or (
        user_turn_count >= max_user_turns
    )
    if ready_to_verify:
        next_directive = "WRAP_UP_FOR_VERIFICATION"
        grounded_jargon = []
    elif next_directive == "WRAP_UP_FOR_VERIFICATION":
        if has_blocking_jargon and next_call_out_jargon_count < 2:
            next_directive = "CALL_OUT_JARGON"
            next_call_out_jargon_count += 1
        elif missing_topic_hooks and (user_turn_count >= 2 or is_resumed_session):
            next_directive = "NUDGE_MISSING_SCOPE"
            target_idx = first_missing_idx
            target_hook = missing_topic_hooks[0]
        elif all_solid:
            next_directive = "ASK_COUNTERFACTUAL"
            target_idx = None
            target_hook = None
        else:
            next_directive = "PROBE_MECHANISM_GAP"
            target_idx = None
            target_hook = None

    word_count = len(user_content.strip().split())
    if not bypass_short_and_turn1_clamps:
        if word_count < 6:
            if not ready_to_verify:
                next_directive = "PROBE_MECHANISM_GAP"
            target_hook = None
        elif next_directive == "NUDGE_MISSING_SCOPE" and (
            (user_turn_count < 2 and not is_resumed_session)
            or (not has_solid_or_shaky and not is_resumed_session)
        ):
            next_directive = "PROBE_MECHANISM_GAP"
            target_hook = None

    next_stress_test_asked = stress_test_asked or next_directive in (
        "ASK_COUNTERFACTUAL",
        "ASK_CROSS_CONCEPT_ANALOGY",
    )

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

    return GuardedDirectorDecision(
        merged_pillar_map=merged_pillar_map,
        probe_counts=next_probe_counts,
        analogy_asked=next_analogy_asked,
        stress_test_asked=next_stress_test_asked,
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
        grounded_jargon=grounded_jargon,
        repair_note=repair_note,
        call_out_jargon_count=next_call_out_jargon_count,
    )


__all__ = [
    "GuardedDirectorDecision",
    "apply_director_guardrails",
    "compute_max_user_turns",
    "compute_missing_topic_hooks",
    "filter_grounded_jargon",
    "is_pushback_or_confusion",
    "is_scope_meta_question",
    "resolve_comprehension_stage",
]
