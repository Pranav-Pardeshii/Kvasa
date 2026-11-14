from typing import Any
from uuid import uuid4

import pytest

from app.api.v1.deps import AuthenticatedPrincipal, get_current_principal
from app.core.config import Settings

pytestmark = pytest.mark.skipif(
    not Settings().test_database_url,
    reason="Set APP_TEST_DATABASE_URL to an isolated PostgreSQL test database.",
)


async def test_evaluation_mints_concept_node_and_synthesizes_edges(
    source_context: Any,
) -> None:
    client = source_context.client

    # 1. Fetch curated tech source
    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    assert curated_res.status_code == 200
    articles = curated_res.json()
    assert len(articles) >= 1
    art1 = articles[0]

    # Create a related custom source in the same domain
    custom_res = await client.post(
        "/api/v1/sources",
        json={
            "title": "Paxos Distributed Consensus Protocol",
            "domain": "tech",
            "content_markdown": (
                "# Paxos Distributed Consensus Protocol\n\n"
                "Paxos achieves distributed agreement through two distinct phases: prepare-promise and accept-accepted. "
                "Because majorities always intersect by at least one common acceptor node, any accepted value survives failure."
            ),
        },
    )
    assert custom_res.status_code == 201
    art2 = custom_res.json()

    # 2. Complete and evaluate session 1 with score >= 70
    sess1_res = await client.post("/api/v1/sessions", json={"source_id": art1["id"]})
    assert sess1_res.status_code == 201
    sess1_id = sess1_res.json()["id"]

    turn1_res = await client.post(
        f"/api/v1/sessions/{sess1_id}/turns",
        json={
            "content": (
                "The core mechanism works because sequential log entries are flushed to persistent disk "
                "before in-memory changes are applied, ensuring crash durability and consistency therefore."
            )
        },
    )
    assert turn1_res.status_code == 200

    eval1_res = await client.post(f"/api/v1/sessions/{sess1_id}/evaluate")
    assert eval1_res.status_code == 200
    eval1_data = eval1_res.json()
    assert eval1_data["mastered"] is True
    assert eval1_data["overall_score"] >= 70

    # Verify Knowledge Graph has 1 mastered node
    graph1_res = await client.get("/api/v1/graph")
    assert graph1_res.status_code == 200
    graph1_data = graph1_res.json()
    assert len(graph1_data["nodes"]) == 1
    assert graph1_data["stats"]["total_nodes"] == 1
    assert graph1_data["stats"]["mastered_count"] == 1
    node1 = graph1_data["nodes"][0]
    assert node1["concept_name"] == art1["title"]
    assert node1["status"] == "mastered"
    assert node1["source_id"] == art1["id"]

    # 3. Complete and evaluate session 2 on second article
    sess2_res = await client.post("/api/v1/sessions", json={"source_id": art2["id"]})
    assert sess2_res.status_code == 201
    sess2_id = sess2_res.json()["id"]

    turn2_res = await client.post(
        f"/api/v1/sessions/{sess2_id}/turns",
        json={
            "content": (
                "This protocol ensures agreement across distributed replicas by requiring a majority quorum, "
                "because even if minority nodes fail or disconnect, the majority preserves the committed state."
            )
        },
    )
    assert turn2_res.status_code == 200

    eval2_res = await client.post(f"/api/v1/sessions/{sess2_id}/evaluate")
    assert eval2_res.status_code == 200
    assert eval2_res.json()["mastered"] is True

    # 4. Verify Knowledge Graph now has 2 nodes and a synthesized semantic edge
    graph2_res = await client.get("/api/v1/graph")
    assert graph2_res.status_code == 200
    graph2_data = graph2_res.json()
    assert len(graph2_data["nodes"]) == 2
    assert graph2_data["stats"]["total_nodes"] == 2
    assert graph2_data["stats"]["mastered_count"] == 2
    assert len(graph2_data["edges"]) >= 1

    edge = graph2_data["edges"][0]
    assert edge["source_concept_name"]
    assert edge["target_concept_name"]
    assert edge["relation_type"] in [
        "prerequisite_for",
        "causal_mechanism",
        "analogous_structure",
        "contrasts_with",
        "extends",
    ]
    assert len(edge["explanation"]) > 0
    assert 0.0 < edge["weight"] <= 1.0


