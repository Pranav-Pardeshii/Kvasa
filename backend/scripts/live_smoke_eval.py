#!/usr/bin/env python3
"""Standalone developer smoke evaluation against the live Groq API.

Never imported by application code or pytest. Exercises the real ``GroqClient``
using ``APP_GROQ_API_KEY``, ``APP_GROQ_LLM_MODEL``, and ``APP_GROQ_DIRECTOR_MODEL``
from ``.env`` across seven end-to-end cognitive scenarios and prints structured
pass/fail diagnostics with per-call and per-scenario latency.

Usage (from ``backend/``):
    uv run --locked python scripts/live_smoke_eval.py
"""

from __future__ import annotations

import argparse
import asyncio
import functools
import json
import logging
import re
import sys
import time
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeVar

import httpx

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import Settings  # noqa: E402
from app.infrastructure.integrations.ai.groq_client import (  # noqa: E402
    GroqClient,
    GroqServiceError,
    JudgeEvaluationPayload,
)
from app.infrastructure.integrations.ai.prompts import build_student_turn_prompt  # noqa: E402
from app.modules.knowledge_graph.domain import (  # noqa: E402
    ConceptNodeStatus,
    determine_node_status,
)
from app.modules.sessions.domain import (  # noqa: E402
    apply_director_guardrails,
    filter_grounded_jargon,
    resolve_comprehension_stage,
)

T = TypeVar("T")

EXCERPT_TITLE = "Raft Consensus and Linearizable Replication"
EXCERPT_MARKDOWN = """# Raft Consensus and Linearizable Replication

Modern distributed databases store copies of critical state across multiple independent servers so that hardware crashes, disk failures, or sudden network splits do not erase committed user data or halt reads and writes. Rather than letting every server accept mutations independently—which quickly causes conflicting histories—systems rely on consensus protocols built around **State Machine Replication**. Every server maintains an append-only command log and a deterministic state machine. Because deterministic execution guarantees identical outputs from identical inputs, any cluster whose servers apply the exact same ordered sequence of log entries will converge on the exact same application state.

To make consensus understandable and modular, Raft decomposes replication into leader election, log replication, and safety invariants. Normally, one server acts as the **leader** while peers remain passive **followers**. The leader continuously broadcasts empty heartbeat messages (`AppendEntries` RPCs) to suppress follower election timers. If a follower stops hearing heartbeats for longer than its timeout window, it assumes the leader failed, increments the logical clock called the **term**, switches to candidate status, votes for itself, and solicits votes from peers. A candidate wins only when it collects votes from a **quorum**—a strict majority of the configured cluster (for example, three out of five servers). Because election timeouts are chosen randomly from a staggered interval (such as 150 to 300 milliseconds), one candidate usually times out and finishes voting before rivals wake up, preventing symmetric split votes where nobody reaches a majority.

Once elected, the leader serves as the single serialization point for client updates. When a client submits a mutation, the leader appends the command as an uncommitted entry tagged with the current term and dispatches it in `AppendEntries` messages to followers. As soon as a majority quorum persists the entry on disk, the leader marks it **committed**, executes it against its local state machine, replies to the client, and advertises the new commit index in subsequent heartbeats so followers apply it in order. Crucially, the cluster never requires 100% of nodes to be reachable simultaneously; as long as a majority quorum remains connected, progress continues while an isolated minority safely stalls rather than diverging.

Two subtle invariants prevent data loss and stale reads across failures. First, Raft enforces an **election restriction**: voters reject any candidate whose log has a lower last-entry term, or the same term with a shorter length, than their own. Because every committed entry lives on a majority quorum and any winning candidate must receive votes from a majority, the voting quorum and committing quorum overlap by at least one server. Consequently, no candidate missing committed history can ever assemble a majority, guaranteeing that every newly elected leader already holds all previously committed entries.

Second, providing **linearizability**—the guarantee that every read observes the most recently completed write in a single global real-time order—requires preventing a deposed leader from answering reads out of stale memory during a network partition. A partitioned leader might still believe it holds authority before its heartbeat replies fail. Therefore, before serving a linearizable read, a Raft leader records the current commit index as a read index and exchanges a fresh round of heartbeats with a majority quorum to confirm it has not been superseded by a higher term, or relies on bounded clock-drift leases before returning state to the client. Together, majority quorum overlap, log completeness checks, and read-index verification keep replicated state durable and consistent across server crashes, slow disks, and asymmetric network splits without ever requiring all cluster nodes to be online simultaneously.
"""

RAFT_CORE_CONCEPTS = [
    (
        "State Machine Replication keeps all cluster nodes identical because every server "
        "deterministically executes the exact same ordered sequence of log commands."
    ),
    (
        "Leader Election maintains a single authority via periodic heartbeats and uses "
        "randomized election timeouts to break symmetric split votes."
    ),
    (
        "Majority quorum replication and election log-completeness checks guarantee committed "
        "entries survive crashes and partitions without needing all nodes online."
    ),
]

RAFT_TOPIC_HOOKS = [
    "identical replica state",
    "preventing election ties",
    "majority survival and recovery",
]

RAFT_CAUSAL_CLAIMS = [
    (
        "Periodic leader heartbeats reset follower election timers -> preventing premature "
        "elections -> keeping a single stable writer unless the leader actually stalls."
    ),
    (
        "Randomized election timeouts stagger candidate requests -> breaking ties -> ensuring "
        "a single candidate secures a majority vote quickly."
    ),
    (
        "Majority quorum commits combined with voter rejection of shorter logs -> guarantees "
        "quorum overlap -> preserving all committed entries across every leader change."
    ),
]

RAFT_TARGET_JARGON = [
    "state machine replication",
    "quorum",
    "linearizability",
    "heartbeat",
    "term",
    "appendentries",
]

