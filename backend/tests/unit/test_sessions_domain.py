"""Unit tests for pure deterministic Director guardrail logic in sessions.domain."""

from app.infrastructure.integrations.ai.rubric_fallback import DirectorTurnPayload
from app.modules.sessions.domain import (
    apply_director_guardrails,
    compute_max_user_turns,
    compute_missing_topic_hooks,
    filter_grounded_jargon,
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


def test_resolve_comprehension_stage_enforces_monotonic_floor_and_preserves_turn1_greeting() -> (
    None
):
    # Turn 1 greeting with 0 covered pillars stays "confused"
    assert (
        resolve_comprehension_stage(
            ready_to_verify=False,
            student_stage="confused",
            user_turn_count=1,
            previous_stage="confused",
            covered_pillars_count=0,
        )
        == "confused"
    )

    # Meta-question / short reply after reaching probing_mechanisms cannot regress to confused
    assert (
        resolve_comprehension_stage(
            ready_to_verify=False,
            student_stage="confused",
            user_turn_count=3,
            previous_stage="probing_mechanisms",
            covered_pillars_count=0,
        )
        == "probing_mechanisms"
    )

    # Covering at least 1 pillar enforces at least grasping_basics even if student emits confused
    assert (
        resolve_comprehension_stage(
            ready_to_verify=False,
            student_stage="confused",
            user_turn_count=4,
            previous_stage="confused",
            covered_pillars_count=1,
        )
        == "grasping_basics"
    )

    # Prior ready_for_evaluation cannot remain ready_for_evaluation when ready_to_verify=False
    assert (
        resolve_comprehension_stage(
            ready_to_verify=False,
            student_stage="confused",
            user_turn_count=5,
            previous_stage="ready_for_evaluation",
            covered_pillars_count=2,
        )
        == "probing_mechanisms"
    )


def test_turn_1_all_solid_with_premature_stress_test_passed_is_clamped_when_not_asked() -> None:
    director = DirectorTurnPayload(
        pillar_states={"0": "solid", "1": "solid"},
        stress_test_passed=True,
        next_directive="WRAP_UP_FOR_VERIFICATION",
    )

    decision = apply_director_guardrails(
        director=director,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "untouched", "1": "untouched"},
        probe_counts={},
        analogy_asked=False,
        stress_test_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content=(
            "Complete explanation covering both mechanisms with causal reasoning on turn one."
        ),
        user_turn_count=1,
        max_user_turns=4,
    )

    assert decision.effective_stress_test_passed is False
    assert decision.ready_to_verify is False
    assert decision.next_directive == "ASK_COUNTERFACTUAL"
    assert decision.stress_test_asked is True


def test_turn_1_all_solid_with_matched_prior_node_emits_cross_concept_analogy() -> None:
    director = DirectorTurnPayload(
        pillar_states={"0": "solid", "1": "solid"},
        stress_test_passed=True,
        next_directive="WRAP_UP_FOR_VERIFICATION",
    )
    prior_node = {
        "id": "11111111-1111-1111-1111-111111111111",
        "concept_name": "Write-Ahead Logging",
        "summary": "Logs sequential mutations before updating memory.",
    }

    turn1 = apply_director_guardrails(
        director=director,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "untouched", "1": "untouched"},
        probe_counts={},
        analogy_asked=False,
        stress_test_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[prior_node],
        user_content="Plain-language causal explanation of both pillars on turn one.",
        user_turn_count=1,
        max_user_turns=4,
    )

    assert turn1.effective_stress_test_passed is False
    assert turn1.ready_to_verify is False
    assert turn1.next_directive == "ASK_CROSS_CONCEPT_ANALOGY"
    assert turn1.analogy_asked is True
    assert turn1.stress_test_asked is True
    assert turn1.student_analogy == prior_node

    # Turn 2: now that stress_test_asked=True from Turn 1, coherent defense unlocks verification
    turn2 = apply_director_guardrails(
        director=director,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states=turn1.merged_pillar_map,
        probe_counts=turn1.probe_counts,
        analogy_asked=turn1.analogy_asked,
        stress_test_asked=turn1.stress_test_asked,
        prior_stress_test_passed=turn1.effective_stress_test_passed,
        matched_prior_nodes=[prior_node],
        user_content="Both serialize sequential updates before committing state changes.",
        user_turn_count=2,
        max_user_turns=4,
    )

    assert turn2.effective_stress_test_passed is True
    assert turn2.ready_to_verify is True
    assert turn2.next_directive == "WRAP_UP_FOR_VERIFICATION"
    assert turn2.stress_test_asked is True