async def test_graph_filters_by_status_and_domain(source_context: Any) -> None:
    client = source_context.client

    # Get a curated tech article and science article
    tech_res = await client.get("/api/v1/sources/curated?domain=tech")
    tech_art = tech_res.json()[0]

    # Create session on tech article
    sess_res = await client.post("/api/v1/sessions", json={"source_id": tech_art["id"]})
    sess_id = sess_res.json()["id"]

    # Short low-effort turn -> evaluation will yield low score (< 70)
    await client.post(
        f"/api/v1/sessions/{sess_id}/turns",
        json={"content": "It is just a tool for servers."},
    )
    eval_res = await client.post(f"/api/v1/sessions/{sess_id}/evaluate")
    assert eval_res.status_code == 200
    assert eval_res.json()["mastered"] is False

    # Filter graph by domain=tech
    graph_tech = await client.get("/api/v1/graph?domain=tech")
    assert graph_tech.status_code == 200
    tech_nodes = graph_tech.json()["nodes"]
    assert len(tech_nodes) == 1
    assert tech_nodes[0]["domain"] == "tech"

    # Filter graph by domain=science -> 0 nodes
    graph_sci = await client.get("/api/v1/graph?domain=science")
    assert graph_sci.status_code == 200
    assert len(graph_sci.json()["nodes"]) == 0

    # Filter graph by status=misconception or partial
    node_status = tech_nodes[0]["status"]
    filtered_status = await client.get(f"/api/v1/graph?status={node_status}")
    assert filtered_status.status_code == 200
    assert len(filtered_status.json()["nodes"]) == 1

    filtered_mastered = await client.get("/api/v1/graph?status=mastered")
    assert filtered_mastered.status_code == 200
    assert len(filtered_mastered.json()["nodes"]) == 0


async def test_get_node_detail_and_not_found(source_context: Any) -> None:
    client = source_context.client

    tech_res = await client.get("/api/v1/sources/curated?domain=tech")
    tech_art = tech_res.json()[0]

    sess_res = await client.post("/api/v1/sessions", json={"source_id": tech_art["id"]})
    sess_id = sess_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{sess_id}/turns",
        json={
            "content": "Sequential log entries are flushed to disk before memory pages mutate because it guarantees durability."
        },
    )
    await client.post(f"/api/v1/sessions/{sess_id}/evaluate")

    graph_res = await client.get("/api/v1/graph")
    node_id = graph_res.json()["nodes"][0]["id"]

    # 1. Fetch node detail
    detail_res = await client.get(f"/api/v1/graph/nodes/{node_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["id"] == node_id
    assert detail["concept_name"] == tech_art["title"]
    assert "edges" in detail

    # 2. Non-existent node returns 404 Problem Details
    missing_id = uuid4()
    not_found_res = await client.get(f"/api/v1/graph/nodes/{missing_id}")
    assert not_found_res.status_code == 404
    assert not_found_res.headers["content-type"] == "application/problem+json"


async def test_cross_user_isolation_ac_010(source_context: Any) -> None:
    client = source_context.client
    app = source_context.application
    user_a_subject = source_context.principal.subject

    # User A masters a concept
    tech_res = await client.get("/api/v1/sources/curated?domain=tech")
    tech_art = tech_res.json()[0]

    sess_res = await client.post("/api/v1/sessions", json={"source_id": tech_art["id"]})
    sess_id = sess_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{sess_id}/turns",
        json={
            "content": "Sequential log entries are flushed to disk before memory pages mutate because durability is ensured."
        },
    )
    await client.post(f"/api/v1/sessions/{sess_id}/evaluate")

    graph_a = await client.get("/api/v1/graph")
    user_a_node_id = graph_a.json()["nodes"][0]["id"]

    # Switch principal to User B
    user_b_subject = str(uuid4())
    source_context.subjects.add(user_b_subject)
    principal_b = AuthenticatedPrincipal(subject=user_b_subject)
    app.dependency_overrides[get_current_principal] = lambda: principal_b

    # User B's graph must be empty
    graph_b = await client.get("/api/v1/graph")
    assert graph_b.status_code == 200
    assert len(graph_b.json()["nodes"]) == 0
    assert graph_b.json()["stats"]["total_nodes"] == 0

    # User B cannot access User A's node -> returns HTTP 404 Problem Details (AC-010)
    b_detail_res = await client.get(f"/api/v1/graph/nodes/{user_a_node_id}")
    assert b_detail_res.status_code == 404
    assert b_detail_res.headers["content-type"] == "application/problem+json"

    # Restore User A principal
    app.dependency_overrides[get_current_principal] = lambda: AuthenticatedPrincipal(
        subject=user_a_subject
    )


