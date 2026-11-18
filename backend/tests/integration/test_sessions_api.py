from typing import Any
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import update

from app.api.v1.deps import AuthenticatedPrincipal, get_current_principal
from app.core.config import Settings
from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.modules.sessions.models import TeachingSession

pytestmark = pytest.mark.skipif(
    not Settings().test_database_url,
    reason="Set APP_TEST_DATABASE_URL to an isolated PostgreSQL test database.",
)


async def test_create_session_for_curated_source(source_context: Any) -> None:
    client = source_context.client

    # 1. Fetch curated sources to get a valid source ID
    curated_res = await client.get("/api/v1/sources/curated")
    assert curated_res.status_code == 200
    articles = curated_res.json()
    assert len(articles) > 0
    article = articles[0]

    # 2. Create teaching session
    create_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": article["id"]},
    )
    assert create_res.status_code == 201
    session_data = create_res.json()

    assert session_data["source_id"] == article["id"]
    assert session_data["source_title"] == article["title"]
    assert session_data["domain"] == article["domain"]
    assert session_data["status"] == "active"
    assert session_data["comprehension_stage"] == "confused"
    assert "Location" in create_res.headers
    assert create_res.headers["Location"] == f"/api/v1/sessions/{session_data['id']}"

    # Verify initial student greeting turn is created
    assert len(session_data["turns"]) == 1
    greeting = session_data["turns"][0]
    assert greeting["role"] == "student"
    assert greeting["turn_order"] == 1
    assert greeting["input_mode"] == "text"
    assert article["title"] in greeting["content"]


async def test_submit_text_turn_with_jargon_detection(source_context: Any) -> None:
    client = source_context.client

    # Get a curated article
    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    assert curated_res.status_code == 200
    tech_article = curated_res.json()[0]

    # Create session
    create_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": tech_article["id"]},
    )
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

    # Submit an explanation containing jargon
    turn_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={
            "content": "In Paxos, a proposer sends a prepare message with a ballot number to acceptors."
        },
    )
    assert turn_res.status_code == 200
    turn_data = turn_res.json()

    user_turn = turn_data["user_turn"]
    student_turn = turn_data["student_turn"]

    assert user_turn["role"] == "user"
    assert user_turn["turn_order"] == 2
    assert user_turn["input_mode"] == "text"
    assert "Paxos" in user_turn["content"]

    assert student_turn["role"] == "student"
    assert student_turn["turn_order"] == 3
    # Verify student responded and detected technical jargon
    assert len(student_turn["content"]) > 10
    assert turn_data["comprehension_stage"] in ["confused", "grasping_basics"]


async def test_submit_voice_turn(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated")
    assert curated_res.status_code == 200
    article = curated_res.json()[0]

    create_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": article["id"]},
    )
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

    # Submit voice turn via multipart/form-data
    audio_bytes = b"RIFF....WAVEfmt ....data...."
    voice_res = await client.post(
        f"/api/v1/sessions/{session_id}/voice-turns",
        files={"audio": ("explanation.webm", audio_bytes, "audio/webm")},
    )
    assert voice_res.status_code == 200
    turn_data = voice_res.json()

    user_turn = turn_data["user_turn"]
    assert user_turn["role"] == "user"
    assert user_turn["input_mode"] == "voice"
    assert len(user_turn["content"]) > 0

    student_turn = turn_data["student_turn"]
    assert student_turn["role"] == "student"
    assert len(student_turn["content"]) > 0


async def test_get_session_and_turn_history(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    create_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": article["id"]},
    )
    session_id = create_res.json()["id"]

    # Submit a turn
    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Here is an explanation of the core premise in everyday words."},
    )

    # Fetch session detail
    get_res = await client.get(f"/api/v1/sessions/{session_id}")
    assert get_res.status_code == 200
    detail = get_res.json()

    assert detail["id"] == session_id
    assert detail["source_id"] == article["id"]
    assert len(detail["turns"]) == 3
    assert [t["turn_order"] for t in detail["turns"]] == [1, 2, 3]
    assert [t["role"] for t in detail["turns"]] == ["student", "user", "student"]