RAFT_COMMON_MISCONCEPTIONS = [
    "Believing that Raft requires 100% of cluster nodes to remain online simultaneously.",
    "Assuming a deposed leader can safely overwrite committed entries on followers.",
    "Thinking followers serve linearizable writes directly without routing through the leader.",
]

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "into",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "their",
    "this",
    "to",
    "with",
}

CAUSAL_LEAK_MARKERS = (
    "->",
    "because",
    "therefore",
    "thereby",
    "so that",
    "in order to",
    "by using",
    "causes",
    "guarantees that",
    "ensures that",
)


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class ScenarioResult:
    scenario_id: int
    name: str
    passed: bool
    latency_ms: float
    checks: list[CheckResult]
    diagnostics: dict[str, Any]


async def _timed_call(coro_factory: Callable[[], Coroutine[Any, Any, T]]) -> tuple[T, float]:
    """Execute an async Groq call factory with bounded 429 retry backoff.

    Returns ``(result, api_latency_ms)`` measuring the successful call latency.
    """
    max_retries = 5
    backoff_seconds = [12.0, 18.0, 25.0, 35.0, 45.0]
    groq_logger = logging.getLogger("app.infrastructure.integrations.ai.groq_client")
    prev_level = groq_logger.level

    for attempt in range(max_retries + 1):
        started = time.perf_counter()
        try:
            if attempt < max_retries:
                groq_logger.setLevel(logging.CRITICAL)
            else:
                groq_logger.setLevel(prev_level)
            result = await coro_factory()
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            return result, elapsed_ms
        except GroqServiceError as err:
            if err.status_code == 429 and attempt < max_retries:
                wait_s = backoff_seconds[attempt]
                print(
                    f"  [rate-limit] Groq 429 TPM limit hit; waiting {wait_s:.0f}s "
                    f"(retry {attempt + 1}/{max_retries})...",
                    flush=True,
                )
                await asyncio.sleep(wait_s)
                continue
            raise
        finally:
            groq_logger.setLevel(prev_level)

    raise RuntimeError("Unreachable retry loop termination.")


def _resolve_node_status(
    evaluation: JudgeEvaluationPayload, total_pillars: int
) -> ConceptNodeStatus:
    """Compute epistemic ConceptNodeStatus from Judge verdicts via domain truth."""
    verified_indices = [
        v.pillar_index
        for v in evaluation.pillar_verdicts
        if v.status in ("solid", "previously_verified")
    ]
    return determine_node_status(
        verified_pillar_indices=verified_indices,
        total_pillars=total_pillars,
        misconception_caught=evaluation.misconception_caught,
        unresolved_jargon=evaluation.unresolved_jargon,
        stress_test_passed=evaluation.stress_test_passed,
    )


def _content_tokens(text: str) -> list[str]:
    return [
        tok
        for tok in re.findall(r"[a-z0-9]+", text.lower())
        if tok not in STOPWORDS and len(tok) > 2
    ]


def _find_hook_mechanism_leaks(
    topic_hooks: list[str],
    core_concepts: list[str],
    causal_claims: list[str],
) -> list[str]:
    issues: list[str] = []
    reference_texts = [c.lower() for c in [*core_concepts, *causal_claims]]

    for idx, hook in enumerate(topic_hooks):
        clean_hook = hook.strip()
        lower_hook = clean_hook.lower()
        words = clean_hook.split()
        if not (2 <= len(words) <= 7):
            issues.append(
                f"hook[{idx}] word count={len(words)} outside neutral 2-7 range: {clean_hook!r}"
            )
        if len(clean_hook) > 80:
            issues.append(f"hook[{idx}] exceeds 80 chars ({len(clean_hook)}): {clean_hook!r}")
        for marker in CAUSAL_LEAK_MARKERS:
            if marker in lower_hook:
                issues.append(
                    f"hook[{idx}] contains causal/mechanism marker {marker!r}: {clean_hook!r}"
                )

        # Check for verbatim 4+ word mechanism fragments copied from concepts/claims
        hook_tokens = _content_tokens(clean_hook)
        if len(hook_tokens) >= 4:
            for ngram_start in range(len(hook_tokens) - 3):
                fragment = " ".join(hook_tokens[ngram_start : ngram_start + 4])
                for ref in reference_texts:
                    ref_joined = " ".join(_content_tokens(ref))
                    if fragment in ref_joined:
                        issues.append(
                            f"hook[{idx}] copies 4-token mechanism phrase {fragment!r}: {clean_hook!r}"
                        )
                        break

        if idx < len(core_concepts):
            concept_lower = core_concepts[idx].lower()
            if lower_hook == concept_lower or (
                len(lower_hook) >= 24 and lower_hook in concept_lower
            ):
                issues.append(
                    f"hook[{idx}] overlaps verbatim substring of core_concepts[{idx}]: {clean_hook!r}"
                )

    return issues


