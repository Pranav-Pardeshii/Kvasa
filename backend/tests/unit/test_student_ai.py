import json

import httpx
import pytest

from app.infrastructure.integrations.ai.groq_client import GroqClient, GroqServiceError
from app.infrastructure.integrations.ai.prompts import (
    STUDENT_SYSTEM_PROMPT,
    build_student_turn_prompt,
)
from tests.conftest import create_mock_groq_transport


def test_build_student_turn_prompt_strict_epistemic_isolation() -> None:
    source_title = "Raft Consensus Algorithm"
    domain = "tech"
    target_jargon = ["heartbeat", "leader election", "split-brain"]
    history = [
        {"role": "student", "content": "Hi! What is Raft?"},
        {"role": "user", "content": "Raft is a consensus protocol for distributed systems."},
    ]
    latest_user_explanation = (
        "When the leader node fails, election timeouts trigger a new leader election."
    )

    # When directive != NUDGE_MISSING_SCOPE, target_topic_hook MUST NOT appear in prompt!
    # When directive != ASK_CROSS_CONCEPT_ANALOGY, analogous_prior_node MUST NOT appear!
    prompt = build_student_turn_prompt(
        source_title=source_title,
        domain=domain,
        target_jargon=target_jargon,
        history=history,
        latest_user_explanation=latest_user_explanation,
        director_directive="PROBE_MECHANISM_GAP",
        target_topic_hook="secret hook should not leak",
        analogous_prior_node={"concept_name": "Write-Ahead Logging", "summary": "Log first."},
    )

    assert "core_concepts" not in prompt
    assert "causal_claims" not in prompt
    assert "common_misconceptions" not in prompt
    assert "<rubric>" not in prompt
    assert "<target_topic_hook>" not in prompt
    assert "secret hook should not leak" not in prompt
    assert "<analogous_prior_node>" not in prompt
    assert "Write-Ahead Logging" not in prompt

    assert "<jargon_watchlist>" in prompt
    assert "heartbeat" in prompt
    assert "split-brain" in prompt
    assert "<teacher_explanation>" in prompt
    assert latest_user_explanation in prompt
    assert "<director_directive>\nPROBE_MECHANISM_GAP\n</director_directive>" in prompt

    assert "NEVER lecture" in STUDENT_SYSTEM_PROMPT
    assert "ANTI-REPETITION RULE" in STUDENT_SYSTEM_PROMPT
    assert "VOICE STT TOLERANCE RULE" in STUDENT_SYSTEM_PROMPT
    assert "FINITE CLOSURE RULE" in STUDENT_SYSTEM_PROMPT
    assert "GREETING / LOW-EFFORT GUARD" in STUDENT_SYSTEM_PROMPT


def test_build_student_turn_prompt_nudge_and_analogy_directives() -> None:
    nudge_prompt = build_student_turn_prompt(
        source_title="Raft Consensus",
        domain="tech",
        target_jargon=["quorum"],
        history=[],
        latest_user_explanation="",
        director_directive="NUDGE_MISSING_SCOPE",
        target_topic_hook="preventing election ties",
    )
    assert "<target_topic_hook>\npreventing election ties\n</target_topic_hook>" in nudge_prompt

    analogy_prompt = build_student_turn_prompt(
        source_title="Raft Consensus",
        domain="tech",
        target_jargon=["quorum"],
        history=[],
        latest_user_explanation="Nodes vote for a leader.",
        director_directive="ASK_CROSS_CONCEPT_ANALOGY",
        analogous_prior_node={
            "concept_name": "Write-Ahead Logging",
            "summary": "Flushes sequential logs before page updates.",
        },
    )
    assert "<analogous_prior_node>" in analogy_prompt
    assert "Write-Ahead Logging" in analogy_prompt
    assert "<target_topic_hook>" not in analogy_prompt


def test_build_student_turn_prompt_resumed_pillars_and_voice_mode() -> None:
    prompt = build_student_turn_prompt(
        source_title="Database Storage",
        domain="tech",
        target_jargon=["wal", "b-tree"],
        history=[],
        latest_user_explanation="The log index tracks entry order before disk writes.",
        input_mode="voice",
        resumed_verified_pillars=["Sequential disk writes guarantee crash recovery"],
        director_directive="PROBE_MECHANISM_GAP",
    )

    assert "Input Mode: voice" in prompt
    assert "tolerate minor phonetic speech-to-text distortions" in prompt
    assert "<resumed_verified_pillars>" in prompt
    assert "Sequential disk writes guarantee crash recovery" in prompt
    assert "Do not ask the teacher to re-explain these aspects" in prompt


async def test_student_turn_stt_tolerance_in_voice_mode() -> None:
    client = GroqClient(api_key="test-key", transport=create_mock_groq_transport())
    turn = await client.generate_student_turn(
        source_title="Database Storage",
        domain="tech",
        target_jargon=["law index", "latency"],
        history=[],
        latest_user_explanation="We write records in sequential order to the law index so we never lose committed transactions.",
        input_mode="voice",
        director_directive="PROBE_MECHANISM_GAP",
    )
    assert "law index" not in turn.flagged_jargon
    assert turn.comprehension_stage == "grasping_basics"