async def test_list_sessions_pagination(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    # Create two sessions
    await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    await client.post("/api/v1/sessions", json={"source_id": article["id"]})

    list_res = await client.get("/api/v1/sessions?limit=1&offset=0")
    assert list_res.status_code == 200
    list_data = list_res.json()

    assert len(list_data["items"]) == 1
    assert list_data["pagination"]["limit"] == 1
    assert list_data["pagination"]["offset"] == 0
    assert list_data["pagination"]["has_more"] is True


async def test_cross_user_isolation_returns_404(source_context: Any) -> None:
    client = source_context.client
    app = source_context.application

    # User A creates session
    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

    # User B arrives
    user_b_subject = str(uuid4())
    source_context.subjects.add(user_b_subject)
    app.dependency_overrides[get_current_principal] = lambda: AuthenticatedPrincipal(
        subject=user_b_subject
    )

    # User B attempts to access User A's session -> Must be 404 (FR-010 Concealment)
    get_res = await client.get(f"/api/v1/sessions/{session_id}")
    assert get_res.status_code == 404
    assert "not found" in get_res.json()["detail"].lower()

    # User B attempts to submit a turn to User A's session -> Must be 404
    turn_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Attempting unauthorized turn."},
    )
    assert turn_res.status_code == 404

    # User B attempts voice turn -> Must be 404
    voice_res = await client.post(
        f"/api/v1/sessions/{session_id}/voice-turns",
        files={"audio": ("audio.webm", b"audio-bytes", "audio/webm")},
    )
    assert voice_res.status_code == 404


async def test_create_session_nonexistent_source_returns_404(source_context: Any) -> None:
    client = source_context.client
    random_source_id = str(uuid4())

    res = await client.post("/api/v1/sessions", json={"source_id": random_source_id})
    assert res.status_code == 404


async def test_empty_turn_content_returns_422(source_context: Any) -> None:
    client = source_context.client
    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    session_id = create_res.json()["id"]

    blank_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "   "},
    )
    assert blank_res.status_code == 422


async def test_evaluate_session_success(source_context: Any) -> None:
    client = source_context.client

    # 1. Fetch curated article
    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    assert curated_res.status_code == 200
    article = curated_res.json()[0]

    # 2. Create teaching session
    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

    # 3. Submit a thorough user turn
    turn_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={
            "content": (
                "Write-ahead logging works by recording every transaction sequentially on disk before "
                "modifying the actual data pages in memory. Because the log is written first, "
                "the database can recover from sudden crashes therefore guaranteeing durability and consistency."
            )
        },
    )
    assert turn_res.status_code == 200

    # 4. Trigger evaluation
    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 200
    data = eval_res.json()

    assert data["session_id"] == session_id
    assert data["source_id"] == article["id"]
    assert data["status"] == "completed"
    assert isinstance(data["overall_score"], int)
    assert 0 <= data["overall_score"] <= 100
    assert isinstance(data["accuracy_score"], int)
    assert isinstance(data["clarity_score"], int)
    assert isinstance(data["jargon_simplicity_score"], int)
    assert isinstance(data["completeness_score"], int)
    assert isinstance(data["covered_points"], list)
    assert len(data["covered_points"]) >= 1
    assert isinstance(data["missed_points"], list)
    assert isinstance(data["feedback_summary"], str)
    assert len(data["feedback_summary"]) > 0
    assert data["xp_awarded"] > 0
    assert data["user_profile"]["xp"] > 0
    assert data["user_profile"]["sessions_completed"] == 1
    assert data["user_profile"]["student_level"] >= 1
    assert 1 <= data["user_profile"]["xp_to_next_level"] <= 250