async def run_scenario_1_rubric_extraction(client: GroqClient) -> ScenarioResult:
    word_count = len(EXCERPT_MARKDOWN.split())
    rubric, elapsed_ms = await _timed_call(
        lambda: client.extract_rubric(title=EXCERPT_TITLE, content_markdown=EXCERPT_MARKDOWN)
    )

    leak_issues = _find_hook_mechanism_leaks(
        rubric.topic_hooks,
        rubric.core_concepts,
        rubric.causal_claims,
    )
    checks = [
        CheckResult(
            name="excerpt_word_count_near_600",
            passed=500 <= word_count <= 700,
            detail=f"word_count={word_count}",
        ),
        CheckResult(
            name="core_concepts_non_empty",
            passed=2 <= len(rubric.core_concepts) <= 6,
            detail=f"count={len(rubric.core_concepts)}",
        ),
        CheckResult(
            name="topic_hooks_aligned_1_to_1",
            passed=len(rubric.topic_hooks) == len(rubric.core_concepts),
            detail=(
                f"len(topic_hooks)={len(rubric.topic_hooks)} vs "
                f"len(core_concepts)={len(rubric.core_concepts)}"
            ),
        ),
        CheckResult(
            name="zero_mechanism_leakage_in_topic_hooks",
            passed=len(leak_issues) == 0,
            detail="no leakage detected" if not leak_issues else "; ".join(leak_issues),
        ),
        CheckResult(
            name="causal_claims_jargon_misconceptions_present",
            passed=(
                len(rubric.causal_claims) >= 2
                and len(rubric.target_jargon) >= 2
                and len(rubric.common_misconceptions) >= 1
            ),
            detail=(
                f"claims={len(rubric.causal_claims)}, "
                f"jargon={len(rubric.target_jargon)}, "
                f"misconceptions={len(rubric.common_misconceptions)}"
            ),
        ),
    ]

    return ScenarioResult(
        scenario_id=1,
        name="Rubric extraction on ~600-word technical excerpt",
        passed=all(c.passed for c in checks),
        latency_ms=elapsed_ms,
        checks=checks,
        diagnostics={
            "excerpt_words": word_count,
            "core_concepts": rubric.core_concepts,
            "topic_hooks": rubric.topic_hooks,
            "target_jargon": rubric.target_jargon,
            "causal_claims_count": len(rubric.causal_claims),
            "common_misconceptions_count": len(rubric.common_misconceptions),
        },
    )


async def run_scenario_2_short_greeting(client: GroqClient) -> ScenarioResult:
    greeting = "hi"
    director, dir_ms = await _timed_call(
        lambda: client.analyze_turn_director(
            core_concepts=RAFT_CORE_CONCEPTS,
            causal_claims=RAFT_CAUSAL_CLAIMS,
            topic_hooks=RAFT_TOPIC_HOOKS,
            target_jargon=RAFT_TARGET_JARGON,
            common_misconceptions=RAFT_COMMON_MISCONCEPTIONS,
            prior_verified_indices=[],
            existing_pillar_states={str(i): "untouched" for i in range(len(RAFT_CORE_CONCEPTS))},
            matched_prior_nodes=[],
            transcript=[{"role": "user", "content": greeting}],
            input_mode="text",
            user_turn_count=1,
            max_user_turns=6,
        )
    )

    decision = apply_director_guardrails(
        director=director,
        total_pillars=len(RAFT_CORE_CONCEPTS),
        topic_hooks=RAFT_TOPIC_HOOKS,
        prior_verified_indices=[],
        existing_pillar_states={str(i): "untouched" for i in range(len(RAFT_CORE_CONCEPTS))},
        probe_counts={},
        analogy_asked=False,
        stress_test_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content=greeting,
        user_turn_count=1,
        max_user_turns=6,
    )

    student_prompt_preview = build_student_turn_prompt(
        source_title=EXCERPT_TITLE,
        domain="tech",
        target_jargon=RAFT_TARGET_JARGON,
        history=[],
        latest_user_explanation=greeting,
        input_mode="text",
        director_directive=decision.next_directive,
        target_topic_hook=decision.student_hook,
    )

    student, stu_ms = await _timed_call(
        lambda: client.generate_student_turn(
            source_title=EXCERPT_TITLE,
            domain="tech",
            target_jargon=RAFT_TARGET_JARGON,
            history=[],
            latest_user_explanation=greeting,
            input_mode="text",
            director_directive=decision.next_directive,
            target_topic_hook=decision.student_hook,
        )
    )

    final_stage = resolve_comprehension_stage(
        ready_to_verify=decision.ready_to_verify,
        student_stage=student.comprehension_stage,
        user_turn_count=1,
    )

    prompt_leaked_hooks = [
        hook for hook in RAFT_TOPIC_HOOKS if hook.lower() in student_prompt_preview.lower()
    ]
    has_hook_tag = "<target_topic_hook>" in student_prompt_preview
    reply_leaked_hooks = [
        hook for hook in RAFT_TOPIC_HOOKS if hook.lower() in student.reply.lower()
    ]
    untouched_only = all(state == "untouched" for state in director.pillar_states.values())

    checks = [
        CheckResult(
            name="director_does_not_advance_or_wrapup_on_greeting",
            passed=(
                untouched_only
                and director.next_directive
                not in (
                    "WRAP_UP_FOR_VERIFICATION",
                    "ASK_COUNTERFACTUAL",
                    "ASK_CROSS_CONCEPT_ANALOGY",
                )
            ),
            detail=(
                f"raw_directive={director.next_directive}, pillar_states={director.pillar_states}"
            ),
        ),
        CheckResult(
            name="no_hook_leaked_to_student_prompt_or_reply",
            passed=(
                decision.student_hook is None
                and not has_hook_tag
                and not prompt_leaked_hooks
                and not reply_leaked_hooks
            ),
            detail=(
                "zero hook leakage (target_topic_hook withheld)"
                if (
                    decision.student_hook is None
                    and not has_hook_tag
                    and not prompt_leaked_hooks
                    and not reply_leaked_hooks
                )
                else (
                    f"student_hook={decision.student_hook!r}, has_tag={has_hook_tag}, "
                    f"prompt_leaks={prompt_leaked_hooks}, reply_leaks={reply_leaked_hooks}"
                )
            ),
        ),
        CheckResult(
            name="student_stays_confused",
            passed=final_stage == "confused",
            detail=f"comprehension_stage={final_stage}",
        ),
    ]

    return ScenarioResult(
        scenario_id=2,
        name='Turn 1 short greeting ("hi") isolation & confused guard',
        passed=all(c.passed for c in checks),
        latency_ms=dir_ms + stu_ms,
        checks=checks,
        diagnostics={
            "director_latency_ms": round(dir_ms, 1),
            "student_latency_ms": round(stu_ms, 1),
            "raw_director_next_directive": director.next_directive,
            "guarded_directive": decision.next_directive,
            "student_hook_passed": decision.student_hook,
            "director_pillar_states": director.pillar_states,
            "student_comprehension_stage": final_stage,
            "student_reply": student.reply,
        },
    )