async def test_prior_concept_grounding_ac_004(source_context: Any) -> None:
    client = source_context.client

    # 1. Master a first concept
    tech_res = await client.get("/api/v1/sources/curated?domain=tech")
    tech_art = tech_res.json()[0]

    sess1_res = await client.post("/api/v1/sessions", json={"source_id": tech_art["id"]})
    sess1_id = sess1_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{sess1_id}/turns",
        json={
            "content": (
                "Raft ensures distributed consensus by using majority quorums for leader election and log replication "
                "so that state machines deterministically apply identical transitions in order."
            )
        },
    )
    await client.post(f"/api/v1/sessions/{sess1_id}/evaluate")

    # Verify Concept 1 is mastered
    graph_res = await client.get("/api/v1/graph")
    assert graph_res.json()["stats"]["mastered_count"] == 1
    mastered_name = graph_res.json()["nodes"][0]["concept_name"]

    # 2. Start a session on a different source
    sci_res = await client.get("/api/v1/sources/curated?domain=science")
    sci_art = sci_res.json()[0]

    sess2_res = await client.post("/api/v1/sessions", json={"source_id": sci_art["id"]})
    sess2_id = sess2_res.json()["id"]

    # Submit turn and ensure it succeeds with student reply
    turn_res = await client.post(
        f"/api/v1/sessions/{sess2_id}/turns",
        json={
            "content": (
                "CRISPR-Cas9 acts like an adaptive immune mechanism by cleaving viral DNA sequences at targeted locations."
            )
        },
    )
    assert turn_res.status_code == 200
    student_reply = turn_res.json()["student_turn"]["content"]
    assert len(student_reply) > 0
    assert mastered_name == tech_art["title"]


async def test_recursive_cte_subgraph_traversal(source_context: Any) -> None:
    app = source_context.application
    session_factory = app.state.session_factory
    principal = source_context.principal

    from app.modules.knowledge_graph.repository import KnowledgeGraphRepository

    async with session_factory() as db_session:
        repo = KnowledgeGraphRepository(db_session)
        # Create 3 nodes A -> B -> C
        node_a = await repo.upsert_node(
            owner_subject=principal.subject,
            source_id=None,
            last_session_id=None,
            concept_name="Node A",
            domain="tech",
            status="mastered",
            summary="Node A summary",
            mastery_score=85,
            embedding=[0.1] * 8,
        )
        node_b = await repo.upsert_node(
            owner_subject=principal.subject,
            source_id=None,
            last_session_id=None,
            concept_name="Node B",
            domain="tech",
            status="mastered",
            summary="Node B summary",
            mastery_score=85,
            embedding=[0.2] * 8,
        )
        node_c = await repo.upsert_node(
            owner_subject=principal.subject,
            source_id=None,
            last_session_id=None,
            concept_name="Node C",
            domain="tech",
            status="mastered",
            summary="Node C summary",
            mastery_score=85,
            embedding=[0.3] * 8,
        )
        await db_session.flush()

        await repo.upsert_edge(
            owner_subject=principal.subject,
            source_node_id=node_a.id,
            target_node_id=node_b.id,
            relation_type="connects",
            explanation="A connects to B",
            weight=0.9,
        )
        await repo.upsert_edge(
            owner_subject=principal.subject,
            source_node_id=node_b.id,
            target_node_id=node_c.id,
            relation_type="connects",
            explanation="B connects to C",
            weight=0.9,
        )
        await db_session.commit()

        # 1-hop traversal from A -> reaches {A, B}
        hop1 = await repo.get_connected_node_ids_cte(node_a.id, principal.subject, max_depth=1)
        assert hop1 == {node_a.id, node_b.id}

        # 2-hop traversal from A -> reaches {A, B, C}
        hop2 = await repo.get_connected_node_ids_cte(node_a.id, principal.subject, max_depth=2)
        assert hop2 == {node_a.id, node_b.id, node_c.id}

        # 1-hop edges incident to node_a -> only A -> B
        edges_1 = await repo.get_edges_for_node(node_a.id, principal.subject, max_depth=1)
        assert len(edges_1) == 1
        assert edges_1[0][0].source_node_id == node_a.id
        assert edges_1[0][0].target_node_id == node_b.id

        # 2-hop edges in the induced subgraph -> returns both A -> B and B -> C
        edges_2 = await repo.get_edges_for_node(node_a.id, principal.subject, max_depth=2)
        assert len(edges_2) == 2
        edge_pairs = {(e[0].source_node_id, e[0].target_node_id) for e in edges_2}
        assert (node_a.id, node_b.id) in edge_pairs
        assert (node_b.id, node_c.id) in edge_pairs