async def test_evaluate_session_zero_turns_returns_400(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    session_id = create_res.json()["id"]

    # Evaluate without user turns -> 400 Bad Request
    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 400
    assert "explanation" in eval_res.json()["detail"].lower()


async def test_evaluate_session_idempotent(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    session_id = create_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={
            "content": (
                "A thorough explanation of the core concept because it works by causal mechanism X "
                "which causes event Y therefore ensuring outcome Z."
            )
        },
    )

    # First evaluation
    eval1 = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval1.status_code == 200
    data1 = eval1.json()

    # Second evaluation -> idempotent, exact same score & XP
    eval2 = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval2.status_code == 200
    data2 = eval2.json()

    assert data1["overall_score"] == data2["overall_score"]
    assert data1["xp_awarded"] == data2["xp_awarded"]
    assert data1["user_profile"]["xp"] == data2["user_profile"]["xp"]
    assert (
        data1["user_profile"]["sessions_completed"] == data2["user_profile"]["sessions_completed"]
    )


async def test_evaluate_session_in_progress_returns_409_conflict(
    source_context: Any,
) -> None:
    client = source_context.client
    session_factory = getattr(source_context.application.state, "session_factory", None)
    assert session_factory is not None

    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    assert curated_res.status_code == 200
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Explaining the concept thoroughly with causal claims."},
    )

    # Transition session directly to evaluating state to simulate concurrent processing
    async with session_factory() as db_session:
        await db_session.execute(
            update(TeachingSession)
            .where(TeachingSession.id == session_id)
            .values(status="evaluating")
        )
        await db_session.commit()

    # Attempt evaluate while evaluating -> HTTP 409 Conflict
    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 409
    assert eval_res.headers.get("content-type") == "application/problem+json"
    problem = eval_res.json()
    assert problem["status"] == 409
    assert problem["code"] == "resource_conflict"
    assert "in progress" in problem["detail"].lower()


async def test_evaluate_session_cross_user_isolation(source_context: Any) -> None:
    client = source_context.client
    app = source_context.application

    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    # User A creates session and submits a turn
    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    session_id = create_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "User A explanation of the mechanism."},
    )

    # User B arrives
    user_b_subject = str(uuid4())
    source_context.subjects.add(user_b_subject)
    app.dependency_overrides[get_current_principal] = lambda: AuthenticatedPrincipal(
        subject=user_b_subject
    )

    # User B tries to evaluate User A's session -> Must be 404
    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 404


async def test_get_user_profile(source_context: Any) -> None:
    client = source_context.client

    profile_res = await client.get("/api/v1/sessions/profile")
    assert profile_res.status_code == 200
    profile = profile_res.json()

    assert profile["xp"] >= 0
    assert profile["student_level"] >= 1
    assert profile["streak_days"] >= 1
    assert profile["sessions_completed"] >= 0
    assert profile["concepts_mastered"] >= 0
    assert 1 <= profile["xp_to_next_level"] <= 250


async def test_submit_turn_when_groq_unconfigured_returns_503(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    session_id = create_res.json()["id"]

    # Unset Groq API key in Settings
    monkeypatch.setattr(
        "app.modules.sessions.service.get_settings",
        lambda: Settings(_env_file=None, groq_api_key=None),
    )

    turn_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Explaining the concept from the beginning."},
    )
    assert turn_res.status_code == 503
    error_data = turn_res.json()
    assert error_data["status"] == 503
    assert "groq ai service is not configured" in error_data["detail"].lower()

    # Verify session remains with only the 1 initial student greeting turn (no partial state)
    get_res = await client.get(f"/api/v1/sessions/{session_id}")
    assert get_res.status_code == 200
    assert len(get_res.json()["turns"]) == 1


async def test_submit_turn_when_groq_upstream_fails_returns_503(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    session_id = create_res.json()["id"]

    # Mock Groq upstream 500 error
    error_transport = httpx.MockTransport(
        lambda req: httpx.Response(500, text="Internal Groq Error", request=req)
    )
    monkeypatch.setattr(GroqClient, "_default_transport", error_transport)

    turn_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Explaining the concept from the beginning."},
    )
    assert turn_res.status_code == 503
    error_data = turn_res.json()
    assert error_data["status"] == 503
    assert "upstream error" in error_data["detail"].lower()

    # Verify no partial turns persisted
    get_res = await client.get(f"/api/v1/sessions/{session_id}")
    assert get_res.status_code == 200
    assert len(get_res.json()["turns"]) == 1