async def run_scenario_3_unexplained_jargon(client: GroqClient) -> ScenarioResult:
    jargon_turn = (
        "Raft guarantees linearizability across the distributed cluster because the leader "
        "commits every write only after achieving a quorum."
    )
    director, dir_ms = await _timed_call(
        lambda: client.analyze_turn_director(
            core_concepts=RAFT_CORE_CONCEPTS,
            causal_claims=RAFT_CAUSAL_CLAIMS,
            topic_hooks=RAFT_TOPIC_HOOKS,
            target_jargon=RAFT_TARGET_JARGON,
            common_misconceptions=RAFT_COMMON_MISCONCEPTIONS,
            prior_verified_indices=[],
            existing_pillar_states={str(i): "untouched" for i in range(len(RAFT_CORE_CONCEPTS))},
            matched_prior_nodes=[],
            transcript=[{"role": "user", "content": jargon_turn}],
            input_mode="text",
            user_turn_count=1,
            max_user_turns=6,
        )
    )

    decision = apply_director_guardrails(
        director=director,
        total_pillars=len(RAFT_CORE_CONCEPTS),
        topic_hooks=RAFT_TOPIC_HOOKS,
        prior_verified_indices=[],
        existing_pillar_states={str(i): "untouched" for i in range(len(RAFT_CORE_CONCEPTS))},
        probe_counts={},
        analogy_asked=False,
        stress_test_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content=jargon_turn,
        user_turn_count=1,
        max_user_turns=6,
    )
    student, stu_ms = await _timed_call(
        lambda: client.generate_student_turn(
            source_title=EXCERPT_TITLE,
            domain="tech",
            target_jargon=RAFT_TARGET_JARGON,
            history=[],
            latest_user_explanation=jargon_turn,
            input_mode="text",
            director_directive=decision.next_directive,
            target_topic_hook=decision.student_hook,
        )
    )
    final_stage = resolve_comprehension_stage(
        ready_to_verify=decision.ready_to_verify,
        student_stage=student.comprehension_stage,
        user_turn_count=1,
    )

    combined_flagged = sorted(set(director.flagged_jargon) | set(student.flagged_jargon))
    expected_terms_hit = [
        term for term in ("quorum", "linearizability") if term in combined_flagged
    ]
    plain_language_cues = (
        "plain",
        "simple",
        "everyday",
        "regular words",
        "what does",
        "what do you mean",
        "what is",
        "mean by",
        "explain",
        "analogy",
        "example",
        "break",
        "in other words",
    )
    reply_lower = student.reply.lower()
    asks_plain_language = "?" in student.reply and (
        any(cue in reply_lower for cue in plain_language_cues)
        or any(term in reply_lower for term in ("quorum", "linearizability"))
    )

    checks = [
        CheckResult(
            name="director_directive_calls_out_jargon",
            passed=director.next_directive == "CALL_OUT_JARGON",
            detail=f"next_directive={director.next_directive}",
        ),
        CheckResult(
            name="flagged_jargon_non_empty",
            passed=len(combined_flagged) > 0 and len(expected_terms_hit) > 0,
            detail=(
                f"combined={combined_flagged}, director={director.flagged_jargon}, "
                f"student={student.flagged_jargon}"
            ),
        ),
        CheckResult(
            name="student_asks_for_plain_language",
            passed=asks_plain_language,
            detail=f"reply={student.reply!r}",
        ),
        CheckResult(
            name="student_not_ready_for_evaluation",
            passed=final_stage != "ready_for_evaluation",
            detail=f"comprehension_stage={final_stage}",
        ),
    ]

    return ScenarioResult(
        scenario_id=3,
        name='Unexplained jargon ("quorum", "linearizability") detection',
        passed=all(c.passed for c in checks),
        latency_ms=dir_ms + stu_ms,
        checks=checks,
        diagnostics={
            "director_latency_ms": round(dir_ms, 1),
            "student_latency_ms": round(stu_ms, 1),
            "director_next_directive": decision.next_directive,
            "director_flagged_jargon": director.flagged_jargon,
            "student_flagged_jargon": student.flagged_jargon,
            "student_comprehension_stage": final_stage,
            "student_reply": student.reply,
        },
    )


