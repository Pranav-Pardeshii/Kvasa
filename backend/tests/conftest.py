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

            # 1. Judge Evaluation (Zero-Percentage Epistemic Verification)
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
                student_lines = [
                    line.strip()[len("Student:") :].strip()
                    for line in transcript.splitlines()
                    if line.strip().startswith("Student:")
                ]
                combined_teacher_text = " ".join(teacher_lines)
                lower_teacher = combined_teacher_text.lower()
                teacher_words = len(combined_teacher_text.split())

                causal_indicators = [
                    "because",
                    "therefore",
                    "causes",
                    "leads to",
                    "ensures",
                    "works by",
                    "guarantees",
                    "if ",
                ]
                has_causal = any(ind in lower_teacher for ind in causal_indicators)

                # Extract prior_verified_indices
                prior_match = re.search(
                    r"<prior_verified_indices>(.*?)</prior_verified_indices>", user_msg, re.DOTALL
                )
                prior_text = prior_match.group(1) if prior_match else ""
                prior_verified_set = {int(m) for m in re.findall(r"-\s*\[(\d+)\]", prior_text)}

                # Extract pillars
                pillars_match = re.search(
                    r"Core Concepts Pillars \(evaluate each indexed pillar\):\s*(.*?)(?=\n\nCausal Claims:)",
                    user_msg,
                    re.DOTALL,
                )
                pillar_lines = []
                if pillars_match:
                    pillar_lines = [
                        line.strip() for line in pillars_match.group(1).splitlines() if line.strip()
                    ]

                # Check misconception / jargon / stress-test flags
                misconception_caught: str | None = None
                if any(
                    cue in lower_teacher
                    for cue in (
                        "100% of cluster",
                        "just a backup",
                        "overwrite committed entries",
                        "misconception",
                    )
                ):
                    misconception_caught = (
                        "Asserted a false causal claim about system guarantees without correction."
                    )

                unresolved_jargon: list[str] = []
                if "unresolved_jargon_crutch" in lower_teacher or (
                    "paxos" in lower_teacher
                    and "quorum" not in lower_teacher
                    and teacher_words < 15
                ):
                    unresolved_jargon = ["paxos"]

                is_strong = (teacher_words >= 15 and has_causal) or teacher_words >= 25
                stress_test_passed = (
                    is_strong
                    and not misconception_caught
                    and "unsure about edge case" not in lower_teacher
                )
                if (
                    any("what happens if" in s.lower() for s in student_lines)
                    and len(teacher_lines) >= 2
                ):
                    stress_test_passed = stress_test_passed or (teacher_words >= 15)

                pillar_verdicts = []
                for i, line in enumerate(pillar_lines):
                    clean_line = re.sub(r"^\[\d+\]\s*", "", line).lstrip("- ").strip()
                    if i in prior_verified_set:
                        pillar_verdicts.append(
                            {
                                "pillar_index": i,
                                "pillar_name": clean_line,
                                "status": "previously_verified",
                                "evidence_quote": None,
                                "gap_note": "Verified in an earlier teaching session.",
                            }
                        )
                    elif is_strong and not misconception_caught:
                        pillar_verdicts.append(
                            {
                                "pillar_index": i,
                                "pillar_name": clean_line,
                                "status": "solid",
                                "evidence_quote": combined_teacher_text[:100],
                                "gap_note": f"Clear plain-language explanation of pillar {i}.",
                            }
                        )
                    else:
                        pillar_verdicts.append(
                            {
                                "pillar_index": i,
                                "pillar_name": clean_line,
                                "status": "shaky" if i == 0 else "untouched",
                                "evidence_quote": None,
                                "gap_note": f"Missing causal mechanism for pillar {i}.",
                            }
                        )

                # Extract matched_prior_nodes referenced coherently
                matched_match = re.search(
                    r"<matched_prior_nodes>(.*?)</matched_prior_nodes>", user_msg, re.DOTALL
                )
                matched_text = matched_match.group(1) if matched_match else ""
                referenced_ids: list[str] = []
                for nid, cname in re.findall(
                    r"- ID:\s*([0-9a-fA-F-]+)\s*\|\s*Concept:\s*([^|]+)\|", matched_text
                ):
                    cname_words = [
                        w
                        for w in re.findall(r"[a-z]{4,}", cname.lower())
                        if w not in {"works", "core", "about"}
                    ]
                    if any(w in lower_teacher for w in cname_words) or "bridge" in lower_teacher:
                        referenced_ids.append(nid)

                if is_strong and not misconception_caught:
                    debrief = (
                        "Your explanation demonstrated clear causal reasoning in plain language. "
                        "The core mechanisms and edge-case constraints were coherently defended."
                    )
                else:
                    debrief = (
                        "The explanation was too brief or left key causal mechanisms unaddressed. "
                        "Focus on explaining how each step causes the next without relying on jargon."
                    )

                payload = {
                    "pillar_verdicts": pillar_verdicts,
                    "misconception_caught": misconception_caught,
                    "unresolved_jargon": unresolved_jargon,
                    "stress_test_passed": stress_test_passed,
                    "debrief_summary": debrief,
                    "referenced_prior_node_ids": referenced_ids,
                }
                return httpx.Response(
                    200,
                    json={"choices": [{"message": {"content": json.dumps(payload)}}]},
                    request=request,
                )

            # 2. Silent Pedagogical Director
            if (
                "silent pedagogical director" in system_msg.lower()
                or "<existing_pillar_states>" in user_msg
            ):
                concepts_match = re.search(
                    r"<core_concepts>(.*?)</core_concepts>", user_msg, re.DOTALL
                )
                concepts_lines = [
                    line.strip()
                    for line in (concepts_match.group(1) if concepts_match else "").splitlines()
                    if line.strip()
                ]
                num_pillars = len(concepts_lines)

                claims_match = re.search(
                    r"<causal_claims>(.*?)</causal_claims>", user_msg, re.DOTALL
                )
                causal_claims = [
                    line.lstrip("- ").strip()
                    for line in (claims_match.group(1) if claims_match else "").splitlines()
                    if line.strip() and line.strip() != "(None)"
                ]

                hooks_match = re.search(r"<topic_hooks>(.*?)</topic_hooks>", user_msg, re.DOTALL)
                hooks = [
                    re.sub(r"^\[\d+\]\s*", "", line.strip())
                    for line in (hooks_match.group(1) if hooks_match else "").splitlines()
                    if line.strip()
                ]

                prior_match = re.search(
                    r"<prior_verified_indices>(.*?)</prior_verified_indices>", user_msg, re.DOTALL
                )
                prior_raw = prior_match.group(1).strip() if prior_match else ""
                prior_set = (
                    {int(x.strip()) for x in prior_raw.split(",") if x.strip().isdigit()}
                    if prior_raw and prior_raw != "(None)"
                    else set()
                )

                jargon_match = re.search(
                    r"<jargon_watchlist>\s*\[(.*?)\]\s*</jargon_watchlist>", user_msg, re.DOTALL
                )
                watchlist_raw = jargon_match.group(1) if jargon_match else ""
                target_jargon = [
                    term.strip().strip("\"'").lower()
                    for term in watchlist_raw.split(",")
                    if term.strip().strip("\"'")
                ]

                transcript_match = re.search(r"<transcript>(.*?)</transcript>", user_msg, re.DOTALL)
                transcript_text = transcript_match.group(1) if transcript_match else ""
                teacher_lines = [
                    line.strip()[len("Teacher:") :].strip()
                    for line in transcript_text.splitlines()
                    if line.strip().startswith("Teacher:")
                ]
                student_lines = [
                    line.strip()[len("Student:") :].strip()
                    for line in transcript_text.splitlines()
                    if line.strip().startswith("Student:")
                ]
                latest_teacher = teacher_lines[-1] if teacher_lines else ""
                lower_latest = latest_teacher.lower()
                combined_teacher = " ".join(teacher_lines).lower()
                is_voice = "input mode: voice" in user_msg.lower()

                flagged: list[str] = []
                for term in target_jargon:
                    pattern = r"\b" + re.escape(term) + r"\b"
                    if re.search(pattern, lower_latest):
                        flagged.append(term)
                for term in ["paxos", "ballot"]:
                    if re.search(r"\b" + term + r"\b", lower_latest) and term not in flagged:
                        flagged.append(term)
                if is_voice:
                    distorted_terms = {"law index", "cash", "wrecked"}
                    flagged = [f for f in flagged if f not in distorted_terms]

                causal_indicators = [
                    "because",
                    "therefore",
                    "causes",
                    "leads to",
                    "ensures",
                    "works by",
                    "guarantees",
                ]
                has_causal = any(ind in combined_teacher for ind in causal_indicators)
                latest_words = len(latest_teacher.split())
                total_words = len(combined_teacher.split())

                matched_match = re.search(
                    r"<matched_prior_nodes>(.*?)</matched_prior_nodes>", user_msg, re.DOTALL
                )
                matched_text = matched_match.group(1) if matched_match else ""
                matched_ids = re.findall(r"- ID:\s*([0-9a-fA-F-]+)", matched_text)

                pillar_states: dict[str, str] = {}
                if latest_words < 6 or flagged:
                    for i in range(num_pillars):
                        pillar_states[str(i)] = (
                            "previously_verified" if i in prior_set else "untouched"
                        )
                elif total_words >= 20 and has_causal:
                    for i in range(num_pillars):
                        pillar_states[str(i)] = "previously_verified" if i in prior_set else "solid"
                else:
                    non_prior = [i for i in range(num_pillars) if i not in prior_set]
                    solid_target = min(len(non_prior), len(teacher_lines))
                    # Keep at least 1 pillar non-solid on turn 1 when explanation is brief (<20 words)
                    if len(non_prior) > 1 and total_words < 20 and len(teacher_lines) == 1:
                        solid_target = 1
                    for i in range(num_pillars):
                        if i in prior_set:
                            pillar_states[str(i)] = "previously_verified"
                        elif i in non_prior[:solid_target]:
                            pillar_states[str(i)] = "solid"
                        else:
                            pillar_states[str(i)] = "untouched"

                stress_test_passed = False
                if len(teacher_lines) >= 2 and any(
                    "what happens if" in s.lower() or "compare" in s.lower() for s in student_lines
                ):
                    stress_test_passed = True
                elif total_words >= 25 and has_causal and len(teacher_lines) >= 2:
                    stress_test_passed = True

                all_solid = num_pillars > 0 and all(
                    pillar_states.get(str(i)) in ("solid", "previously_verified")
                    for i in range(num_pillars)
                )
                first_open = next(
                    (
                        i
                        for i in range(num_pillars)
                        if pillar_states.get(str(i)) in ("untouched", "shaky")
                    ),
                    None,
                )

                suspected_misconception = None
                if "100% of cluster" in lower_latest or "just a backup" in lower_latest:
                    suspected_misconception = "Cluster availability does not require 100% of nodes."

                ref_prior_id = None
                if flagged:
                    next_directive = "CALL_OUT_JARGON"
                    target_idx = first_open
                elif all_solid and not stress_test_passed:
                    if matched_ids:
                        next_directive = "ASK_CROSS_CONCEPT_ANALOGY"
                        ref_prior_id = matched_ids[0]
                    else:
                        next_directive = "ASK_COUNTERFACTUAL"
                    target_idx = None
                elif all_solid and stress_test_passed:
                    next_directive = "WRAP_UP_FOR_VERIFICATION"
                    target_idx = None
                else:
                    next_directive = "PROBE_MECHANISM_GAP"
                    target_idx = first_open

                target_hook = (
                    hooks[target_idx]
                    if target_idx is not None and target_idx < len(hooks)
                    else None
                )
                pillar_evidence = {
                    str(i): (
                        causal_claims[i]
                        if i < len(causal_claims)
                        and pillar_states.get(str(i)) in ("solid", "previously_verified")
                        else (
                            "Explained causal mechanism."
                            if pillar_states.get(str(i)) in ("solid", "previously_verified")
                            else "not explained"
                        )
                    )
                    for i in range(num_pillars)
                }
                payload = {
                    "pillar_evidence": pillar_evidence,
                    "pillar_states": pillar_states,
                    "flagged_jargon": flagged,
                    "suspected_misconception": suspected_misconception,
                    "stress_test_passed": stress_test_passed,
                    "stalled_on_pillar": False,
                    "next_directive": next_directive,
                    "target_pillar_index": target_idx,
                    "target_topic_hook": target_hook,
                    "referenced_prior_node_id": ref_prior_id,
                }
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

                directive_match = re.search(
                    r"<director_directive>(.*?)</director_directive>", user_msg, re.DOTALL
                )
                directive = (
                    directive_match.group(1).strip() if directive_match else "PROBE_MECHANISM_GAP"
                )

                hook_match = re.search(
                    r"<target_topic_hook>(.*?)</target_topic_hook>", user_msg, re.DOTALL
                )
                hook = hook_match.group(1).strip() if hook_match else None

                analogy_match = re.search(
                    r"<analogous_prior_node>.*?Concept:\s*(.*?)\n", user_msg, re.DOTALL
                )
                analogy_name = analogy_match.group(1).strip() if analogy_match else None

                repair_match = re.search(r"<repair_note>(.*?)</repair_note>", user_msg, re.DOTALL)
                repair_note = repair_match.group(1).strip() if repair_match else None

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

                flagged: list[str] = []
                for term in target_jargon:
                    pattern = r"\b" + re.escape(term) + r"\b"
                    if re.search(pattern, lower_explanation):
                        flagged.append(term)
                for term in ["paxos", "ballot"]:
                    if re.search(r"\b" + term + r"\b", lower_explanation) and term not in flagged:
                        flagged.append(term)

                if is_voice:
                    distorted_terms = {"law index", "cash", "wrecked"}
                    flagged = [f for f in flagged if f not in distorted_terms]

                if repair_note:
                    flagged = []

                word_count = len(explanation.split())

                if repair_note and directive == "NUDGE_MISSING_SCOPE" and hook:
                    reply = f"Sorry for the confusion! Let's focus on {hook}—how would you explain that part in plain words?"
                    stage = "probing_mechanisms"
                elif repair_note:
                    reply = "Sorry for the confusion! Let's reset—could you continue explaining the mechanism in plain words?"
                    stage = "probing_mechanisms"
                elif directive == "NUDGE_MISSING_SCOPE" and hook:
                    reply = f"Before we wrap up, I'm still curious about {hook}—how does that part actually work?"
                    stage = "probing_mechanisms"
                elif word_count < 6:
                    reply = "Wait, could you explain what this concept means from the beginning in plain language?"
                    stage = "confused"
                elif flagged or directive == "CALL_OUT_JARGON":
                    primary = flagged[0] if flagged else "that technical term"
                    reply = f"Wait, you mentioned '{primary}', but what does that actually mean in simple everyday words?"
                    stage = "confused"
                elif directive == "ASK_CROSS_CONCEPT_ANALOGY" and analogy_name:
                    reply = f"Oh, that reminds me of {analogy_name}! How does this mechanism compare to {analogy_name}?"
                    stage = "probing_mechanisms"
                elif directive == "ASK_COUNTERFACTUAL":
                    reply = "Oh, so it works like a coordinated chain! What happens if one of the steps fails or gets delayed?"
                    stage = "probing_mechanisms"
                elif directive == "PARK_STALLED_AND_MOVE_ON":
                    reply = "Let's park that piece for a second—can you walk me through another part of how this works?"
                    stage = "probing_mechanisms"
                elif directive == "WRAP_UP_FOR_VERIFICATION":
                    reply = "That makes a lot of sense now! The way you broke down the mechanism without confusing buzzwords helped it click. Ready to Finish & Verify!"
                    stage = "ready_for_evaluation"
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
                    else:
                        reply = "Oh, so it works like a coordinated chain! What happens if one of the steps fails or gets delayed?"
                        stage = "probing_mechanisms"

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

            # 4. Semantic Concept Selector
            if "semantic concept selector" in system_msg.lower() or "<catalog_nodes>" in user_msg:
                target_domain_match = re.search(r"Domain:\s*(.*?)\n", user_msg)
                target_domain = (
                    target_domain_match.group(1).strip().lower() if target_domain_match else ""
                )
                max_match = re.search(r"Maximum Selections:\s*(\d+)", user_msg)
                max_results = int(max_match.group(1)) if max_match else 2

                catalog_match = re.search(
                    r"<catalog_nodes>(.*?)</catalog_nodes>", user_msg, re.DOTALL
                )
                catalog_text = catalog_match.group(1) if catalog_match else ""
                entries = re.findall(
                    r"- ID:\s*([0-9a-fA-F-]+)\s*\|\s*Concept:\s*([^|]+)\(Domain:\s*([^)]+)\)\s*\|\s*Summary:\s*(.+)",
                    catalog_text,
                )
                selected_ids: list[str] = []
                for nid, _cname, cdomain, _csum in entries:
                    if cdomain.strip().lower() == target_domain:
                        selected_ids.append(nid)
                        if len(selected_ids) >= max_results:
                            break
                payload = {"selected_node_ids": selected_ids}
                return httpx.Response(
                    200,
                    json={"choices": [{"message": {"content": json.dumps(payload)}}]},
                    request=request,
                )

            # 5. Rubric Extraction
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
                    "topic_hooks": [
                        "foundational mechanism",
                        "predictable constraints",
                        "failure boundaries",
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

            # 6. Knowledge Graph Synthesis
            if (
                "knowledge graph synthesizer" in system_msg.lower()
                or "<candidate_past_nodes>" in user_msg
            ):
                candidate_ids = re.findall(r"- Node ID:\s*([0-9a-fA-F-]+)", user_msg)
                title_match = re.search(r"Newly Grounded Concept:\s*(.*?)\n", user_msg)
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


async def _instant_test_sleep(_seconds: float) -> None:
    return None


@pytest.fixture(autouse=True)
def configure_test_groq_environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("APP_GROQ_API_KEY", "test-groq-key")
    get_settings.cache_clear()
    monkeypatch.setattr(GroqClient, "_default_transport", create_mock_groq_transport())
    monkeypatch.setattr(GroqClient, "_default_sleep", staticmethod(_instant_test_sleep))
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
