from typing import Any
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import update

from app.api.v1.deps import AuthenticatedPrincipal, get_current_principal
from app.core.config import Settings
from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.infrastructure.integrations.ai.rubric_fallback import (
    DirectorTurnPayload,
    JudgeEvaluationPayload,
    PillarVerdict,
    StudentTurnPayload,
)
from app.modules.sessions.models import TeachingSession

pytestmark = pytest.mark.skipif(
    not Settings().test_database_url,
    reason="Set APP_TEST_DATABASE_URL to an isolated PostgreSQL test database.",
)


async def test_create_session_for_curated_source(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated")
    assert curated_res.status_code == 200
    articles = curated_res.json()
    assert len(articles) == 8
    article = articles[0]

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
    assert session_data["ready_to_verify"] is False
    assert session_data["can_continue_in_session"] is True
    assert len(session_data["missing_topic_hooks"]) == session_data["total_pillars"]
    assert "Location" in create_res.headers
    assert create_res.headers["Location"] == f"/api/v1/sessions/{session_data['id']}"

    assert len(session_data["turns"]) == 1
    greeting = session_data["turns"][0]
    assert greeting["role"] == "student"
    assert greeting["turn_order"] == 1
    assert article["title"] in greeting["content"]


async def test_submit_text_turn_with_jargon_detection(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    assert curated_res.status_code == 200
    tech_article = curated_res.json()[0]

    create_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": tech_article["id"]},
    )
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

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
    assert student_turn["role"] == "student"
    assert student_turn["turn_order"] == 3
    assert len(student_turn["flagged_jargon"]) >= 1
    assert turn_data["flagged_tension"] is not None
    assert turn_data["comprehension_stage"] in ["confused", "grasping_basics"]


async def test_submit_voice_turn(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    create_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": article["id"]},
    )
    session_id = create_res.json()["id"]

    audio_bytes = b"RIFF....WAVEfmt ....data...."
    voice_res = await client.post(
        f"/api/v1/sessions/{session_id}/voice-turns",
        files={"audio": ("explanation.webm", audio_bytes, "audio/webm")},
    )
    assert voice_res.status_code == 200
    turn_data = voice_res.json()

    assert turn_data["user_turn"]["input_mode"] == "voice"
    assert len(turn_data["user_turn"]["content"]) > 0
    assert turn_data["student_turn"]["role"] == "student"


async def test_get_session_and_turn_history(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    session_id = create_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Here is an explanation of the core premise in everyday words."},
    )

    get_res = await client.get(f"/api/v1/sessions/{session_id}")
    assert get_res.status_code == 200
    detail = get_res.json()

    assert detail["id"] == session_id
    assert detail["source_id"] == article["id"]
    assert len(detail["turns"]) == 3
    assert [t["turn_order"] for t in detail["turns"]] == [1, 2, 3]
    assert [t["role"] for t in detail["turns"]] == ["student", "user", "student"]
    assert detail["user_turn_count"] == 1


async def test_list_sessions_pagination(source_context: Any) -> None:
    client = source_context.client

    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    await client.post("/api/v1/sessions", json={"source_id": article["id"]})

    list_res = await client.get("/api/v1/sessions?limit=1&offset=0")
    assert list_res.status_code == 200
    list_data = list_res.json()

    assert len(list_data["items"]) == 1
    assert list_data["pagination"]["limit"] == 1
    assert list_data["pagination"]["has_more"] is True


async def test_cross_user_isolation_returns_404(source_context: Any) -> None:
    client = source_context.client
    app = source_context.application

    curated_res = await client.get("/api/v1/sources/curated")
    article = curated_res.json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    session_id = create_res.json()["id"]

    user_b_subject = str(uuid4())
    source_context.subjects.add(user_b_subject)
    app.dependency_overrides[get_current_principal] = lambda: AuthenticatedPrincipal(
        subject=user_b_subject
    )

    assert (await client.get(f"/api/v1/sessions/{session_id}")).status_code == 404
    assert (
        await client.post(
            f"/api/v1/sessions/{session_id}/turns",
            json={"content": "Attempting unauthorized turn."},
        )
    ).status_code == 404
    assert (
        await client.post(
            f"/api/v1/sessions/{session_id}/voice-turns",
            files={"audio": ("audio.webm", b"audio-bytes", "audio/webm")},
        )
    ).status_code == 404
    assert (await client.post(f"/api/v1/sessions/{session_id}/nudge")).status_code == 404
    assert (await client.post(f"/api/v1/sessions/{session_id}/evaluate")).status_code == 404


async def test_create_session_nonexistent_source_returns_404(source_context: Any) -> None:
    client = source_context.client
    res = await client.post("/api/v1/sessions", json={"source_id": str(uuid4())})
    assert res.status_code == 404


async def test_empty_turn_content_returns_422(source_context: Any) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated")).json()[0]
    session_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()[
        "id"
    ]

    blank_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "   "},
    )
    assert blank_res.status_code == 422


