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

    # 1. Discover & Read (Curated Feed & Ground-Truth Concealment)
    curated_items = (await client.get("/api/v1/sources/curated?domain=tech")).json()
    assert len(curated_items) >= 3  # Raft + WAL + CAP
    curated_article = curated_items[0]

    for sensitive_field in (
        "rubric",
        "core_concepts",
        "topic_hooks",
        "causal_claims",
        "target_jargon",
    ):
        assert sensitive_field not in curated_article

    article_detail = (await client.get(f"/api/v1/sources/{curated_article['id']}")).json()
    assert len(article_detail["content_markdown"]) > 50
    for sensitive_field in (
        "rubric",
        "core_concepts",
        "topic_hooks",
        "causal_claims",
        "target_jargon",
        "common_misconceptions",
    ):
        assert sensitive_field not in article_detail

    # 2. Custom Source Ingestion
    custom_ingest_payload = {
        "title": "Distributed State Machine Replication via Paxos",
        "domain": "tech",
        "content_markdown": (
            "# Distributed State Machine Replication via Paxos\n\n"
            "State machine replication ensures all replicas execute the exact same sequence of state transitions. "
            "Because a majority quorum intersects on at least one common acceptor node, any accepted proposal survives server crashes."
        ),
    }
    custom_source = (await client.post("/api/v1/sources", json=custom_ingest_payload)).json()
    assert custom_source["title"] == custom_ingest_payload["title"]

    # 3. Interactive Teaching — Text, Voice, & Nudge
    session1 = (
        await client.post("/api/v1/sessions", json={"source_id": curated_article["id"]})
    ).json()
    session1_id = session1["id"]
    assert session1["status"] == "active"

    jargon_data = (
        await client.post(
            f"/api/v1/sessions/{session1_id}/turns",
            json={"content": "In this protocol, Paxos nodes use an invariant with ballot numbers."},
        )
    ).json()
    assert len(jargon_data["student_turn"]["flagged_jargon"]) >= 1

    # Nudge on missing scope
    nudge_res = await client.post(f"/api/v1/sessions/{session1_id}/nudge")
    assert nudge_res.status_code == 200
    assert nudge_res.json()["student_turn"]["role"] == "student"

    await client.post(
        f"/api/v1/sessions/{session1_id}/turns",
        json={
            "content": (
                "Write-ahead logging works because the database records every incoming transaction to a permanent disk journal "
                "before modifying the data pages in memory, which causes safe recovery after power loss."
            )
        },
    )

    voice_data = (
        await client.post(
            f"/api/v1/sessions/{session1_id}/voice-turns",
            files={"audio": ("explanation.webm", b"RIFF....WAVEfmt ....data....", "audio/webm")},
        )
    ).json()
    assert voice_data["user_turn"]["input_mode"] == "voice"

    # 4. Epistemic Verification & Vault Telemetry
    eval1_data = (await client.post(f"/api/v1/sessions/{session1_id}/evaluate")).json()
    assert eval1_data["status"] == "completed"
    assert eval1_data["grounded"] is True
    assert eval1_data["node_status"] == "grounded"
    assert eval1_data["vault_telemetry"]["grounded_count"] == 1
    assert eval1_data["vault_telemetry"]["sessions_completed"] == 1

    # 5. Second session bridges first grounded concept -> Synthesized + Edge
    session2_id = (
        await client.post("/api/v1/sessions", json={"source_id": custom_source["id"]})
    ).json()["id"]
    await client.post(
        f"/api/v1/sessions/{session2_id}/turns",
        json={
            "content": (
                "Paxos guarantees consistency because proposals require agreement from a strict majority quorum, "
                "bridging directly to Raft consensus therefore preventing contradictory commits."
            )
        },
    )
    eval2_data = (await client.post(f"/api/v1/sessions/{session2_id}/evaluate")).json()
    assert eval2_data["grounded"] is True
    assert eval2_data["node_status"] == "synthesized"

    # Knowledge Graph
    graph_data = (await client.get("/api/v1/graph")).json()
    assert graph_data["stats"]["total_nodes"] == 2
    assert len(graph_data["edges"]) >= 1

    inspected_node_id = graph_data["nodes"][0]["id"]
    node_detail = (await client.get(f"/api/v1/graph/nodes/{inspected_node_id}")).json()
    assert node_detail["id"] == inspected_node_id
    assert "verified_pillar_indices" in node_detail
    assert node_detail["edge_count"] == len(node_detail["edges"])

    # Per-User Isolation (HTTP 404 concealment)
    user_b_subject = str(uuid4())
    source_context.subjects.add(user_b_subject)
    app.dependency_overrides[get_current_principal] = lambda: AuthenticatedPrincipal(
        subject=user_b_subject
    )

    assert (await client.get(f"/api/v1/sources/{custom_source['id']}")).status_code == 404
    assert (await client.get(f"/api/v1/sessions/{session1_id}")).status_code == 404
    assert (await client.post(f"/api/v1/sessions/{session1_id}/nudge")).status_code == 404
    assert (await client.post(f"/api/v1/sessions/{session1_id}/evaluate")).status_code == 404
    assert (await client.get(f"/api/v1/graph/nodes/{inspected_node_id}")).status_code == 404

    b_graph = (await client.get("/api/v1/graph")).json()
    assert b_graph["stats"]["total_nodes"] == 0

    app.dependency_overrides[get_current_principal] = lambda: AuthenticatedPrincipal(
        subject=user_a_subject
    )