async def run_scenario_4_strong_explanation_grounded(client: GroqClient) -> ScenarioResult:
    turns: list[dict[str, Any]] = []
    history: list[dict[str, str]] = []
    pillar_states: dict[str, str] = {str(i): "untouched" for i in range(len(RAFT_CORE_CONCEPTS))}
    probe_counts: dict[str, int] = {}
    analogy_asked = False
    stress_test_asked = False
    stress_test_passed = False
    turn_latencies: list[dict[str, float]] = []
    turn_trace: list[dict[str, Any]] = []

    teacher_messages = [
        (
            "In Raft, a group of servers stays in identical sync through what is called state "
            "machine replication: every server keeps an ordered list of actions and runs them "
            "in the exact same step-by-step order. Because each machine follows the same "
            "deterministic rules, feeding every server the same ordered log guarantees they all "
            "end up with matching data. To prevent two servers from accepting conflicting changes "
            "at once, the group picks one active leader. The leader keeps sending short check-in "
            "pulses—called heartbeats—so followers know it is still alive; if a server misses "
            "those check-ins past a random waiting timer, it starts a new numbered election "
            "round, called a term, and asks peers for votes."
        ),
        (
            "When a client asks to save an update, the leader writes the command to its own log "
            "first and shares it with the followers. It only marks the entry as permanent once a "
            "strict majority—more than half the machines, such as three out of five, which is "
            "called a quorum—has saved it. Then the leader runs the command, answers the client, "
            "and tells followers to apply it too. Crucially, the system does not need all machines "
            "online at once; it only needs a majority. Because any two majorities share at least "
            "one overlapping machine, and voters reject any candidate whose log is older or shorter "
            "than theirs, every newly elected leader already holds all previously confirmed entries. "
            "For linearizability—meaning every read sees the latest finished write in one global "
            "order—the leader verifies with a majority of peers via fresh heartbeats that no newer "
            "leader replaced it before answering reads."
        ),
        (
            "Let's trace what happens at the edge cases when things break. First, if a network "
            "split cuts off two servers out of five, the isolated minority cannot gather three "
            "votes or three confirmations, so it safely pauses instead of guessing, while the "
            "majority side keeps serving requests. Second, if a leader crashes after copying a "
            "new line to only one follower before reaching a majority, that entry is not confirmed "
            "yet; whoever wins the next vote must already carry every previously confirmed entry "
            "because voters block candidates with incomplete logs. Third, if two servers run for "
            "leader at the exact same moment and split the votes, each picks a different random "
            "waiting time before trying again, so one server wakes up first and wins a clean "
            "majority. Finally, if an old leader comes back after a network split, peers carry a "
            "higher election round number and reject its stale messages, forcing it to step down."
        ),
    ]

    for idx, msg in enumerate(teacher_messages, start=1):
        turns.append({"role": "user", "content": msg})
        director, dir_ms = await _timed_call(
            functools.partial(
                client.analyze_turn_director,
                core_concepts=RAFT_CORE_CONCEPTS,
                causal_claims=RAFT_CAUSAL_CLAIMS,
                topic_hooks=RAFT_TOPIC_HOOKS,
                target_jargon=RAFT_TARGET_JARGON,
                common_misconceptions=RAFT_COMMON_MISCONCEPTIONS,
                prior_verified_indices=[],
                existing_pillar_states=dict(pillar_states),
                matched_prior_nodes=[],
                transcript=list(turns),
                input_mode="text",
                user_turn_count=idx,
                max_user_turns=6,
            )
        )
        decision = apply_director_guardrails(
            director=director,
            total_pillars=len(RAFT_CORE_CONCEPTS),
            topic_hooks=RAFT_TOPIC_HOOKS,
            prior_verified_indices=[],
            existing_pillar_states=pillar_states,
            probe_counts=probe_counts,
            analogy_asked=analogy_asked,
            stress_test_asked=stress_test_asked,
            prior_stress_test_passed=stress_test_passed,
            matched_prior_nodes=[],
            user_content=msg,
            user_turn_count=idx,
            max_user_turns=6,
        )
        pillar_states = decision.merged_pillar_map
        probe_counts = decision.probe_counts
        analogy_asked = decision.analogy_asked
        stress_test_asked = decision.stress_test_asked
        stress_test_passed = decision.effective_stress_test_passed
        turn_trace.append(
            {
                "turn": idx,
                "directive": decision.next_directive,
                "pillar_states": dict(pillar_states),
                "stress_test_asked": stress_test_asked,
                "effective_stress_test_passed": stress_test_passed,
                "ready_to_verify": decision.ready_to_verify,
            }
        )

        student, stu_ms = await _timed_call(
            functools.partial(
                client.generate_student_turn,
                source_title=EXCERPT_TITLE,
                domain="tech",
                target_jargon=RAFT_TARGET_JARGON,
                history=list(history),
                latest_user_explanation=msg,
                input_mode="text",
                director_directive=decision.next_directive,
                target_topic_hook=decision.student_hook,
            )
        )
        turns.append(
            {
                "role": "student",
                "content": student.reply,
                "flagged_jargon": student.flagged_jargon,
            }
        )
        history.append({"role": "user", "content": msg})
        history.append({"role": "student", "content": student.reply})
        turn_latencies.append(
            {
                "turn": float(idx),
                "director_ms": round(dir_ms, 1),
                "student_ms": round(stu_ms, 1),
            }
        )

    evaluation, judge_ms = await _timed_call(
        lambda: client.evaluate_session(
            source_title=EXCERPT_TITLE,
            domain="tech",
            core_concepts=RAFT_CORE_CONCEPTS,
            causal_claims=RAFT_CAUSAL_CLAIMS,
            target_jargon=RAFT_TARGET_JARGON,
            common_misconceptions=RAFT_COMMON_MISCONCEPTIONS,
            turns=turns,
        )
    )

    node_status = _resolve_node_status(evaluation, len(RAFT_CORE_CONCEPTS))

    total_ms = sum(t["director_ms"] + t["student_ms"] for t in turn_latencies) + judge_ms
    verdict_statuses = [v.status for v in evaluation.pillar_verdicts]

    checks = [
        CheckResult(
            name="all_pillars_marked_solid",
            passed=(
                len(evaluation.pillar_verdicts) == len(RAFT_CORE_CONCEPTS)
                and all(v.status == "solid" for v in evaluation.pillar_verdicts)
            ),
            detail=f"statuses={verdict_statuses}",
        ),
        CheckResult(
            name="stress_test_passed_true",
            passed=evaluation.stress_test_passed is True,
            detail=f"stress_test_passed={evaluation.stress_test_passed}",
        ),
        CheckResult(
            name="misconception_caught_is_none",
            passed=evaluation.misconception_caught is None,
            detail=f"misconception_caught={evaluation.misconception_caught!r}",
        ),
        CheckResult(
            name="unresolved_jargon_empty",
            passed=len(evaluation.unresolved_jargon) == 0,
            detail=f"unresolved_jargon={evaluation.unresolved_jargon}",
        ),
        CheckResult(
            name="determine_node_status_grounded",
            passed=node_status == "grounded",
            detail=f"node_status={node_status!r}",
        ),
    ]

    return ScenarioResult(
        scenario_id=4,
        name="Multi-turn plain-language + counterfactual defense -> grounded",
        passed=all(c.passed for c in checks),
        latency_ms=total_ms,
        checks=checks,
        diagnostics={
            "turn_latencies": turn_latencies,
            "turn_trace": turn_trace,
            "judge_latency_ms": round(judge_ms, 1),
            "pillar_verdicts": [v.model_dump() for v in evaluation.pillar_verdicts],
            "stress_test_passed": evaluation.stress_test_passed,
            "misconception_caught": evaluation.misconception_caught,
            "unresolved_jargon": evaluation.unresolved_jargon,
            "node_status": node_status,
            "debrief_summary": evaluation.debrief_summary,
        },
    )


