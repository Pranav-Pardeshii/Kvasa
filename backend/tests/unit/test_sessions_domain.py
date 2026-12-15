"""Unit tests for pure deterministic Director guardrail logic in sessions.domain."""

from app.infrastructure.integrations.ai.rubric_fallback import DirectorTurnPayload
from app.modules.sessions.domain import (
    apply_director_guardrails,
    compute_max_user_turns,
    compute_missing_topic_hooks,
    resolve_comprehension_stage,
)


def test_short_greeting_and_turn_1_nudge_guardrails_withhold_topic_hook() -> None:
    director = DirectorTurnPayload(
        pillar_states={"0": "untouched", "1": "untouched"},
        next_directive="NUDGE_MISSING_SCOPE",
        target_pillar_index=0,
        target_topic_hook="preventing election ties",
    )

    greeting_decision = apply_director_guardrails(
        director=director,
        total_pillars=2,
        topic_hooks=["preventing election ties", "majority survival"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "untouched", "1": "untouched"},
        probe_counts={},
        analogy_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content="hi",
        user_turn_count=1,
        max_user_turns=4,
    )
    assert greeting_decision.next_directive == "PROBE_MECHANISM_GAP"
    assert greeting_decision.student_hook is None

    longer_turn_1 = apply_director_guardrails(
        director=director,
        total_pillars=2,
        topic_hooks=["preventing election ties", "majority survival"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "untouched", "1": "untouched"},
        probe_counts={},
        analogy_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content="I am going to start explaining how nodes coordinate writes.",
        user_turn_count=1,
        max_user_turns=4,
    )
    assert longer_turn_1.next_directive == "PROBE_MECHANISM_GAP"
    assert longer_turn_1.student_hook is None


def test_monotonic_pillar_merge_and_mandatory_counterfactual_gate() -> None:
    director = DirectorTurnPayload(
        pillar_states={"0": "shaky", "1": "solid"},
        stress_test_passed=False,
        next_directive="WRAP_UP_FOR_VERIFICATION",
    )
    decision = apply_director_guardrails(
        director=director,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "solid", "1": "untouched"},
        probe_counts={},
        analogy_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content="Clear plain-language explanation of the second mechanism.",
        user_turn_count=2,
        max_user_turns=4,
    )
    # Pillar 0 cannot regress from solid to shaky
    assert decision.merged_pillar_map == {"0": "solid", "1": "solid"}
    assert decision.all_solid is True
    assert decision.ready_to_verify is False
    assert decision.next_directive == "ASK_COUNTERFACTUAL"
    assert decision.student_hook is None


def test_stall_escape_parks_stalled_pillar_and_computes_missing_hooks() -> None:
    director = DirectorTurnPayload(
        pillar_states={"0": "shaky", "1": "untouched"},
        stalled_on_pillar=False,
        next_directive="PROBE_MECHANISM_GAP",
        target_pillar_index=0,
        target_topic_hook="hook 0",
    )
    decision = apply_director_guardrails(
        director=director,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "shaky", "1": "untouched"},
        probe_counts={"0": 2},
        analogy_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content="Still trying to explain the first part without clear causality.",
        user_turn_count=3,
        max_user_turns=6,
    )
    assert decision.next_directive == "PARK_STALLED_AND_MOVE_ON"
    assert decision.target_pillar_index == 1
    assert decision.probe_counts["1"] == 1
    assert decision.missing_topic_hooks == ["hook 0", "hook 1"]


def test_helpers_compute_turns_hooks_and_comprehension_stage() -> None:
    assert compute_max_user_turns(1) == 4
    assert compute_max_user_turns(3) == 6
    assert compute_max_user_turns(6) == 8
    assert compute_missing_topic_hooks({"0": "solid", "1": "untouched"}, ["h0", "h1"], 2) == ["h1"]
    assert (
        resolve_comprehension_stage(
            ready_to_verify=True,
            student_stage="probing_mechanisms",
            user_turn_count=2,
        )
        == "ready_for_evaluation"
    )
    assert (
        resolve_comprehension_stage(
            ready_to_verify=False,
            student_stage="ready_for_evaluation",
            user_turn_count=1,
        )
        == "grasping_basics"
    )
