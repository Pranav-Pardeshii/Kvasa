import json
import re
from collections.abc import AsyncIterator, Iterator

import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings, get_settings
from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.main import create_app


def create_mock_groq_transport() -> httpx.AsyncBaseTransport:
    async def handler(request: httpx.Request) -> httpx.Response:
        url_path = request.url.path

        # Handle STT audio transcription
        if "/audio/transcriptions" in url_path:
            return httpx.Response(
                200,
                json={"text": "Transcribed voice explanation of the core mechanism."},
                request=request,
            )

        # Handle Chat Completions
        if "/chat/completions" in url_path:
            try:
                body = json.loads(request.content.decode("utf-8"))
            except Exception:
                body = {}

            messages = body.get("messages", [])
            system_msg = next(
                (m.get("content", "") for m in messages if m.get("role") == "system"), ""
            )
            user_msg = next((m.get("content", "") for m in messages if m.get("role") == "user"), "")

            # 1. Judge Evaluation
            if (
                "principal epistemic judge" in system_msg.lower()
                or "<teaching_transcript>" in user_msg
            ):
                transcript_match = re.search(
                    r"<teaching_transcript>(.*?)</teaching_transcript>", user_msg, re.DOTALL
                )
                transcript = transcript_match.group(1) if transcript_match else ""
                teacher_lines = [
                    line.strip()[len("Teacher:") :].strip()
                    for line in transcript.splitlines()
                    if line.strip().startswith("Teacher:")
                ]
                combined_teacher_text = " ".join(teacher_lines)
                teacher_words = len(combined_teacher_text.split())

                causal_indicators = [
                    "because",
                    "therefore",
                    "causes",
                    "leads to",
                    "ensures",
                    "works by",
                    "by ",
                    "if ",
                ]
                has_causal = any(ind in combined_teacher_text.lower() for ind in causal_indicators)

                if (teacher_words >= 25 or has_causal) and teacher_words >= 15:
                    overall_score = 81
                    payload = {
                        "accuracy_score": 82,
                        "clarity_score": 80,
                        "jargon_simplicity_score": 85,
                        "completeness_score": 75,
                        "overall_score": overall_score,
                        "covered_points": [
                            "Core causal mechanism articulated",
                            "Operational constraints and invariants",
                        ],
                        "missed_points": ["Failure modes under rare edge-case scenarios"],
                        "feedback_summary": "Your explanation demonstrated clear causal reasoning in plain language. The core mechanism was well articulated.",
                    }
                else:
                    overall_score = 48
                    payload = {
                        "accuracy_score": 50,
                        "clarity_score": 45,
                        "jargon_simplicity_score": 40,
                        "completeness_score": 50,
                        "overall_score": overall_score,
                        "covered_points": ["Basic introduction"],
                        "missed_points": [
                            "Causal mechanism explanation",
                            "Plain-language definition of technical terms",
                        ],
                        "feedback_summary": "The explanation was too brief or relied on unexplained technical terminology. Focus on explaining the causal mechanism.",
                    }

                # Extract pillars and build per-pillar verdicts
                pillars_match = re.search(
                    r"Core Concepts Pillars \(evaluate each indexed pillar\):\s*(.*?)(?=\n\nCausal Claims:)",
                    user_msg,
                    re.DOTALL,
                )
                if not pillars_match:
                    pillars_match = re.search(
                        r"Core Concepts:\s*(.*?)(?=\n\nCausal Claims:)",
                        user_msg,
                        re.DOTALL,
                    )
                pillar_lines = []
                if pillars_match:
                    pillar_lines = [
                        line.strip() for line in pillars_match.group(1).splitlines() if line.strip()
                    ]

                pillar_verdicts = []
                for i, line in enumerate(pillar_lines):
                    clean_line = re.sub(r"^\[\d+\]\s*", "", line).lstrip("- ").strip()
                    status = (
                        "mastered" if overall_score >= 70 else ("partial" if i == 0 else "missed")
                    )
                    pillar_verdicts.append(
                        {
                            "pillar_index": i,
                            "pillar_name": clean_line,
                            "status": status,
                            "reason": f"Evaluated pillar {i} from teaching explanation.",
                        }
                    )
                payload["pillar_verdicts"] = pillar_verdicts

                return httpx.Response(
                    200,
                    json={"choices": [{"message": {"content": json.dumps(payload)}}]},
                    request=request,
                )

            # 2. Silent Pillar Progress Check
            if (
                "silent pillar progress" in system_msg.lower()
                or "<core_concept_pillars>" in user_msg
            ):
                pillars_match = re.search(
                    r"<core_concept_pillars>(.*?)</core_concept_pillars>", user_msg, re.DOTALL
                )
                pillars_text = pillars_match.group(1) if pillars_match else ""
                pillar_count = len([line for line in pillars_text.splitlines() if line.strip()])

                transcript_match = re.search(r"<transcript>(.*?)</transcript>", user_msg, re.DOTALL)
                transcript_text = transcript_match.group(1) if transcript_match else ""
                teacher_turn_count = len(re.findall(r"^Teacher:", transcript_text, re.MULTILINE))

                covered: list[int] = []
                if pillar_count > 0:
                    num_covered = min(pillar_count, max(1, teacher_turn_count))
                    covered = list(range(num_covered))

                payload = {"covered_indices": covered}
                return httpx.Response(
                    200,
                    json={"choices": [{"message": {"content": json.dumps(payload)}}]},
                    request=request,
                )

            # 3. Epistemic Student AI Turn
            if "curious student ai" in system_msg.lower() or "<teacher_explanation>" in user_msg:
                explanation_match = re.search(
                    r"<teacher_explanation>(.*?)</teacher_explanation>", user_msg, re.DOTALL
                )
                explanation = explanation_match.group(1).strip() if explanation_match else ""

                jargon_match = re.search(
                    r"<jargon_watchlist>\s*\[(.*?)\]\s*</jargon_watchlist>", user_msg, re.DOTALL
                )
                watchlist_raw = jargon_match.group(1) if jargon_match else ""
                target_jargon = [
                    term.strip().strip("\"'").lower()
                    for term in watchlist_raw.split(",")
                    if term.strip().strip("\"'")
                ]

                lower_explanation = explanation.lower()
                is_voice = "input mode: voice" in user_msg.lower()

                flagged = []
                for term in target_jargon:
                    pattern = r"\b" + re.escape(term) + r"\b"
                    if re.search(pattern, lower_explanation):
                        flagged.append(term)
                for term in ["paxos", "ballot"]:
                    if re.search(r"\b" + term + r"\b", lower_explanation) and term not in flagged:
                        flagged.append(term)

                # Voice STT tolerance: do not flag phonetic speech distortions as jargon
                if is_voice:
                    # Ignore common phonetic typos from jargon watchlist
                    distorted_terms = {"law index", "cash", "wrecked"}
                    flagged = [f for f in flagged if f not in distorted_terms]

                word_count = len(explanation.split())

                if word_count < 6:
                    reply = "Wait, could you explain what this concept means from the beginning in plain language?"
                    stage = "confused"
                elif flagged:
                    primary = flagged[0]
                    reply = f"Wait, you mentioned '{primary}', but what does that actually mean in simple everyday words?"
                    stage = "confused"
                else:
                    history_match = re.search(
                        r"Conversation History:\s*(.*?)(?=\nTeacher's Latest Message:)",
                        user_msg,
                        re.DOTALL,
                    )
                    history_text = history_match.group(1) if history_match else ""
                    teacher_turn_count = (
                        len(re.findall(r"^Teacher:", history_text, re.MULTILINE)) + 1
                    )

                    if teacher_turn_count <= 1:
                        reply = "Okay, I think I follow the broad idea, but how does the first step actually cause the next step?"
                        stage = "grasping_basics"
                    elif teacher_turn_count == 2:
                        reply = "Oh, so it works like a coordinated chain! What happens if one of the steps fails or gets delayed?"
                        stage = "probing_mechanisms"
                    else:
                        reply = "That makes a lot of sense now! The way you broke down the mechanism without using confusing buzzwords really helped it click for me. Ready for evaluation!"
                        stage = "ready_for_evaluation"

                payload = {
                    "reply": reply,
                    "flagged_jargon": flagged,
                    "comprehension_stage": stage,
                }
                return httpx.Response(
                    200,
                    json={"choices": [{"message": {"content": json.dumps(payload)}}]},
                    request=request,
                )

            # 3. Rubric Extraction
            if "rubric architect" in system_msg.lower() or "<article_title>" in user_msg:
                title_match = re.search(
                    r"<article_title>(.*?)</article_title>", user_msg, re.DOTALL
                )
                title = title_match.group(1).strip() if title_match else "Core System Concept"
                payload = {
                    "core_concepts": [
                        f"{title} establishes core causal mechanisms that govern system behavior.",
                        f"Fundamental constraints in {title} directly enable predictable outcomes.",
                        "Failure to account for invariants leads to system breakdown.",
                    ],
                    "causal_claims": [
                        f"When {title} operates -> invariants hold -> prevents catastrophic failure."
                    ],
                    "target_jargon": [
                        "invariant",
                        "mechanism",
                        "protocol",
                        "latency",
                        "durability",
                    ],
                    "common_misconceptions": [
                        f"Assuming {title} can be applied without understanding its prerequisites."
                    ],
                }
                return httpx.Response(
                    200,
                    json={"choices": [{"message": {"content": json.dumps(payload)}}]},
                    request=request,
                )

            # 4. Knowledge Graph Synthesis
            if (
                "knowledge graph synthesizer" in system_msg.lower()
                or "<candidate_past_nodes>" in user_msg
            ):
                candidate_ids = re.findall(r"- Node ID:\s*([0-9a-fA-F-]+)", user_msg)
                title_match = re.search(r"Newly Mastered Concept:\s*(.*?)\n", user_msg)
                new_title = title_match.group(1).strip() if title_match else "Concept"
                edges = []
                for cid in candidate_ids:
                    edges.append(
                        {
                            "target_node_id": cid,
                            "relation_type": "extends",
                            "explanation": f"{new_title} builds upon and extends the foundations of the earlier concept.",
                            "weight": 0.85,
                        }
                    )
                payload = {
                    "node_summary": f"{new_title} establishes core causal mechanisms and operational invariants.",
                    "edges": edges,
                }
                return httpx.Response(
                    200,
                    json={"choices": [{"message": {"content": json.dumps(payload)}}]},
                    request=request,
                )

        return httpx.Response(404, json={"error": "Not found in mock transport"}, request=request)

    return httpx.MockTransport(handler)


@pytest.fixture(autouse=True)
def configure_test_groq_environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("APP_GROQ_API_KEY", "test-groq-key")
    get_settings.cache_clear()
    monkeypatch.setattr(GroqClient, "_default_transport", create_mock_groq_transport())
    yield
    get_settings.cache_clear()


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    application = create_app(
        Settings(
            project_name="test-app",
            environment="test",
            database_url=None,
            cors_origins=[],
            supabase_url=None,
        )
    )
    async with application.router.lifespan_context(application):
        async with AsyncClient(
            transport=ASGITransport(app=application),
            base_url="http://test",
        ) as test_client:
            yield test_client