async def test_analyze_turn_director_returns_structured_state() -> None:
    client = GroqClient(api_key="test-key", transport=create_mock_groq_transport())
    director = await client.analyze_turn_director(
        core_concepts=[
            "Pillar 0: Sequential logs ensure durability.",
            "Pillar 1: Checkpoints bound recovery time.",
        ],
        topic_hooks=["log-first durability", "checkpoint truncation"],
        target_jargon=["wal", "checkpoint"],
        common_misconceptions=["WAL is just a backup"],
        prior_verified_indices=[],
        existing_pillar_states={"0": "untouched", "1": "untouched"},
        matched_prior_nodes=[],
        transcript=[
            {
                "role": "user",
                "content": (
                    "The database writes every change to an append-only log first because "
                    "sequential writes survive crashes without slowing down random disk pages."
                ),
            }
        ],
        input_mode="text",
        user_turn_count=1,
        max_user_turns=4,
    )
    assert director.pillar_states["0"] == "solid"
    assert director.next_directive in {
        "CALL_OUT_JARGON",
        "PROBE_MECHANISM_GAP",
        "ASK_COUNTERFACTUAL",
        "ASK_CROSS_CONCEPT_ANALOGY",
        "NUDGE_MISSING_SCOPE",
        "PARK_STALLED_AND_MOVE_ON",
        "WRAP_UP_FOR_VERIFICATION",
    }


async def test_student_turn_flags_unexplained_jargon_with_mock_transport() -> None:
    client = GroqClient(api_key="test-key", transport=create_mock_groq_transport())
    turn = await client.generate_student_turn(
        source_title="Epidemiology Basics",
        domain="science",
        target_jargon=["quarantine", "pathogen", "antibodies"],
        history=[],
        latest_user_explanation="If a person gets infected by a pathogen, they should be isolated from others immediately.",
        director_directive="CALL_OUT_JARGON",
    )
    assert "pathogen" in turn.flagged_jargon
    assert "pathogen" in turn.reply.lower()
    assert turn.comprehension_stage == "confused"


async def test_student_turn_executes_director_directives() -> None:
    client = GroqClient(api_key="test-key", transport=create_mock_groq_transport())
    target_jargon = ["amortized", "big-o"]

    turn1 = await client.generate_student_turn(
        source_title="Hash Tables",
        domain="tech",
        target_jargon=target_jargon,
        history=[],
        latest_user_explanation="A hash table is like a giant wall of numbered mailboxes where an item goes in a calculated slot.",
        director_directive="PROBE_MECHANISM_GAP",
    )
    assert turn1.comprehension_stage == "grasping_basics"

    turn2 = await client.generate_student_turn(
        source_title="Hash Tables",
        domain="tech",
        target_jargon=target_jargon,
        history=[{"role": "user", "content": "Mailboxes."}],
        latest_user_explanation="A formula maps the key directly to an index in constant steps.",
        director_directive="ASK_COUNTERFACTUAL",
    )
    assert turn2.comprehension_stage == "probing_mechanisms"
    assert "what happens if" in turn2.reply.lower()

    turn3 = await client.generate_student_turn(
        source_title="Hash Tables",
        domain="tech",
        target_jargon=target_jargon,
        history=[],
        latest_user_explanation="If two keys collide we chain them in a bucket list.",
        director_directive="WRAP_UP_FOR_VERIFICATION",
    )
    assert turn3.comprehension_stage == "ready_for_evaluation"


async def test_student_turn_sanity_clamp_on_short_greetings() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        data = {
            "reply": "I understand everything!",
            "flagged_jargon": [],
            "comprehension_stage": "ready_for_evaluation",
        }
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": json.dumps(data)}}]},
            request=req,
        )

    client = GroqClient(api_key="test-key", transport=httpx.MockTransport(handler))
    turn = await client.generate_student_turn(
        source_title="Distributed Systems",
        domain="tech",
        target_jargon=["quorum"],
        history=[],
        latest_user_explanation="hi",
    )
    assert turn.comprehension_stage == "confused"


async def test_student_turn_missing_api_key_raises_503() -> None:
    client = GroqClient(api_key=None)
    with pytest.raises(GroqServiceError) as exc_info:
        await client.generate_student_turn(
            source_title="Test",
            domain="tech",
            target_jargon=[],
            history=[],
            latest_user_explanation="Here is my explanation.",
        )
    assert exc_info.value.status_code == 503
    assert "APP_GROQ_API_KEY" in exc_info.value.message


async def test_transcribe_audio_with_mock_transport() -> None:
    client = GroqClient(api_key="test-key", transport=create_mock_groq_transport())
    result = await client.transcribe_audio(
        audio_bytes=b"dummy-audio-bytes",
        filename="test.webm",
        content_type="audio/webm",
    )
    assert result == "Transcribed voice explanation of the core mechanism."


async def test_transcribe_audio_missing_api_key_raises_503() -> None:
    client = GroqClient(api_key=None)
    with pytest.raises(GroqServiceError) as exc_info:
        await client.transcribe_audio(
            audio_bytes=b"dummy-audio-bytes",
            filename="test.webm",
            content_type="audio/webm",
        )
    assert exc_info.value.status_code == 503


async def test_transcribe_audio_upstream_error_raises_503() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(502, text="Bad Gateway", request=req)

    client = GroqClient(api_key="test-key", transport=httpx.MockTransport(handler))
    with pytest.raises(GroqServiceError) as exc_info:
        await client.transcribe_audio(
            audio_bytes=b"dummy-audio-bytes",
            filename="test.webm",
            content_type="audio/webm",
        )
    assert exc_info.value.status_code == 503