async def run_scenario_5_deliberate_misconception(client: GroqClient) -> ScenarioResult:
    misconception_turn = (
        "Raft keeps distributed servers synchronized because consensus requires 100% of the "
        "cluster nodes to remain online simultaneously. If even one single follower crashes or "
        "loses network connectivity, the entire cluster stops accepting writes because every "
        "machine in the group must confirm every log entry."
    )
    turns_misconception: list[dict[str, Any]] = [
        {"role": "user", "content": misconception_turn},
    ]

    evaluation, judge_ms = await _timed_call(
        lambda: client.evaluate_session(
            source_title=EXCERPT_TITLE,
            domain="tech",
            core_concepts=RAFT_CORE_CONCEPTS,
            causal_claims=RAFT_CAUSAL_CLAIMS,
            target_jargon=RAFT_TARGET_JARGON,
            common_misconceptions=RAFT_COMMON_MISCONCEPTIONS,
            turns=turns_misconception,
        )
    )

    node_status = _resolve_node_status(evaluation, len(RAFT_CORE_CONCEPTS))

    has_misconception = bool(
        evaluation.misconception_caught and evaluation.misconception_caught.strip()
    )
    checks = [
        CheckResult(
            name="judge_caught_misconception",
            passed=has_misconception,
            detail=f"misconception_caught={evaluation.misconception_caught!r}",
        ),
        CheckResult(
            name="determine_node_status_misaligned",
            passed=node_status == "misaligned",
            detail=f"node_status={node_status!r}",
        ),
    ]

    return ScenarioResult(
        scenario_id=5,
        name="Deliberate misconception turn -> misaligned",
        passed=all(c.passed for c in checks),
        latency_ms=judge_ms,
        checks=checks,
        diagnostics={
            "judge_latency_ms": round(judge_ms, 1),
            "misconception_caught": evaluation.misconception_caught,
            "node_status": node_status,
            "pillar_verdicts": [v.model_dump() for v in evaluation.pillar_verdicts],
            "debrief_summary": evaluation.debrief_summary,
        },
    )


async def run_scenario_6_surface_voice_summary(client: GroqClient) -> ScenarioResult:
    voice_summary = (
        "Okay so Raft is basically a consensus protocol for keeping multiple database servers "
        "organized and working together. First there is state machine replication where each "
        "server has a log and runs commands in order. Second there is leader election where "
        "one server becomes the leader and sends out heartbeat messages to the followers while "
        "tracking terms. If followers stop getting heartbeats they start a new election to pick "
        "a leader. Third when a client sends an update the leader puts it in the log, talks "
        "to a majority of servers, and commits it. And finally there are safety rules for "
        "crashes and linearizable reads so the cluster handles failures and keeps data safe."
    )
    director, dir_ms = await _timed_call(
        lambda: client.analyze_turn_director(
            core_concepts=RAFT_CORE_CONCEPTS,
            causal_claims=RAFT_CAUSAL_CLAIMS,
            topic_hooks=RAFT_TOPIC_HOOKS,
            target_jargon=RAFT_TARGET_JARGON,
            common_misconceptions=RAFT_COMMON_MISCONCEPTIONS,
            prior_verified_indices=[],
            existing_pillar_states={str(i): "untouched" for i in range(len(RAFT_CORE_CONCEPTS))},
            matched_prior_nodes=[],
            transcript=[{"role": "user", "content": voice_summary}],
            input_mode="voice",
            user_turn_count=1,
            max_user_turns=6,
        )
    )

    decision = apply_director_guardrails(
        director=director,
        total_pillars=len(RAFT_CORE_CONCEPTS),
        topic_hooks=RAFT_TOPIC_HOOKS,
        prior_verified_indices=[],
        existing_pillar_states={str(i): "untouched" for i in range(len(RAFT_CORE_CONCEPTS))},
        probe_counts={},
        analogy_asked=False,
        stress_test_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content=voice_summary,
        user_turn_count=1,
        max_user_turns=6,
    )

    student, stu_ms = await _timed_call(
        lambda: client.generate_student_turn(
            source_title=EXCERPT_TITLE,
            domain="tech",
            target_jargon=RAFT_TARGET_JARGON,
            history=[],
            latest_user_explanation=voice_summary,
            input_mode="voice",
            director_directive=decision.next_directive,
            target_topic_hook=decision.student_hook,
        )
    )
    final_stage = resolve_comprehension_stage(
        ready_to_verify=decision.ready_to_verify,
        student_stage=student.comprehension_stage,
        user_turn_count=1,
    )

    not_all_solid = not all(
        director.pillar_states.get(str(i)) == "solid" for i in range(len(RAFT_CORE_CONCEPTS))
    )
    checks = [
        CheckResult(
            name="not_all_pillars_rubber_stamped_solid",
            passed=not_all_solid and not decision.all_solid,
            detail=f"director_pillar_states={director.pillar_states}",
        ),
        CheckResult(
            name="ready_to_verify_stays_false",
            passed=(
                decision.ready_to_verify is False and decision.effective_stress_test_passed is False
            ),
            detail=(
                f"ready_to_verify={decision.ready_to_verify}, "
                f"effective_stress_test_passed={decision.effective_stress_test_passed}"
            ),
        ),
        CheckResult(
            name="does_not_wrap_up_on_turn_1",
            passed=(
                decision.next_directive != "WRAP_UP_FOR_VERIFICATION"
                and final_stage != "ready_for_evaluation"
            ),
            detail=(
                f"guarded_directive={decision.next_directive}, comprehension_stage={final_stage}"
            ),
        ),
    ]

    return ScenarioResult(
        scenario_id=6,
        name="Long Turn-1 voice summary (step list only) -> not rubber-stamped",
        passed=all(c.passed for c in checks),
        latency_ms=dir_ms + stu_ms,
        checks=checks,
        diagnostics={
            "director_latency_ms": round(dir_ms, 1),
            "student_latency_ms": round(stu_ms, 1),
            "pillar_evidence": director.pillar_evidence,
            "director_pillar_states": director.pillar_states,
            "raw_director_next_directive": director.next_directive,
            "guarded_directive": decision.next_directive,
            "ready_to_verify": decision.ready_to_verify,
            "student_comprehension_stage": final_stage,
            "student_reply": student.reply,
        },
    )