async def test_evaluate_session_success(source_context: Any) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]
    session_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()[
        "id"
    ]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={
            "content": (
                "Write-ahead logging works by recording every transaction sequentially on disk before "
                "modifying the actual data pages in memory. Because the log is written first, "
                "the database can recover from sudden crashes therefore guaranteeing durability."
            )
        },
    )

    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 200
    data = eval_res.json()

    assert data["session_id"] == session_id
    assert data["source_id"] == article["id"]
    assert data["status"] == "completed"
    assert data["node_status"] in ("grounded", "synthesized")
    assert data["grounded"] is True
    assert data["misconception_caught"] is None
    assert data["unresolved_jargon"] == []
    assert data["stress_test_passed"] is True
    assert len(data["debrief_summary"]) > 0
    assert len(data["pillar_verdicts"]) == data["total_pillars"]
    assert (
        data["vault_telemetry"]["grounded_count"] + data["vault_telemetry"]["synthesized_count"]
        == 1
    )
    assert data["vault_telemetry"]["sessions_completed"] == 1

    # Ensure zero percentage or XP fields appear in response
    for forbidden in ("overall_score", "accuracy_score", "xp_awarded", "student_level"):
        assert forbidden not in data


async def test_evaluate_session_zero_turns_returns_400(source_context: Any) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated")).json()[0]
    session_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()[
        "id"
    ]

    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 400
    assert "explanation" in eval_res.json()["detail"].lower()


async def test_evaluate_session_idempotent(source_context: Any) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]
    session_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()[
        "id"
    ]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={
            "content": (
                "A thorough explanation of the core concept because it works by causal mechanism X "
                "which causes event Y therefore ensuring outcome Z."
            )
        },
    )

    eval1 = (await client.post(f"/api/v1/sessions/{session_id}/evaluate")).json()
    eval2 = (await client.post(f"/api/v1/sessions/{session_id}/evaluate")).json()

    assert eval1["node_status"] == eval2["node_status"]
    assert eval1["debrief_summary"] == eval2["debrief_summary"]
    assert (
        eval1["vault_telemetry"]["sessions_completed"]
        == eval2["vault_telemetry"]["sessions_completed"]
    )


async def test_evaluate_session_in_progress_returns_409_conflict(source_context: Any) -> None:
    client = source_context.client
    session_factory = source_context.application.state.session_factory

    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]
    session_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()[
        "id"
    ]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Explaining the concept thoroughly with causal claims."},
    )

    async with session_factory() as db_session:
        await db_session.execute(
            update(TeachingSession)
            .where(TeachingSession.id == session_id)
            .values(status="evaluating")
        )
        await db_session.commit()

    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 409
    assert eval_res.headers.get("content-type") == "application/problem+json"
    assert eval_res.json()["code"] == "resource_conflict"


async def test_get_vault_telemetry(source_context: Any) -> None:
    client = source_context.client
    res = await client.get("/api/v1/sessions/profile")
    assert res.status_code == 200
    telemetry = res.json()
    assert telemetry["grounded_count"] == 0
    assert telemetry["synthesized_count"] == 0
    assert telemetry["forming_count"] == 0
    assert telemetry["misaligned_count"] == 0
    assert telemetry["total_synapses"] == 0
    assert telemetry["sessions_completed"] == 0
    assert "xp" not in telemetry
    assert "student_level" not in telemetry


async def test_submit_turn_when_groq_unconfigured_returns_503(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated")).json()[0]
    session_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()[
        "id"
    ]

    monkeypatch.setattr(
        "app.modules.sessions.service.get_settings",
        lambda: Settings(_env_file=None, groq_api_key=None),
    )

    turn_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Explaining the concept from the beginning."},
    )
    assert turn_res.status_code == 503
    assert len((await client.get(f"/api/v1/sessions/{session_id}")).json()["turns"]) == 1