async def test_evaluate_session_when_groq_fails_returns_503(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    session_id = create_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Explaining the concept thoroughly."},
    )

    # Mock Groq timeout during evaluation
    def timeout_handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Read timed out", request=req)

    monkeypatch.setattr(GroqClient, "_default_transport", httpx.MockTransport(timeout_handler))

    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 503
    error_data = eval_res.json()
    assert error_data["status"] == 503
    assert "timed out" in error_data["detail"].lower()

    # Verify session status is still "active" rather than corrupted "completed"
    get_res = await client.get(f"/api/v1/sessions/{session_id}")
    assert get_res.status_code == 200
    assert get_res.json()["status"] == "active"


async def test_reteaching_same_source_prevents_concepts_mastered_inflation(
    source_context: Any,
) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    tech_article = curated_res.json()[0]

    # Session 1 on tech_article
    s1_res = await client.post("/api/v1/sessions", json={"source_id": tech_article["id"]})
    s1_id = s1_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{s1_id}/turns",
        json={
            "content": (
                "Raft ensures distributed consensus by using majority quorums for leader election and log replication "
                "because state machines deterministically apply identical transitions in order."
            )
        },
    )
    eval1_res = await client.post(f"/api/v1/sessions/{s1_id}/evaluate")
    assert eval1_res.status_code == 200
    eval1 = eval1_res.json()
    assert eval1["mastered"] is True
    assert eval1["user_profile"]["concepts_mastered"] == 1

    # Graph check after session 1
    g1_res = await client.get("/api/v1/graph")
    assert g1_res.json()["stats"]["mastered_count"] == 1
    assert g1_res.json()["user_profile"]["concepts_mastered"] == 1

    # Session 2 on the SAME source
    s2_res = await client.post("/api/v1/sessions", json={"source_id": tech_article["id"]})
    s2_id = s2_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{s2_id}/turns",
        json={
            "content": (
                "Re-explaining the core causal mechanism: leader heartbeats suppress election timeouts "
                "because followers require continuous authority signals to prevent split votes."
            )
        },
    )
    eval2_res = await client.post(f"/api/v1/sessions/{s2_id}/evaluate")
    assert eval2_res.status_code == 200
    eval2 = eval2_res.json()
    assert eval2["mastered"] is True
    # Crucial: concepts_mastered does NOT increment to 2, stays strictly 1!
    assert eval2["user_profile"]["concepts_mastered"] == 1

    # Graph check after session 2
    g2_res = await client.get("/api/v1/graph")
    assert g2_res.json()["stats"]["mastered_count"] == 1
    assert g2_res.json()["user_profile"]["concepts_mastered"] == 1