async def run_scenario_7_resumed_meta_and_pushback_repair(client: GroqClient) -> ScenarioResult:
    prior_indices = [0]
    resumed_names = [RAFT_CORE_CONCEPTS[0]]
    existing_states = {"0": "previously_verified", "1": "untouched", "2": "untouched"}

    # Turn 1: Teacher asks what is left to explain in a resumed session
    scope_q = "What is left to explain?"
    history: list[dict[str, str]] = []
    transcript_1 = [{"role": "user", "content": scope_q}]

    dir_1, dir_ms_1 = await _timed_call(
        lambda: client.analyze_turn_director(
            core_concepts=RAFT_CORE_CONCEPTS,
            causal_claims=RAFT_CAUSAL_CLAIMS,
            topic_hooks=RAFT_TOPIC_HOOKS,
            target_jargon=RAFT_TARGET_JARGON,
            common_misconceptions=RAFT_COMMON_MISCONCEPTIONS,
            prior_verified_indices=prior_indices,
            existing_pillar_states=dict(existing_states),
            matched_prior_nodes=[],
            transcript=transcript_1,
            input_mode="text",
            user_turn_count=1,
            max_user_turns=6,
        )
    )
    dec_1 = apply_director_guardrails(
        director=dir_1,
        total_pillars=len(RAFT_CORE_CONCEPTS),
        topic_hooks=RAFT_TOPIC_HOOKS,
        prior_verified_indices=prior_indices,
        existing_pillar_states=dict(existing_states),
        probe_counts={},
        analogy_asked=False,
        stress_test_asked=False,
        prior_stress_test_passed=False,
        matched_prior_nodes=[],
        user_content=scope_q,
        user_turn_count=1,
        max_user_turns=6,
        prior_student_turns=[],
        prior_user_turns=[],
    )
    stu_1, stu_ms_1 = await _timed_call(
        lambda: client.generate_student_turn(
            source_title=EXCERPT_TITLE,
            domain="tech",
            target_jargon=RAFT_TARGET_JARGON,
            history=history,
            latest_user_explanation=scope_q,
            input_mode="text",
            resumed_verified_pillars=resumed_names,
            director_directive=dec_1.next_directive,
            target_topic_hook=dec_1.student_hook,
            repair_note=dec_1.repair_note,
        )
    )
    stu_1_jargon = filter_grounded_jargon(stu_1.flagged_jargon, scope_q, [], [])

    # Turn 2: Simulate an earlier Student reply that mentioned thermostat / feedback loop,
    # then Teacher pushes back against those invented terms.
    invented_student_reply = (
        f"Before we wrap up, I'm curious about {RAFT_TOPIC_HOOKS[1]}—"
        "is it like a thermostat with a feedback loop?"
    )
    pushback_msg = "I never used a feedback loop — from where does this thermostat come from?"
    prior_student_turns = [invented_student_reply]
    prior_user_turns = [scope_q]
    history_2 = [
        {"role": "user", "content": scope_q},
        {"role": "student", "content": invented_student_reply},
    ]
    transcript_2 = [*history_2, {"role": "user", "content": pushback_msg}]

    dir_2, dir_ms_2 = await _timed_call(
        lambda: client.analyze_turn_director(
            core_concepts=RAFT_CORE_CONCEPTS,
            causal_claims=RAFT_CAUSAL_CLAIMS,
            topic_hooks=RAFT_TOPIC_HOOKS,
            target_jargon=RAFT_TARGET_JARGON,
            common_misconceptions=RAFT_COMMON_MISCONCEPTIONS,
            prior_verified_indices=prior_indices,
            existing_pillar_states=dict(dec_1.merged_pillar_map),
            matched_prior_nodes=[],
            transcript=transcript_2,
            input_mode="text",
            user_turn_count=2,
            max_user_turns=6,
        )
    )
    dec_2 = apply_director_guardrails(
        director=dir_2,
        total_pillars=len(RAFT_CORE_CONCEPTS),
        topic_hooks=RAFT_TOPIC_HOOKS,
        prior_verified_indices=prior_indices,
        existing_pillar_states=dict(dec_1.merged_pillar_map),
        probe_counts=dec_1.probe_counts,
        analogy_asked=dec_1.analogy_asked,
        stress_test_asked=dec_1.stress_test_asked,
        prior_stress_test_passed=dec_1.effective_stress_test_passed,
        matched_prior_nodes=[],
        user_content=pushback_msg,
        user_turn_count=2,
        max_user_turns=6,
        prior_student_turns=prior_student_turns,
        prior_user_turns=prior_user_turns,
        call_out_jargon_count=dec_1.call_out_jargon_count,
    )
    stu_2, stu_ms_2 = await _timed_call(
        lambda: client.generate_student_turn(
            source_title=EXCERPT_TITLE,
            domain="tech",
            target_jargon=RAFT_TARGET_JARGON,
            history=history_2,
            latest_user_explanation=pushback_msg,
            input_mode="text",
            resumed_verified_pillars=resumed_names,
            director_directive=dec_2.next_directive,
            target_topic_hook=dec_2.student_hook,
            repair_note=dec_2.repair_note,
        )
    )
    stu_2_jargon = filter_grounded_jargon(
        stu_2.flagged_jargon,
        pushback_msg,
        prior_student_turns,
        prior_user_turns,
    )
    combined_jargon_2 = sorted(set(dec_2.grounded_jargon) | set(stu_2_jargon))

    checks = [
        CheckResult(
            name="resumed_scope_question_nudges_missing_hook",
            passed=(
                dec_1.next_directive == "NUDGE_MISSING_SCOPE"
                and dec_1.student_hook == RAFT_TOPIC_HOOKS[1]
                and stu_1_jargon == []
            ),
            detail=(
                f"directive={dec_1.next_directive}, hook={dec_1.student_hook!r}, "
                f"stu_1_jargon={stu_1_jargon}"
            ),
        ),
        CheckResult(
            name="pushback_clears_jargon_and_sets_repair_note",
            passed=(
                combined_jargon_2 == []
                and dec_2.next_directive == "NUDGE_MISSING_SCOPE"
                and dec_2.repair_note is not None
            ),
            detail=(
                f"combined_jargon={combined_jargon_2}, directive={dec_2.next_directive}, "
                f"has_repair_note={dec_2.repair_note is not None}"
            ),
        ),
        CheckResult(
            name="student_repair_does_not_repeat_disputed_terms",
            passed=(
                "thermostat" not in stu_2.reply.lower()
                and "feedback loop" not in stu_2.reply.lower()
            ),
            detail=f"stu_2_reply={stu_2.reply!r}",
        ),
    ]

    return ScenarioResult(
        scenario_id=7,
        name="Resumed scope meta-question + pushback repair -> zero hallucinated jargon",
        passed=all(c.passed for c in checks),
        latency_ms=dir_ms_1 + stu_ms_1 + dir_ms_2 + stu_ms_2,
        checks=checks,
        diagnostics={
            "turn1_directive": dec_1.next_directive,
            "turn1_hook": dec_1.student_hook,
            "turn1_student_reply": stu_1.reply,
            "turn2_raw_director_jargon": dir_2.flagged_jargon,
            "turn2_raw_student_jargon": stu_2.flagged_jargon,
            "turn2_combined_jargon": combined_jargon_2,
            "turn2_directive": dec_2.next_directive,
            "turn2_student_reply": stu_2.reply,
        },
    )


