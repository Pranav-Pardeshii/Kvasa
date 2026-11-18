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

    prompt = build_student_turn_prompt(
        source_title=source_title,
        domain=domain,
        target_jargon=target_jargon,
        history=history,
        latest_user_explanation=latest_user_explanation,
    )

    # Epistemic isolation invariants:
    # 1. No full article content markdown exists in prompt
    # 2. No hidden rubric concepts / causal claims / misconceptions
    assert "core_concepts" not in prompt
    assert "causal_claims" not in prompt
    assert "common_misconceptions" not in prompt
    assert "<rubric>" not in prompt

    # 3. Proper sandboxing in XML tags
    assert "<jargon_watchlist>" in prompt
    assert "heartbeat" in prompt
    assert "split-brain" in prompt
    assert "<teacher_explanation>" in prompt
    assert latest_user_explanation in prompt
    assert "</teacher_explanation>" in prompt

    # 4. Anti-teacher persona guardrails in system prompt
    assert "NEVER lecture" in STUDENT_SYSTEM_PROMPT
    assert "ANTI-REPETITION RULE" in STUDENT_SYSTEM_PROMPT
    assert "VOICE STT TOLERANCE RULE" in STUDENT_SYSTEM_PROMPT
    assert "FINITE CLOSURE RULE" in STUDENT_SYSTEM_PROMPT
    assert "MOVE A" in STUDENT_SYSTEM_PROMPT
    assert "MOVE B" in STUDENT_SYSTEM_PROMPT
    assert "MOVE C" in STUDENT_SYSTEM_PROMPT
    assert "GREETING / LOW-EFFORT GUARD" in STUDENT_SYSTEM_PROMPT


def test_build_student_turn_prompt_resumed_pillars_and_voice_mode() -> None:
    prompt = build_student_turn_prompt(
        source_title="Database Storage",
        domain="tech",
        target_jargon=["wal", "b-tree"],
        history=[],
        latest_user_explanation="The log index tracks entry order before disk writes.",
        prior_mastered_concepts=["Operating Systems"],
        input_mode="voice",
        resumed_mastered_pillars=["Sequential disk writes guarantee crash recovery"],
    )

    assert "Input Mode: voice" in prompt
    assert "tolerate minor phonetic speech-to-text distortions" in prompt
    assert "<resumed_mastered_pillars>" in prompt
    assert "Sequential disk writes guarantee crash recovery" in prompt
    assert "Do not ask the teacher to re-explain these aspects" in prompt
    assert "<prior_mastered_concepts>" in prompt
    assert "Operating Systems" in prompt


async def test_student_turn_stt_tolerance_in_voice_mode() -> None:
    client = GroqClient(api_key="test-key", transport=create_mock_groq_transport())
    # In voice mode, "law index" is a phonetic distortion of "log index" and is NOT flagged as jargon
    turn = await client.generate_student_turn(
        source_title="Database Storage",
        domain="tech",
        target_jargon=["law index", "latency"],
        history=[],
        latest_user_explanation="We write records in sequential order to the law index so we never lose committed transactions.",
        input_mode="voice",
    )
    assert "law index" not in turn.flagged_jargon
    assert turn.comprehension_stage == "grasping_basics"


async def test_check_pillar_progress_clamps_indices() -> None:
    client = GroqClient(api_key="test-key", transport=create_mock_groq_transport())
    core_concepts = [
        "Pillar 0: Premise",
        "Pillar 1: Mechanism",
        "Pillar 2: Consequence",
    ]
    transcript = [
        {"role": "user", "content": "Here is my explanation of pillar 0 and 1."},
        {"role": "student", "content": "How does it work?"},
        {"role": "user", "content": "Here is more explanation of how it functions."},
    ]
    covered = await client.check_pillar_progress(core_concepts, transcript)
    assert isinstance(covered, list)
    for idx in covered:
        assert 0 <= idx < len(core_concepts)


async def test_student_turn_flags_unexplained_jargon_with_mock_transport() -> None:
    client = GroqClient(api_key="test-key", transport=create_mock_groq_transport())
    turn = await client.generate_student_turn(
        source_title="Epidemiology Basics",
        domain="science",
        target_jargon=["quarantine", "pathogen", "antibodies"],
        history=[],
        latest_user_explanation="If a person gets infected by a pathogen, they should be isolated from others immediately.",
    )
    assert "pathogen" in turn.flagged_jargon
    assert "pathogen" in turn.reply.lower()
    assert turn.comprehension_stage == "confused"


async def test_student_turn_advances_comprehension_stage_with_mock_transport() -> None:
    client = GroqClient(api_key="test-key", transport=create_mock_groq_transport())
    target_jargon = ["amortized", "big-o", "hash-collision"]

    # Turn 1: Clean explanation without jargon
    turn1 = await client.generate_student_turn(
        source_title="Hash Tables",
        domain="tech",
        target_jargon=target_jargon,
        history=[],
        latest_user_explanation="A hash table is like a giant wall of numbered mailboxes where an item is placed in a box calculated from its name.",
    )
    assert turn1.flagged_jargon == []
    assert turn1.comprehension_stage == "grasping_basics"

    # Turn 2: Second clean explanation explaining mechanism
    turn2 = await client.generate_student_turn(
        source_title="Hash Tables",
        domain="tech",
        target_jargon=target_jargon,
        history=[
            {"role": "student", "content": "Hi!"},
            {"role": "user", "content": "A hash table is like mailboxes."},
            {"role": "student", "content": "How does it work?"},
        ],
        latest_user_explanation="When you look up an item, a mathematical formula turns the key into an index instantly, taking you directly to the box.",
    )
    assert turn2.flagged_jargon == []
    assert turn2.comprehension_stage == "probing_mechanisms"

    # Turn 3: Third clean explanation covering edge cases
    turn3 = await client.generate_student_turn(
        source_title="Hash Tables",
        domain="tech",
        target_jargon=target_jargon,
        history=[
            {"role": "student", "content": "Hi!"},
            {"role": "user", "content": "A hash table is like mailboxes."},
            {"role": "student", "content": "How does it work?"},
            {"role": "user", "content": "A formula turns the key into an index instantly."},
            {"role": "student", "content": "What happens if there is an error?"},
        ],
        latest_user_explanation="If two keys land on the same mailbox, we chain them in a list or probe for the next open slot, keeping retrieval reliable.",
    )
    assert turn3.flagged_jargon == []
    assert turn3.comprehension_stage == "ready_for_evaluation"


async def test_student_turn_sanity_clamp_on_short_greetings() -> None:
    # Even if upstream LLM claimed ready_for_evaluation, client clamps < 6 words to confused
    def handler(req: httpx.Request) -> httpx.Response:
        import json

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
        latest_user_explanation="hi",  # Only 1 word!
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
    assert "APP_GROQ_API_KEY" in exc_info.value.message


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
    assert "upstream error" in exc_info.value.message.lower()