async def test_mastered_node_does_not_regress_on_low_score_retry(source_context: Any) -> None:
    client = source_context.client

    # 1. Fetch a curated source
    curated_res = await client.get("/api/v1/sources/curated?domain=tech")
    assert curated_res.status_code == 200
    source_item = curated_res.json()[0]
    source_id = source_item["id"]

    # 2. Start session 1 and submit high-effort explanation
    sess1_res = await client.post("/api/v1/sessions", json={"source_id": source_id})
    assert sess1_res.status_code == 201
    sess1_id = sess1_res.json()["id"]

    turn1_res = await client.post(
        f"/api/v1/sessions/{sess1_id}/turns",
        json={
            "content": (
                "Sequential log entries are flushed to disk before memory pages mutate because durability is ensured "
                "and write-ahead logging guarantees atomic crash recovery for database transactions."
            )
        },
    )
    assert turn1_res.status_code == 200

    # Evaluate session 1 -> scores >= 70, status == "mastered"
    eval1_res = await client.post(f"/api/v1/sessions/{sess1_id}/evaluate")
    assert eval1_res.status_code == 200
    eval1_data = eval1_res.json()
    assert eval1_data["overall_score"] >= 70
    assert eval1_data["mastered"] is True
    initial_high_water_score = eval1_data["overall_score"]

    # Verify Knowledge Graph node is mastered
    graph1_res = await client.get("/api/v1/graph")
    assert graph1_res.status_code == 200
    graph1_nodes = graph1_res.json()["nodes"]
    assert len(graph1_nodes) == 1
    assert graph1_nodes[0]["status"] == "mastered"
    assert graph1_nodes[0]["mastery_score"] == initial_high_water_score
    initial_summary = graph1_nodes[0]["summary"]

    # Verify Profile concepts_mastered == 1
    prof1_res = await client.get("/api/v1/sessions/profile")
    assert prof1_res.status_code == 200
    assert prof1_res.json()["concepts_mastered"] == 1

    # 3. Start a retry session on the SAME source
    sess2_res = await client.post("/api/v1/sessions", json={"source_id": source_id})
    assert sess2_res.status_code == 201
    sess2_id = sess2_res.json()["id"]

    # Submit a short / low-effort turn (< 15 words) to yield score < 70 from mock judge
    turn2_res = await client.post(
        f"/api/v1/sessions/{sess2_id}/turns",
        json={"content": "It writes data."},
    )
    assert turn2_res.status_code == 200

    # Evaluate session 2 -> overall_score < 70, mastered is False
    eval2_res = await client.post(f"/api/v1/sessions/{sess2_id}/evaluate")
    assert eval2_res.status_code == 200
    eval2_data = eval2_res.json()
    assert eval2_data["overall_score"] < 70
    assert eval2_data["mastered"] is False

    # 4. Assert ConceptNode in Knowledge Graph remains "mastered" and preserves high-water score
    graph2_res = await client.get("/api/v1/graph")
    assert graph2_res.status_code == 200
    graph2_nodes = graph2_res.json()["nodes"]
    assert len(graph2_nodes) == 1
    assert graph2_nodes[0]["status"] == "mastered"
    assert graph2_nodes[0]["mastery_score"] == initial_high_water_score
    assert graph2_nodes[0]["summary"] == initial_summary

    # Assert Profile concepts_mastered remains 1
    prof2_res = await client.get("/api/v1/sessions/profile")
    assert prof2_res.status_code == 200
    assert prof2_res.json()["concepts_mastered"] == 1