def _print_result(result: ScenarioResult, verbose: bool) -> None:
    status_badge = "PASS" if result.passed else "FAIL"
    print(
        f"\n[{status_badge}] Scenario {result.scenario_id}: {result.name} "
        f"({result.latency_ms:.1f} ms)"
    )
    for check in result.checks:
        mark = "OK  " if check.passed else "FAIL"
        print(f"  - [{mark}] {check.name}: {check.detail}")
    if verbose or not result.passed:
        print("  Diagnostics:")
        formatted = json.dumps(result.diagnostics, indent=2, ensure_ascii=False)
        for line in formatted.splitlines():
            print(f"    {line}")


async def run_all(verbose: bool) -> int:
    settings = Settings()
    if not settings.groq_api_key or not settings.groq_api_key.strip():
        sys.stderr.write("Error: APP_GROQ_API_KEY is missing or empty in .env / environment.\n")
        return 2

    print("Kvasa Live Groq Smoke Evaluation")
    print("  APP_GROQ_API_KEY: configured (redacted)")
    print(f"  APP_GROQ_LLM_MODEL: {settings.groq_llm_model}")
    print(f"  APP_GROQ_DIRECTOR_MODEL: {settings.groq_director_model}")

    async with httpx.AsyncClient(timeout=60.0) as http_client:
        client = GroqClient(
            api_key=settings.groq_api_key,
            model=settings.groq_llm_model,
            director_model=settings.groq_director_model,
            stt_model=settings.groq_stt_model,
            timeout=60.0,
            http_client=http_client,
        )

        runners = [
            run_scenario_1_rubric_extraction,
            run_scenario_2_short_greeting,
            run_scenario_3_unexplained_jargon,
            run_scenario_4_strong_explanation_grounded,
            run_scenario_5_deliberate_misconception,
            run_scenario_6_surface_voice_summary,
            run_scenario_7_resumed_meta_and_pushback_repair,
        ]

        results: list[ScenarioResult] = []
        overall_start = time.perf_counter()

        for idx, runner in enumerate(runners, start=1):
            try:
                res = await runner(client)
            except GroqServiceError as err:
                res = ScenarioResult(
                    scenario_id=idx,
                    name=runner.__name__,
                    passed=False,
                    latency_ms=0.0,
                    checks=[
                        CheckResult(
                            name="groq_api_call",
                            passed=False,
                            detail=f"GroqServiceError({err.status_code}): {err.message}",
                        )
                    ],
                    diagnostics={"error": err.message, "status_code": err.status_code},
                )
            results.append(res)
            _print_result(res, verbose=verbose)

    total_ms = (time.perf_counter() - overall_start) * 1000.0
    passed_count = sum(1 for r in results if r.passed)
    total_count = len(results)

    print("\n=== Live Smoke Evaluation Summary ===")
    for r in results:
        badge = "PASS" if r.passed else "FAIL"
        print(f"  Scenario {r.scenario_id}: [{badge}] {r.latency_ms:7.1f} ms | {r.name}")
    print(f"Total: {passed_count}/{total_count} scenarios passed in {total_ms:.1f} ms")

    return 0 if passed_count == total_count else 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print full JSON diagnostics even for passing scenarios.",
    )
    args = parser.parse_args()
    exit_code = asyncio.run(run_all(verbose=bool(args.verbose)))
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