async def test_submit_turn_when_groq_upstream_fails_returns_503(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated")).json()[0]
    session_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()[
        "id"
    ]

    monkeypatch.setattr(
        GroqClient,
        "_default_transport",
        httpx.MockTransport(lambda req: httpx.Response(500, text="Error", request=req)),
    )

    turn_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Explaining the concept from the beginning."},
    )
    assert turn_res.status_code == 503
    assert len((await client.get(f"/api/v1/sessions/{session_id}")).json()["turns"]) == 1


async def test_evaluate_session_when_groq_fails_returns_503(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated")).json()[0]
    session_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()[
        "id"
    ]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Explaining the concept thoroughly."},
    )

    def timeout_handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Read timed out", request=req)

    monkeypatch.setattr(GroqClient, "_default_transport", httpx.MockTransport(timeout_handler))

    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 503
    assert (await client.get(f"/api/v1/sessions/{session_id}")).json()["status"] == "active"


async def test_preflight_checkpoint_and_nudge_flow(source_context: Any) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]

    create_res = await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

    # Turn 1: brief explanation covers only 1 pillar -> ready_to_verify=False, missing_topic_hooks non-empty
    t1_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Every node runs the same ordered commands so they stay identical."},
    )
    assert t1_res.status_code == 200
    t1 = t1_res.json()
    assert t1["ready_to_verify"] is False
    assert t1["covered_pillars_count"] == 1
    assert len(t1["missing_topic_hooks"]) >= 1
    assert t1["can_continue_in_session"] is True
    # Zero spoiler: full core_concepts must never leak in TurnExchangeResponse
    assert "State Machine Replication guarantees" not in str(t1)

    # User clicks "Keep Teaching" in Pre-Flight Checkpoint -> calls /nudge
    nudge_res = await client.post(f"/api/v1/sessions/{session_id}/nudge")
    assert nudge_res.status_code == 200
    nudge = nudge_res.json()
    assert nudge["student_turn"]["role"] == "student"
    assert t1["missing_topic_hooks"][0].lower() in nudge["student_turn"]["content"].lower()

    # Session remains active so user can finish inside the same session
    detail_after_nudge = (await client.get(f"/api/v1/sessions/{session_id}")).json()
    assert detail_after_nudge["status"] == "active"

    # Turn 2: comprehensive causal explanation in plain language + counterfactual defense
    t2_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={
            "content": (
                "Leader election uses randomized timeouts so split votes break quickly, because "
                "a leader commits writes only after a majority of servers persists them, and stale "
                "candidates are rejected therefore preserving all committed entries even if nodes crash."
            )
        },
    )
    assert t2_res.status_code == 200
    t2 = t2_res.json()
    assert t2["covered_pillars_count"] == t2["total_pillars"]

    # Evaluate in same session -> grounded
    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 200
    assert eval_res.json()["node_status"] == "grounded"


async def test_nudge_validation_errors(source_context: Any) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]
    session_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()[
        "id"
    ]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={
            "content": (
                "Leader election and log replication ensure deterministic consensus because "
                "majority quorums always overlap therefore guaranteeing safety."
            )
        },
    )
    await client.post(f"/api/v1/sessions/{session_id}/evaluate")

    # Cannot nudge a completed session
    completed_nudge = await client.post(f"/api/v1/sessions/{session_id}/nudge")
    assert completed_nudge.status_code == 400


