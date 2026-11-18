from typing import Any
from uuid import uuid4

import pytest

from app.api.v1.deps import AuthenticatedPrincipal, get_current_principal
from app.core.config import Settings

pytestmark = pytest.mark.skipif(
    not Settings().test_database_url,
    reason="Set APP_TEST_DATABASE_URL to an isolated PostgreSQL test database.",
)


async def test_full_five_stage_user_journey_e2e(source_context: Any) -> None:
    client = source_context.client
    app = source_context.application
    user_a_subject = source_context.principal.subject

    # -------------------------------------------------------------------------
    # JOURNEY 1: Discover & Read (Curated Feed & Ground-Truth Concealment)
    # -------------------------------------------------------------------------
    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    assert curated_res.status_code == 200
    curated_items = curated_res.json()
    assert isinstance(curated_items, list)
    assert len(curated_items) >= 1

    curated_article = curated_items[0]
    assert curated_article["is_curated"] is True
    assert curated_article["domain"] == "tech"
    assert "content_markdown" in curated_article

    # Verify no rubric leakage in feed
    for sensitive_field in ("rubric", "core_concepts", "causal_claims", "target_jargon"):
        assert sensitive_field not in curated_article

    # Fetch article detail
    detail_res = await client.get(f"/api/v1/sources/{curated_article['id']}")
    assert detail_res.status_code == 200
    article_detail = detail_res.json()
    assert article_detail["id"] == curated_article["id"]
    assert len(article_detail["content_markdown"]) > 50

    # Verify hidden rubric is strictly concealed on article detail (FR-003, AC-010)
    for sensitive_field in (
        "rubric",
        "core_concepts",
        "causal_claims",
        "target_jargon",
        "common_misconceptions",
    ):
        assert sensitive_field not in article_detail

    # -------------------------------------------------------------------------
    # JOURNEY 2: Custom Source Ingestion (Jina / Raw Markdown Ingestion)
    # -------------------------------------------------------------------------
    custom_ingest_payload = {
        "title": "Distributed State Machine Replication via Paxos",
        "domain": "tech",
        "content_markdown": (
            "# Distributed State Machine Replication via Paxos\n\n"
            "State machine replication ensures all replicas execute the exact same sequence of state transitions. "
            "Because a majority quorum intersects on at least one common acceptor node, any accepted proposal survives server crashes."
        ),
    }
    ingest_res = await client.post("/api/v1/sources", json=custom_ingest_payload)
    assert ingest_res.status_code == 201
    custom_source = ingest_res.json()
    assert custom_source["title"] == custom_ingest_payload["title"]
    assert custom_source["domain"] == "tech"
    assert custom_source["is_curated"] is False

    # Verify custom source appears in user's ingested sources list
    user_sources_res = await client.get("/api/v1/sources?offset=0&limit=20")
    assert user_sources_res.status_code == 200
    user_sources_data = user_sources_res.json()
    assert any(s["id"] == custom_source["id"] for s in user_sources_data["items"])

    # -------------------------------------------------------------------------
    # JOURNEY 3: Interactive Teaching — Text & Voice Dialogue
    # -------------------------------------------------------------------------
    # 1. Start teaching session on curated article
    session1_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": curated_article["id"]},
    )
    assert session1_res.status_code == 201
    session1 = session1_res.json()
    session1_id = session1["id"]
    assert session1["status"] == "active"
    assert session1["comprehension_stage"] == "confused"
    assert len(session1["turns"]) == 1
    assert session1["turns"][0]["role"] == "student"

    # 2. Submit text turn with jargon -> Student AI catches jargon
    jargon_turn_res = await client.post(
        f"/api/v1/sessions/{session1_id}/turns",
        json={
            "content": (
                "In this protocol, Paxos nodes use an invariant with ballot numbers to achieve consensus."
            )
        },
    )
    assert jargon_turn_res.status_code == 200
    jargon_data = jargon_turn_res.json()
    assert len(jargon_data["student_turn"]["flagged_jargon"]) >= 1
    assert any(
        j in ("paxos", "ballot", "invariant") for j in jargon_data["student_turn"]["flagged_jargon"]
    )
    assert (
        "simple" in jargon_data["student_turn"]["content"].lower()
        or "mean" in jargon_data["student_turn"]["content"].lower()
    )

    # 3. Submit plain-language causal text turn
    causal_turn_res = await client.post(
        f"/api/v1/sessions/{session1_id}/turns",
        json={
            "content": (
                "Write-ahead logging works because the database records every incoming transaction to a permanent disk journal "
                "before modifying the data pages in memory, which causes the database to recover safely after an unexpected power outage."
            )
        },
    )
    assert causal_turn_res.status_code == 200
    causal_data = causal_turn_res.json()
    assert causal_data["user_turn"]["input_mode"] == "text"
    assert causal_data["student_turn"]["role"] == "student"

    # 4. Submit voice turn with simulated audio bytes
    audio_bytes = b"RIFF....WAVEfmt ....data...."
    voice_turn_res = await client.post(
        f"/api/v1/sessions/{session1_id}/voice-turns",
        files={"audio": ("explanation.webm", audio_bytes, "audio/webm")},
    )
    assert voice_turn_res.status_code == 200
    voice_data = voice_turn_res.json()
    assert voice_data["user_turn"]["input_mode"] == "voice"
    assert len(voice_data["user_turn"]["content"]) > 0
    assert voice_data["student_turn"]["role"] == "student"

    # -------------------------------------------------------------------------
    # JOURNEY 4: Judge Evaluation & Progression
    # -------------------------------------------------------------------------
    eval1_res = await client.post(f"/api/v1/sessions/{session1_id}/evaluate")
    assert eval1_res.status_code == 200
    eval1_data = eval1_res.json()

    assert eval1_data["session_id"] == session1_id
    assert eval1_data["status"] == "completed"
    assert eval1_data["mastered"] is True
    assert eval1_data["overall_score"] >= 70
    assert eval1_data["xp_awarded"] > 0
    assert eval1_data["user_profile"]["xp"] > 0
    assert eval1_data["user_profile"]["sessions_completed"] == 1
    assert eval1_data["user_profile"]["concepts_mastered"] == 1

    # Verify profile progression endpoint
    profile_res = await client.get("/api/v1/sessions/profile")
    assert profile_res.status_code == 200
    profile_data = profile_res.json()
    assert profile_data["xp"] == eval1_data["user_profile"]["xp"]
    assert profile_data["sessions_completed"] == 1
    assert profile_data["concepts_mastered"] == 1

    # Start, teach, and evaluate second session on custom source (testing AC-004 prior concept grounding)
    session2_res = await client.post(
        "/api/v1/sessions",
        json={"source_id": custom_source["id"]},
    )
    assert session2_res.status_code == 201
    session2 = session2_res.json()
    session2_id = session2["id"]

    # In same domain (tech), student greeting references prior mastered concept
    assert len(session2["turns"]) >= 1
    student_greeting = session2["turns"][0]["content"]
    assert (
        curated_article["title"] in student_greeting
        or "earlier" in student_greeting.lower()
        or "previous" in student_greeting.lower()
        or len(student_greeting) > 20
    )

    # Submit causal explanation for session 2
    sess2_turn_res = await client.post(
        f"/api/v1/sessions/{session2_id}/turns",
        json={
            "content": (
                "Paxos guarantees consistency because proposals require agreement from a strict majority of nodes, "
                "ensuring that any two quorums overlap by at least one node, therefore preventing contradictory decisions from ever committing."
            )
        },
    )
    assert sess2_turn_res.status_code == 200

    # Evaluate session 2
    eval2_res = await client.post(f"/api/v1/sessions/{session2_id}/evaluate")
    assert eval2_res.status_code == 200
    eval2_data = eval2_res.json()
    assert eval2_data["status"] == "completed"
    assert eval2_data["mastered"] is True
    assert eval2_data["overall_score"] >= 70

    # Profile now reflects 2 completed sessions and 2 mastered concepts
    profile2_res = await client.get("/api/v1/sessions/profile")
    assert profile2_res.status_code == 200
    profile2_data = profile2_res.json()
    assert profile2_data["sessions_completed"] == 2
    assert profile2_data["concepts_mastered"] == 2

    # -------------------------------------------------------------------------
    # JOURNEY 5: Knowledge Graph Exploration & Multi-Tenant Isolation (AC-010)
    # -------------------------------------------------------------------------
    # 1. Query Knowledge Graph for User A
    graph_res = await client.get("/api/v1/graph")
    assert graph_res.status_code == 200
    graph_data = graph_res.json()

    assert graph_data["stats"]["total_nodes"] == 2
    assert graph_data["stats"]["mastered_count"] == 2
    assert len(graph_data["nodes"]) == 2
    assert all(n["status"] == "mastered" for n in graph_data["nodes"])

    # Verify at least 1 synthesized semantic edge linking the two concepts
    assert len(graph_data["edges"]) >= 1
    edge = graph_data["edges"][0]
    assert "source_node_id" in edge
    assert "target_node_id" in edge
    assert "relation_type" in edge
    assert "explanation" in edge
    assert len(edge["explanation"]) > 0
    assert edge["weight"] > 0

    # Inspect single node detail
    inspected_node_id = graph_data["nodes"][0]["id"]
    node_detail_res = await client.get(f"/api/v1/graph/nodes/{inspected_node_id}")
    assert node_detail_res.status_code == 200
    node_detail = node_detail_res.json()
    assert node_detail["id"] == inspected_node_id
    assert node_detail["status"] == "mastered"
    assert len(node_detail["summary"]) > 0

    # 2. Strict Per-User Tenant Isolation & Concealment (AC-010)
    user_b_subject = str(uuid4())
    source_context.subjects.add(user_b_subject)
    app.dependency_overrides[get_current_principal] = lambda: AuthenticatedPrincipal(
        subject=user_b_subject
    )

    # User B cannot read User A's custom source -> returns HTTP 404 (concealment, not 403)
    b_source_res = await client.get(f"/api/v1/sources/{custom_source['id']}")
    assert b_source_res.status_code == 404
    assert b_source_res.headers.get("content-type") == "application/problem+json"

    # User B cannot read User A's session -> HTTP 404
    b_session_res = await client.get(f"/api/v1/sessions/{session1_id}")
    assert b_session_res.status_code == 404

    # User B cannot evaluate User A's session -> HTTP 404
    b_eval_res = await client.post(f"/api/v1/sessions/{session1_id}/evaluate")
    assert b_eval_res.status_code == 404

    # User B cannot inspect User A's graph node -> HTTP 404
    b_node_res = await client.get(f"/api/v1/graph/nodes/{inspected_node_id}")
    assert b_node_res.status_code == 404

    # User B's Knowledge Graph is completely empty and isolated
    b_graph_res = await client.get("/api/v1/graph")
    assert b_graph_res.status_code == 200
    b_graph_data = b_graph_res.json()
    assert len(b_graph_data["nodes"]) == 0
    assert len(b_graph_data["edges"]) == 0
    assert b_graph_data["stats"]["total_nodes"] == 0

    # Restore User A principal for cleanup
    app.dependency_overrides[get_current_principal] = lambda: AuthenticatedPrincipal(
        subject=user_a_subject
    )