def test_director_chosen_cross_concept_analogy_is_not_overwritten_when_all_solid() -> None:
    prior_node = {
        "id": "11111111-1111-1111-1111-111111111111",
        "concept_name": "Write-Ahead Logging",
        "summary": "Logs sequential mutations before updating memory.",
    }
    director = DirectorTurnPayload(
        pillar_states={"0": "solid", "1": "solid"},
        stress_test_passed=False,
        next_directive="ASK_CROSS_CONCEPT_ANALOGY",
        referenced_prior_node_id="11111111-1111-1111-1111-111111111111",
    )

    decision = apply_director_guardrails(
        director=director,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "untouched", "1": "untouched"},
        probe_counts={},
        analogy_asked=False,
        stress_test_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[prior_node],
        user_content="Clear plain-language causal explanation of both pillars.",
        user_turn_count=1,
        max_user_turns=4,
    )

    assert decision.next_directive == "ASK_CROSS_CONCEPT_ANALOGY"
    assert decision.student_analogy == prior_node
    assert decision.stress_test_asked is True


def test_filter_grounded_jargon_and_call_out_override_on_hallucination_or_denial() -> None:
    # (a) Hallucinated term absent from teacher_text is dropped
    assert filter_grounded_jargon(
        ["feedback loop", "quorum"],
        "Servers vote to commit a write with a quorum.",
        prior_student_turns=[],
        prior_user_turns=[],
    ) == ["quorum"]

    # (b) Student-introduced term is never flagged even when quoted/denied by Teacher
    assert (
        filter_grounded_jargon(
            ["feedback loop", "thermostat"],
            "Wait, feedback loop? I never used a feedback loop or thermostat.",
            prior_student_turns=["So is it like a thermostat with a feedback loop?"],
            prior_user_turns=["Servers send regular check-ins."],
        )
        == []
    )

    # Guardrail overrides CALL_OUT_JARGON when grounded jargon is empty
    hallucinated_director = DirectorTurnPayload(
        pillar_states={"0": "previously_verified", "1": "untouched"},
        flagged_jargon=["feedback loop"],
        next_directive="CALL_OUT_JARGON",
        target_pillar_index=1,
        target_topic_hook="preventing election ties",
    )
    decision = apply_director_guardrails(
        director=hallucinated_director,
        total_pillars=2,
        topic_hooks=["identical replica state", "preventing election ties"],
        prior_verified_indices=[0],
        existing_pillar_states={"0": "previously_verified", "1": "untouched"},
        probe_counts={},
        analogy_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content="I never used a feedback loop.",
        user_turn_count=1,
        max_user_turns=4,
        prior_student_turns=["Is it like a feedback loop?"],
        prior_user_turns=[],
    )
    assert decision.grounded_jargon == []
    assert decision.next_directive == "NUDGE_MISSING_SCOPE"
    assert decision.student_hook == "preventing election ties"
    assert decision.repair_note is not None