async def test_resumed_session_judge_respects_previously_verified_pillars(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]

    # --- SESSION 1: Verifies Pillars 0 and 1 only -> forming ---
    s1_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()["id"]
    await client.post(
        f"/api/v1/sessions/{s1_id}/turns",
        json={"content": "Explaining the first two mechanisms in plain causal terms."},
    )

    async def mock_partial_eval(*args: Any, **kwargs: Any) -> JudgeEvaluationPayload:
        return JudgeEvaluationPayload(
            pillar_verdicts=[
                PillarVerdict(
                    pillar_index=0,
                    pillar_name="Pillar 0",
                    status="solid",
                    evidence_quote="Explaining the first two mechanisms",
                    gap_note="Verified.",
                ),
                PillarVerdict(
                    pillar_index=1,
                    pillar_name="Pillar 1",
                    status="solid",
                    evidence_quote="in plain causal terms",
                    gap_note="Verified.",
                ),
                PillarVerdict(
                    pillar_index=2,
                    pillar_name="Pillar 2",
                    status="untouched",
                    gap_note="Not yet covered.",
                ),
                PillarVerdict(
                    pillar_index=3,
                    pillar_name="Pillar 3",
                    status="untouched",
                    gap_note="Not yet covered.",
                ),
            ],
            misconception_caught=None,
            unresolved_jargon=[],
            stress_test_passed=False,
            debrief_summary="Solid foundation on the first two mechanisms; two remain.",
            referenced_prior_node_ids=[],
        )

    with monkeypatch.context() as mp:
        mp.setattr(GroqClient, "evaluate_session", mock_partial_eval)
        eval1 = (await client.post(f"/api/v1/sessions/{s1_id}/evaluate")).json()
    assert eval1["node_status"] == "forming"
    assert eval1["grounded"] is False
    assert eval1["newly_verified_pillars_count"] == 2

    # --- SESSION 2: Resumed session seeds 2 previously verified pillars ---
    s2_data = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()
    s2_id = s2_data["id"]
    assert s2_data["covered_pillars_count"] == 2

    await client.post(
        f"/api/v1/sessions/{s2_id}/turns",
        json={
            "content": (
                "Majority votes ensure overlapping servers hold entries, because any "
                "stale candidate is rejected therefore preserving committed state across crashes."
            )
        },
    )

    eval2 = (await client.post(f"/api/v1/sessions/{s2_id}/evaluate")).json()
    assert eval2["node_status"] == "grounded"
    assert eval2["grounded"] is True
    assert eval2["pillar_verdicts"][0]["status"] == "previously_verified"
    assert eval2["pillar_verdicts"][1]["status"] == "previously_verified"
    assert eval2["pillar_verdicts"][2]["status"] == "solid"
    assert eval2["pillar_verdicts"][3]["status"] == "solid"


async def test_dual_gate_grounding_prevents_premature_grounded_status(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]

    # Case A: 4/4 solid pillars with unresolved jargon crutch -> forming (NOT grounded)
    s1_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()["id"]
    await client.post(
        f"/api/v1/sessions/{s1_id}/turns",
        json={"content": "All four pillars explained using quorum without defining it."},
    )

    async def mock_jargon_crutch_eval(*args: Any, **kwargs: Any) -> JudgeEvaluationPayload:
        return JudgeEvaluationPayload(
            pillar_verdicts=[
                PillarVerdict(pillar_index=i, pillar_name=f"P{i}", status="solid", gap_note="OK")
                for i in range(4)
            ],
            misconception_caught=None,
            unresolved_jargon=["quorum"],
            stress_test_passed=True,
            debrief_summary="All concepts mentioned, but 'quorum' remained unexplained jargon.",
            referenced_prior_node_ids=[],
        )

    monkeypatch.setattr(GroqClient, "evaluate_session", mock_jargon_crutch_eval)
    eval_jargon = (await client.post(f"/api/v1/sessions/{s1_id}/evaluate")).json()
    assert eval_jargon["node_status"] == "forming"
    assert eval_jargon["grounded"] is False

    # Case B: 4/4 solid pillars with misconception -> misaligned
    s2_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()["id"]
    await client.post(
        f"/api/v1/sessions/{s2_id}/turns",
        json={"content": "All pillars explained but assumed 100% nodes must stay online."},
    )

    async def mock_misconception_eval(*args: Any, **kwargs: Any) -> JudgeEvaluationPayload:
        return JudgeEvaluationPayload(
            pillar_verdicts=[
                PillarVerdict(pillar_index=i, pillar_name=f"P{i}", status="solid", gap_note="OK")
                for i in range(4)
            ],
            misconception_caught="Raft requires only a majority quorum, not 100% of nodes.",
            unresolved_jargon=[],
            stress_test_passed=True,
            debrief_summary="Active misconception detected.",
            referenced_prior_node_ids=[],
        )

    monkeypatch.setattr(GroqClient, "evaluate_session", mock_misconception_eval)
    eval_misc = (await client.post(f"/api/v1/sessions/{s2_id}/evaluate")).json()
    assert eval_misc["node_status"] == "misaligned"
    assert eval_misc["grounded"] is False