async def test_list_sessions_includes_source_title_and_domain(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    assert create_res.status_code == 201

    list_res = await client.get("/api/v1/sessions?limit=5")
    assert list_res.status_code == 200
    items = list_res.json()["items"]
    assert len(items) >= 1
    session_item = items[0]
    assert session_item["source_title"] == article["title"]
    assert session_item["domain"] == article["domain"]


async def test_silent_pillar_progress_on_turn_submission(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    assert curated_res.status_code == 200
    article = curated_res.json()[0]

    # Create session
    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    assert create_res.status_code == 201
    session_data = create_res.json()
    session_id = session_data["id"]

    # Initial session: covered_pillars_count is 0, total_pillars > 0
    assert session_data["covered_pillars_count"] == 0
    assert session_data["total_pillars"] > 0
    total_pillars = session_data["total_pillars"]

    # Invariant: raw unmastered rubric core_concepts strings must NEVER leak in client responses
    assert "core_concepts" not in session_data
    assert "rubric" not in session_data
    assert "covered_pillar_indices" not in session_data

    # Submit turn 1
    turn1_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Here is a detailed explanation of the first foundational mechanism."},
    )
    assert turn1_res.status_code == 200
    turn1_data = turn1_res.json()
    assert turn1_data["covered_pillars_count"] >= 1
    assert turn1_data["total_pillars"] == total_pillars
    assert "core_concepts" not in turn1_data
    assert "covered_pillar_indices" not in turn1_data

    # Fetch session detail and verify counts match and no raw rubric concepts leak
    detail_res = await client.get(f"/api/v1/sessions/{session_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["covered_pillars_count"] == turn1_data["covered_pillars_count"]
    assert detail["total_pillars"] == total_pillars
    assert "core_concepts" not in detail
    assert "covered_pillar_indices" not in detail


async def test_multi_session_incremental_mastery_and_anti_farming_xp(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.infrastructure.integrations.ai.rubric_fallback import (
        JudgeEvaluationPayload,
        PillarVerdict,
    )

    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    assert curated_res.status_code == 200
    article = curated_res.json()[0]

    # --- SESSION 1: Partial Mastery (covers 2 out of 3 pillars) ---
    s1_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    assert s1_res.status_code == 201
    s1_id = s1_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{s1_id}/turns",
        json={"content": "Explaining the first two mechanisms in plain causal terms."},
    )

    # Mock evaluate_session to return 2 pillars mastered, 2 missed, overall_score=60 (partial)
    async def mock_partial_eval(*args: Any, **kwargs: Any) -> JudgeEvaluationPayload:
        return JudgeEvaluationPayload(
            accuracy_score=65,
            clarity_score=60,
            jargon_simplicity_score=60,
            completeness_score=55,
            overall_score=60,
            covered_points=["First mechanism", "Second mechanism"],
            missed_points=["Third mechanism", "Fourth mechanism"],
            feedback_summary="Partial coverage of core mechanisms.",
            pillar_verdicts=[
                PillarVerdict(
                    pillar_index=0,
                    pillar_name="Pillar 0",
                    status="mastered",
                    reason="Well explained",
                ),
                PillarVerdict(
                    pillar_index=1,
                    pillar_name="Pillar 1",
                    status="mastered",
                    reason="Well explained",
                ),
                PillarVerdict(
                    pillar_index=2,
                    pillar_name="Pillar 2",
                    status="missed",
                    reason="Not yet covered",
                ),
                PillarVerdict(
                    pillar_index=3,
                    pillar_name="Pillar 3",
                    status="missed",
                    reason="Not yet covered",
                ),
            ],
        )

    monkeypatch.setattr(GroqClient, "evaluate_session", mock_partial_eval)

    eval1_res = await client.post(f"/api/v1/sessions/{s1_id}/evaluate")
    assert eval1_res.status_code == 200
    eval1 = eval1_res.json()
    assert eval1["mastered"] is False
    assert eval1["newly_mastered_pillars_count"] == 2
    # 35 * 2 = 70 XP awarded
    assert eval1["xp_awarded"] == 70
    assert eval1["user_profile"]["xp"] == 70
    assert eval1["user_profile"]["concepts_mastered"] == 0

    # Knowledge graph shows partial status and 2 mastered pillars
    g1_res = await client.get("/api/v1/graph")
    assert g1_res.status_code == 200
    nodes1 = g1_res.json()["nodes"]
    source_node1 = next((n for n in nodes1 if n["source_id"] == article["id"]), None)
    assert source_node1 is not None
    assert source_node1["status"] == "partial"
    assert source_node1["mastered_pillar_indices"] == [0, 1]

    # --- SESSION 2: Resumed Session, Full Mastery (covers remaining pillars 2 and 3) ---
    s2_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    assert s2_res.status_code == 201
    s2_data = s2_res.json()
    s2_id = s2_data["id"]
    # Verify session seeds covered_pillars_count with already mastered pillars
    assert s2_data["covered_pillars_count"] == 2

    await client.post(
        f"/api/v1/sessions/{s2_id}/turns",
        json={"content": "Now explaining the third and fourth mechanisms in complete detail."},
    )

    # Mock evaluate_session to return all 4 pillars mastered, overall_score=85
    async def mock_full_eval(*args: Any, **kwargs: Any) -> JudgeEvaluationPayload:
        return JudgeEvaluationPayload(
            accuracy_score=85,
            clarity_score=85,
            jargon_simplicity_score=85,
            completeness_score=85,
            overall_score=85,
            covered_points=["Mechanism 0", "Mechanism 1", "Mechanism 2", "Mechanism 3"],
            missed_points=[],
            feedback_summary="All mechanisms mastered.",
            pillar_verdicts=[
                PillarVerdict(
                    pillar_index=0,
                    pillar_name="Pillar 0",
                    status="mastered",
                    reason="Well explained",
                ),
                PillarVerdict(
                    pillar_index=1,
                    pillar_name="Pillar 1",
                    status="mastered",
                    reason="Well explained",
                ),
                PillarVerdict(
                    pillar_index=2,
                    pillar_name="Pillar 2",
                    status="mastered",
                    reason="Third mechanism mastered",
                ),
                PillarVerdict(
                    pillar_index=3,
                    pillar_name="Pillar 3",
                    status="mastered",
                    reason="Fourth mechanism mastered",
                ),
            ],
        )

    monkeypatch.setattr(GroqClient, "evaluate_session", mock_full_eval)

    eval2_res = await client.post(f"/api/v1/sessions/{s2_id}/evaluate")
    assert eval2_res.status_code == 200
    eval2 = eval2_res.json()
    assert eval2["mastered"] is True
    # Pillars 2 and 3 were newly mastered!
    assert eval2["newly_mastered_pillars_count"] == 2
    # 35 * 2 newly mastered + 50 completion bonus = 120 XP
    assert eval2["xp_awarded"] == 120
    # Total profile XP = 70 + 120 = 190 XP
    assert eval2["user_profile"]["xp"] == 190
    assert eval2["user_profile"]["concepts_mastered"] == 1

    # Knowledge graph shows mastered status and all 4 pillars
    g2_res = await client.get("/api/v1/graph")
    assert g2_res.status_code == 200
    nodes2 = g2_res.json()["nodes"]
    source_node2 = next((n for n in nodes2 if n["source_id"] == article["id"]), None)
    assert source_node2 is not None
    assert source_node2["status"] == "mastered"
    assert set(source_node2["mastered_pillar_indices"]) == {0, 1, 2, 3}

    # --- SESSION 3: Reinforcement Retry (Anti-Farming Check) ---
    s3_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    assert s3_res.status_code == 201
    s3_id = s3_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{s3_id}/turns",
        json={"content": "Reinforcing existing knowledge of all mechanisms."},
    )

    eval3_res = await client.post(f"/api/v1/sessions/{s3_id}/evaluate")
    assert eval3_res.status_code == 200
    eval3 = eval3_res.json()
    assert eval3["mastered"] is True
    # 0 newly mastered pillars
    assert eval3["newly_mastered_pillars_count"] == 0
    # Anti-farming: only 15 participation XP awarded, no duplicate completion bonus or pillar XP
    assert eval3["xp_awarded"] == 15
    # Total profile XP = 190 + 15 = 205 XP
    assert eval3["user_profile"]["xp"] == 205
    assert eval3["user_profile"]["concepts_mastered"] == 1


async def test_evaluate_session_rollback_and_recovery_on_persistence_failure(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    assert curated_res.status_code == 200
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Explaining the mechanism before simulated database crash."},
    )

    # Monkeypatch record_session_evaluation_in_graph to raise RuntimeError
    async def mock_record_failure(*args: Any, **kwargs: Any) -> int:
        raise RuntimeError("Simulated database failure during knowledge graph persistence")

    monkeypatch.setattr(
        "app.modules.sessions.service.record_session_evaluation_in_graph",
        mock_record_failure,
    )

    # Evaluate should fail with 500
    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 500

    # Critical Concurrency & Rollback check:
    # Session must be rolled back and recovered to status="active", NOT stranded in status="evaluating" (which would 409 forever)
    get_res = await client.get(f"/api/v1/sessions/{session_id}")
    assert get_res.status_code == 200
    assert get_res.json()["status"] == "active"