def test_scope_meta_question_nudges_on_resumed_session_while_fresh_turn1_greeting_stays_closed() -> (
    None
):
    director = DirectorTurnPayload(
        pillar_states={"0": "untouched", "1": "untouched"},
        next_directive="PROBE_MECHANISM_GAP",
        target_pillar_index=0,
    )

    # Fresh session Turn 1 greeting ("hi") must still block topic hooks
    fresh_turn1 = apply_director_guardrails(
        director=director,
        total_pillars=2,
        topic_hooks=["identical replica state", "preventing election ties"],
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
    assert fresh_turn1.next_directive == "PROBE_MECHANISM_GAP"
    assert fresh_turn1.student_hook is None

    # Resumed session "What is left to explain?" (<6 words) routes to NUDGE_MISSING_SCOPE
    resumed_scope = apply_director_guardrails(
        director=DirectorTurnPayload(
            pillar_states={"0": "previously_verified", "1": "untouched"},
            next_directive="PROBE_MECHANISM_GAP",
        ),
        total_pillars=2,
        topic_hooks=["identical replica state", "preventing election ties"],
        prior_verified_indices=[0],
        existing_pillar_states={"0": "previously_verified", "1": "untouched"},
        probe_counts={},
        analogy_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content="What is left to explain?",
        user_turn_count=1,
        max_user_turns=4,
    )
    assert resumed_scope.next_directive == "NUDGE_MISSING_SCOPE"
    assert resumed_scope.student_hook == "preventing election ties"


def test_pushback_sets_repair_note_clears_jargon_and_caps_call_out_jargon_loops() -> None:
    pushback_decision = apply_director_guardrails(
        director=DirectorTurnPayload(
            pillar_states={"0": "previously_verified", "1": "untouched"},
            flagged_jargon=["thermostat"],
            next_directive="CALL_OUT_JARGON",
            target_pillar_index=None,
        ),
        total_pillars=2,
        topic_hooks=["identical replica state", "preventing election ties"],
        prior_verified_indices=[0],
        existing_pillar_states={"0": "previously_verified", "1": "untouched"},
        probe_counts={},
        analogy_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content="From where does this thermostat come from?",
        user_turn_count=2,
        max_user_turns=4,
        prior_student_turns=["Wait, is it like a thermostat?"],
        prior_user_turns=["What is left to explain?"],
    )
    assert pushback_decision.grounded_jargon == []
    assert pushback_decision.repair_note is not None
    assert pushback_decision.next_directive == "NUDGE_MISSING_SCOPE"
    assert pushback_decision.student_hook == "preventing election ties"

    # CALL_OUT_JARGON with target_pillar_index=None cannot loop more than twice
    repeated_director = DirectorTurnPayload(
        pillar_states={"0": "shaky", "1": "untouched"},
        flagged_jargon=["quorum"],
        next_directive="CALL_OUT_JARGON",
        target_pillar_index=None,
    )
    t1 = apply_director_guardrails(
        director=repeated_director,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "shaky", "1": "untouched"},
        probe_counts={},
        analogy_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content="A quorum is needed before committing.",
        user_turn_count=1,
        max_user_turns=6,
    )
    assert t1.next_directive == "CALL_OUT_JARGON"
    assert t1.call_out_jargon_count == 1

    t2 = apply_director_guardrails(
        director=repeated_director,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states=t1.merged_pillar_map,
        probe_counts=t1.probe_counts,
        analogy_asked=t1.analogy_asked,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content="Still talking about a quorum before committing changes.",
        user_turn_count=2,
        max_user_turns=6,
        call_out_jargon_count=t1.call_out_jargon_count,
    )
    assert t2.next_directive == "CALL_OUT_JARGON"
    assert t2.call_out_jargon_count == 2

    t3 = apply_director_guardrails(
        director=repeated_director,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states=t2.merged_pillar_map,
        probe_counts=t2.probe_counts,
        analogy_asked=t2.analogy_asked,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content="Quorum again without explaining what it actually means.",
        user_turn_count=3,
        max_user_turns=6,
        call_out_jargon_count=t2.call_out_jargon_count,
    )
    assert t3.next_directive != "CALL_OUT_JARGON"
    assert t3.next_directive == "PARK_STALLED_AND_MOVE_ON"


