import pytest

from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.infrastructure.integrations.ai.prompts import (
    STUDENT_SYSTEM_PROMPT,
    build_student_turn_prompt,
)
from app.infrastructure.integrations.ai.rubric_fallback import generate_fallback_student_turn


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
    assert "MOVE A" in STUDENT_SYSTEM_PROMPT
    assert "MOVE B" in STUDENT_SYSTEM_PROMPT
    assert "MOVE C" in STUDENT_SYSTEM_PROMPT


def test_student_turn_flags_unexplained_jargon() -> None:
    target_jargon = ["quarantine", "pathogen", "antibodies"]
    turn = generate_fallback_student_turn(
        source_title="Epidemiology Basics",
        target_jargon=target_jargon,
        history=[],
        latest_user_explanation="If a person gets infected by a pathogen, they should be isolated.",
    )
    assert "pathogen" in turn.flagged_jargon
    assert "pathogen" in turn.reply
    assert "analogy" in turn.reply.lower() or "simpler words" in turn.reply.lower()
    assert turn.comprehension_stage == "confused"


def test_student_turn_advances_comprehension_stage() -> None:
    target_jargon = ["amortized", "big-o", "hash-collision"]

    # Turn 1: Clean explanation without jargon
    turn1 = generate_fallback_student_turn(
        source_title="Hash Tables",
        target_jargon=target_jargon,
        history=[],
        latest_user_explanation="A hash table is like a giant wall of numbered mailboxes where an item is placed in a box calculated from its name.",
    )
    assert turn1.flagged_jargon == []
    assert turn1.comprehension_stage == "grasping_basics"
    assert "how does the first step actually cause the next step" in turn1.reply.lower()

    # Turn 2: Second clean explanation explaining mechanism
    turn2 = generate_fallback_student_turn(
        source_title="Hash Tables",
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
    turn3 = generate_fallback_student_turn(
        source_title="Hash Tables",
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


@pytest.mark.asyncio
async def test_groq_client_generate_student_turn_offline() -> None:
    client = GroqClient(api_key=None)
    payload = await client.generate_student_turn(
        source_title="Photosynthesis",
        domain="science",
        target_jargon=["chlorophyll", "photolysis", "thylakoid"],
        history=[],
        latest_user_explanation="Plants use sunlight to break down water into hydrogen and oxygen.",
    )
    assert payload.comprehension_stage in [
        "confused",
        "grasping_basics",
        "probing_mechanisms",
        "ready_for_evaluation",
    ]
    assert len(payload.reply) > 10


@pytest.mark.asyncio
async def test_groq_client_transcribe_audio_offline() -> None:
    client = GroqClient(api_key=None)
    result = await client.transcribe_audio(
        audio_bytes=b"dummy-audio-bytes",
        filename="test.webm",
        content_type="audio/webm",
    )
    assert isinstance(result, str)
    assert len(result) > 0