async def test_reteaching_same_source_prevents_grounded_count_inflation(
    source_context: Any,
) -> None:
    client = source_context.client
    tech_article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]

    s1_id = (await client.post("/api/v1/sessions", json={"source_id": tech_article["id"]})).json()[
        "id"
    ]
    await client.post(
        f"/api/v1/sessions/{s1_id}/turns",
        json={
            "content": (
                "Raft ensures distributed consensus by using majority quorums for leader election and log replication "
                "because state machines deterministically apply identical transitions in order."
            )
        },
    )
    eval1 = (await client.post(f"/api/v1/sessions/{s1_id}/evaluate")).json()
    assert eval1["grounded"] is True
    assert eval1["vault_telemetry"]["grounded_count"] == 1

    s2_id = (await client.post("/api/v1/sessions", json={"source_id": tech_article["id"]})).json()[
        "id"
    ]
    await client.post(
        f"/api/v1/sessions/{s2_id}/turns",
        json={
            "content": (
                "Re-explaining the core causal mechanism: leader heartbeats suppress election timeouts "
                "because followers require continuous authority signals to prevent split votes."
            )
        },
    )
    eval2 = (await client.post(f"/api/v1/sessions/{s2_id}/evaluate")).json()
    assert eval2["grounded"] is True
    assert eval2["vault_telemetry"]["grounded_count"] == 1
    assert eval2["vault_telemetry"]["sessions_completed"] == 2


async def test_list_sessions_includes_source_title_and_domain(source_context: Any) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]

    await client.post("/api/v1/sessions", json={"source_id": article["id"]})
    items = (await client.get("/api/v1/sessions?limit=5")).json()["items"]
    assert len(items) >= 1
    assert items[0]["source_title"] == article["title"]
    assert items[0]["domain"] == article["domain"]


async def test_evaluate_session_rollback_and_recovery_on_persistence_failure(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]
    session_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()[
        "id"
    ]

    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Explaining the mechanism before simulated database crash."},
    )

    async def mock_record_failure(*args: Any, **kwargs: Any) -> str:
        raise RuntimeError("Simulated database failure during knowledge graph persistence")

    monkeypatch.setattr(
        "app.modules.sessions.service.record_session_evaluation_in_graph",
        mock_record_failure,
    )

    eval_res = await client.post(f"/api/v1/sessions/{session_id}/evaluate")
    assert eval_res.status_code == 500
    assert (await client.get(f"/api/v1/sessions/{session_id}")).json()["status"] == "active"


async def test_resume_active_session_returns_existing_without_duplicate(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]

    # First call with resume_active=True creates a new active session (201)
    first_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": article["id"], "resume_active": True},
    )
    assert first_res.status_code == 201
    first_data = first_res.json()
    session_id = first_data["id"]
    assert first_res.headers["Location"] == f"/api/v1/sessions/{session_id}"

    # Add a turn so we verify existing turns are returned on resume
    await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "Explaining the first part of the concept clearly."},
    )

    async def fail_if_called(*args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        raise AssertionError("select_relevant_prior_nodes must not be called when resuming")

    monkeypatch.setattr(GroqClient, "select_relevant_prior_nodes", fail_if_called)

    # Second call with resume_active=True resumes existing active session (200)
    second_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": article["id"], "resume_active": True},
    )
    assert second_res.status_code == 200
    second_data = second_res.json()
    assert second_data["id"] == session_id
    assert second_res.headers["Location"] == f"/api/v1/sessions/{session_id}"
    assert len(second_data["turns"]) == 3


async def test_resume_active_false_creates_new_and_subsequent_resume_picks_newest(
    source_context: Any,
) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]

    s1_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": article["id"], "resume_active": False},
    )
    assert s1_res.status_code == 201
    s1_id = s1_res.json()["id"]

    # Explicitly creating another session with resume_active=False creates a fresh session
    s2_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": article["id"], "resume_active": False},
    )
    assert s2_res.status_code == 201
    s2_id = s2_res.json()["id"]
    assert s2_id != s1_id

    # Resuming picks the newest active session (s2)
    resumed_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": article["id"], "resume_active": True},
    )
    assert resumed_res.status_code == 200
    assert resumed_res.json()["id"] == s2_id