def test_filter_grounded_jargon_excludes_previously_accepted_term() -> None:
    accepted_history = [
        {"role": "student", "content": "How do vaccines work?", "flagged_jargon": []},
        {
            "role": "user",
            "content": "During incubation, the weakened pathogen multiplies slowly before symptoms appear.",
            "flagged_jargon": [],
        },
        {
            "role": "student",
            "content": "Got it, so during incubation it multiplies quietly! What happens next?",
            "flagged_jargon": [],
        },
    ]
    assert (
        filter_grounded_jargon(
            ["incubation"],
            "After the incubation phase, immune memory responds quickly.",
            prior_student_turns=[t["content"] for t in accepted_history if t["role"] == "student"],
            prior_user_turns=[t["content"] for t in accepted_history if t["role"] == "user"],
            prior_turns=accepted_history,
        )
        == []
    )

    # If the prior student turn DID flag "incubation", it is not yet accepted and stays flaggable
    unaccepted_history = [
        {"role": "student", "content": "How do vaccines work?", "flagged_jargon": []},
        {
            "role": "user",
            "content": "During incubation, the virus spreads silently.",
            "flagged_jargon": [],
        },
        {
            "role": "student",
            "content": "Wait, what does incubation mean in plain words?",
            "flagged_jargon": ["incubation"],
        },
    ]
    assert filter_grounded_jargon(
        ["incubation"],
        "Well, incubation just starts before you feel sick.",
        prior_student_turns=[t["content"] for t in unaccepted_history if t["role"] == "student"],
        prior_user_turns=[t["content"] for t in unaccepted_history if t["role"] == "user"],
        prior_turns=unaccepted_history,
    ) == ["incubation"]


def test_jargon_blocks_premature_wrapup_and_wrapup_never_emits_flagged_jargon() -> None:
    director_with_jargon_and_wrapup = DirectorTurnPayload(
        pillar_states={"0": "solid", "1": "solid"},
        flagged_jargon=["quorum"],
        stress_test_passed=True,
        next_directive="WRAP_UP_FOR_VERIFICATION",
    )

    # Under turn budget with unresolved grounded jargon -> prefers CALL_OUT_JARGON, never wraps up
    blocked = apply_director_guardrails(
        director=director_with_jargon_and_wrapup,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "solid", "1": "solid"},
        probe_counts={},
        analogy_asked=False,
        stress_test_asked=True,
        prior_stress_test_passed=True,
        matched_prior_nodes=[],
        user_content="Commits succeed once a quorum agrees across the cluster.",
        user_turn_count=2,
        max_user_turns=6,
    )
    assert blocked.ready_to_verify is False
    assert blocked.next_directive == "CALL_OUT_JARGON"
    assert blocked.grounded_jargon == ["quorum"]

    # When jargon stall limit is already hit (2) under turn budget -> still must NOT wrap up
    stall_capped = apply_director_guardrails(
        director=director_with_jargon_and_wrapup,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "solid", "1": "solid"},
        probe_counts={},
        analogy_asked=False,
        stress_test_asked=True,
        prior_stress_test_passed=True,
        matched_prior_nodes=[],
        user_content="Commits still rely on a quorum to persist changes.",
        user_turn_count=3,
        max_user_turns=6,
        call_out_jargon_count=2,
    )
    assert stall_capped.ready_to_verify is False
    assert stall_capped.next_directive != "WRAP_UP_FOR_VERIFICATION"

    # When ready_to_verify / WRAP_UP_FOR_VERIFICATION fires (e.g. turn budget reached),
    # grounded_jargon is cleared so no flagged_jargon is emitted
    wrap_up = apply_director_guardrails(
        director=director_with_jargon_and_wrapup,
        total_pillars=2,
        topic_hooks=["hook 0", "hook 1"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "solid", "1": "solid"},
        probe_counts={},
        analogy_asked=False,
        stress_test_asked=True,
        prior_stress_test_passed=True,
        matched_prior_nodes=[],
        user_content="Commits succeed once a quorum agrees across the cluster.",
        user_turn_count=6,
        max_user_turns=6,
    )
    assert wrap_up.ready_to_verify is True
    assert wrap_up.next_directive == "WRAP_UP_FOR_VERIFICATION"
    assert wrap_up.grounded_jargon == []