async def test_resume_active_creates_new_session_after_previous_completed(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]

    s1_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": article["id"], "resume_active": True},
    )
    assert s1_res.status_code == 201
    s1_id = s1_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{s1_id}/turns",
        json={"content": "Explaining the first pillar in plain words."},
    )

    async def mock_partial_eval(*args: Any, **kwargs: Any) -> JudgeEvaluationPayload:
        return JudgeEvaluationPayload(
            pillar_verdicts=[
                PillarVerdict(
                    pillar_index=0,
                    pillar_name="Pillar 0",
                    status="solid",
                    evidence_quote="Explaining the first pillar",
                    gap_note="Verified.",
                ),
                PillarVerdict(
                    pillar_index=1,
                    pillar_name="Pillar 1",
                    status="untouched",
                    gap_note="Not yet covered.",
                ),
                PillarVerdict(
                    pillar_index=2,
                    pillar_name="Pillar 2",
                    status="untouched",
                    gap_note="Not yet covered.",
                ),
                PillarVerdict(
                    pillar_index=3,
                    pillar_name="Pillar 3",
                    status="untouched",
                    gap_note="Not yet covered.",
                ),
            ],
            misconception_caught=None,
            unresolved_jargon=[],
            stress_test_passed=False,
            debrief_summary="First pillar verified; three remain.",
            referenced_prior_node_ids=[],
        )

    with monkeypatch.context() as mp:
        mp.setattr(GroqClient, "evaluate_session", mock_partial_eval)
        eval_res = await client.post(f"/api/v1/sessions/{s1_id}/evaluate")
    assert eval_res.status_code == 200

    # Previous session is completed -> resume_active=True creates a brand-new active session
    # with prior verified pillars seeded
    s2_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": article["id"], "resume_active": True},
    )
    assert s2_res.status_code == 201
    s2_data = s2_res.json()
    assert s2_data["id"] != s1_id
    assert s2_data["status"] == "active"
    assert s2_data["covered_pillars_count"] == 1


async def test_resume_active_cross_user_isolation_returns_404(source_context: Any) -> None:
    client = source_context.client
    app = source_context.application

    # User A ingests a private source and starts a session
    ingest_res = await client.post(
        "/api/v1/sources",
        json={
            "title": "User A Private Concept",
            "domain": "tech",
            "content_markdown": (
                "# Private Concept\n\n"
                "Detailed causal explanation of a private distributed systems protocol that exceeds fifty chars."
            ),
        },
    )
    assert ingest_res.status_code == 201
    private_source_id = ingest_res.json()["id"]

    create_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": private_source_id, "resume_active": True},
    )
    assert create_res.status_code == 201

    # Switch to User B -> must receive 404 even with resume_active=True
    user_b_subject = str(uuid4())
    source_context.subjects.add(user_b_subject)
    app.dependency_overrides[get_current_principal] = lambda: AuthenticatedPrincipal(
        subject=user_b_subject
    )

    res = await client.post(
        "/api/v1/sessions",
        json={"source_id": private_source_id, "resume_active": True},
    )
    assert res.status_code == 404


async def test_short_greeting_never_leaks_topic_hook_on_turn_1(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client
    article = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]
    session_id = (await client.post("/api/v1/sessions", json={"source_id": article["id"]})).json()[
        "id"
    ]

    async def mock_director_with_nudge(*args: Any, **kwargs: Any) -> DirectorTurnPayload:
        return DirectorTurnPayload(
            pillar_states={"0": "untouched"},
            next_directive="NUDGE_MISSING_SCOPE",
            target_pillar_index=0,
            target_topic_hook="secret-rubric-hook-must-not-leak",
        )

    captured: dict[str, Any] = {}

    async def spy_student_turn(*args: Any, **kwargs: Any) -> StudentTurnPayload:
        captured["director_directive"] = kwargs.get("director_directive")
        captured["target_topic_hook"] = kwargs.get("target_topic_hook")
        return StudentTurnPayload(
            reply="I'm ready whenever you are—how would you explain this concept in plain words?",
            flagged_jargon=[],
            comprehension_stage="confused",
        )

    monkeypatch.setattr(GroqClient, "analyze_turn_director", mock_director_with_nudge)
    monkeypatch.setattr(GroqClient, "generate_student_turn", spy_student_turn)

    turn_res = await client.post(
        f"/api/v1/sessions/{session_id}/turns",
        json={"content": "hi"},
    )
    assert turn_res.status_code == 200
    assert captured["director_directive"] == "PROBE_MECHANISM_GAP"
    assert captured["target_topic_hook"] is None
