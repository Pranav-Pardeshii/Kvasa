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

    tech_articles = (await client.get("/api/v1/sources/curated?domain=tech")).json()
    art1 = tech_articles[0]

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

    # Session 1 -> grounded
    sess1_id = (await client.post("/api/v1/sessions", json={"source_id": art1["id"]})).json()["id"]
    await client.post(
        f"/api/v1/sessions/{sess1_id}/turns",
        json={
            "content": (
                "The core mechanism works because sequential log entries are flushed to persistent disk "
                "before in-memory changes are applied, ensuring crash durability and consistency therefore."
            )
        },
    )
    eval1_data = (await client.post(f"/api/v1/sessions/{sess1_id}/evaluate")).json()
    assert eval1_data["grounded"] is True
    assert eval1_data["node_status"] == "grounded"

    graph1_data = (await client.get("/api/v1/graph")).json()
    assert graph1_data["stats"]["total_nodes"] == 1
    assert graph1_data["stats"]["grounded_count"] == 1
    assert graph1_data["nodes"][0]["status"] == "grounded"

    # Session 2 on related tech source -> synthesizes edge
    sess2_id = (await client.post("/api/v1/sessions", json={"source_id": art2["id"]})).json()["id"]
    await client.post(
        f"/api/v1/sessions/{sess2_id}/turns",
        json={
            "content": (
                "This protocol ensures agreement across distributed replicas by requiring a majority quorum, "
                "because even if minority nodes fail or disconnect, the majority preserves the committed state."
            )
        },
    )
    eval2_data = (await client.post(f"/api/v1/sessions/{sess2_id}/evaluate")).json()
    assert eval2_data["grounded"] is True
    assert eval2_data["node_status"] == "synthesized"

    graph2_data = (await client.get("/api/v1/graph")).json()
    assert graph2_data["stats"]["total_nodes"] == 2
    assert len(graph2_data["edges"]) >= 1
    assert graph2_data["vault_telemetry"]["total_synapses"] >= 1


async def test_retroactive_synthesized_promotion_when_bridging_prior_node(
    source_context: Any,
) -> None:
    client = source_context.client

    tech_articles = (await client.get("/api/v1/sources/curated?domain=tech")).json()
    raft_art = tech_articles[0]
    wal_art = next(a for a in tech_articles if "Write-Ahead Logging" in a["title"])

    # 1. Ground Raft first -> status == "grounded"
    s1_id = (await client.post("/api/v1/sessions", json={"source_id": raft_art["id"]})).json()["id"]
    await client.post(
        f"/api/v1/sessions/{s1_id}/turns",
        json={
            "content": (
                "Raft uses state machine replication and randomized leader election because "
                "majority quorums guarantee committed entries survive crashes therefore ensuring safety."
            )
        },
    )
    eval1 = (await client.post(f"/api/v1/sessions/{s1_id}/evaluate")).json()
    assert eval1["node_status"] == "grounded"

    # 2. Start session on WAL (catalog selector matches Raft as prior node) and explicitly bridge Raft
    s2_id = (await client.post("/api/v1/sessions", json={"source_id": wal_art["id"]})).json()["id"]
    await client.post(
        f"/api/v1/sessions/{s2_id}/turns",
        json={
            "content": (
                "Write-ahead logging flushes sequential logs before mutating pages because it guarantees "
                "durability, and this directly bridges to Raft where replicated logs preserve state across crashes."
            )
        },
    )
    eval2 = (await client.post(f"/api/v1/sessions/{s2_id}/evaluate")).json()
    assert eval2["node_status"] == "synthesized"
    assert len(eval2["referenced_prior_node_ids"]) >= 1

    # 3. Verify BOTH WAL and the bridged prior Raft node are now "synthesized"!
    graph = (await client.get("/api/v1/graph")).json()
    statuses = {n["source_id"]: n["status"] for n in graph["nodes"]}
    assert statuses[wal_art["id"]] == "synthesized"
    assert statuses[raft_art["id"]] == "synthesized"
    assert graph["stats"]["synthesized_count"] == 2


async def test_graph_filters_by_status_and_domain(source_context: Any) -> None:
    client = source_context.client

    tech_art = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]
    sess_id = (await client.post("/api/v1/sessions", json={"source_id": tech_art["id"]})).json()[
        "id"
    ]

    await client.post(
        f"/api/v1/sessions/{sess_id}/turns",
        json={"content": "It is just a tool for servers."},
    )
    eval_res = await client.post(f"/api/v1/sessions/{sess_id}/evaluate")
    assert eval_res.json()["grounded"] is False

    tech_nodes = (await client.get("/api/v1/graph?domain=tech")).json()["nodes"]
    assert len(tech_nodes) == 1
    assert tech_nodes[0]["status"] == "forming"

    assert len((await client.get("/api/v1/graph?domain=science")).json()["nodes"]) == 0
    assert len((await client.get("/api/v1/graph?status=forming")).json()["nodes"]) == 1
    assert len((await client.get("/api/v1/graph?status=grounded")).json()["nodes"]) == 0


async def test_get_node_detail_includes_pillars_and_edge_count(source_context: Any) -> None:
    client = source_context.client

    tech_art = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]
    sess_id = (await client.post("/api/v1/sessions", json={"source_id": tech_art["id"]})).json()[
        "id"
    ]

    await client.post(
        f"/api/v1/sessions/{sess_id}/turns",
        json={
            "content": "Sequential log entries are flushed to disk before memory pages mutate because it guarantees durability."
        },
    )
    await client.post(f"/api/v1/sessions/{sess_id}/evaluate")

    node_id = (await client.get("/api/v1/graph")).json()["nodes"][0]["id"]

    detail_res = await client.get(f"/api/v1/graph/nodes/{node_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["id"] == node_id
    assert detail["concept_name"] == tech_art["title"]
    assert "verified_pillar_indices" in detail
    assert detail["total_pillars"] > 0
    assert detail["edge_count"] == len(detail["edges"])
    assert "mastery_score" not in detail

    not_found_res = await client.get(f"/api/v1/graph/nodes/{uuid4()}")
    assert not_found_res.status_code == 404
    assert not_found_res.headers["content-type"] == "application/problem+json"


async def test_cross_user_isolation_ac_010(source_context: Any) -> None:
    client = source_context.client
    app = source_context.application
    user_a_subject = source_context.principal.subject

    tech_art = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]
    sess_id = (await client.post("/api/v1/sessions", json={"source_id": tech_art["id"]})).json()[
        "id"
    ]

    await client.post(
        f"/api/v1/sessions/{sess_id}/turns",
        json={
            "content": "Sequential log entries are flushed to disk before memory pages mutate because durability is ensured."
        },
    )
    await client.post(f"/api/v1/sessions/{sess_id}/evaluate")

    user_a_node_id = (await client.get("/api/v1/graph")).json()["nodes"][0]["id"]

    user_b_subject = str(uuid4())
    source_context.subjects.add(user_b_subject)
    app.dependency_overrides[get_current_principal] = lambda: AuthenticatedPrincipal(
        subject=user_b_subject
    )

    graph_b = (await client.get("/api/v1/graph")).json()
    assert len(graph_b["nodes"]) == 0
    assert graph_b["stats"]["total_nodes"] == 0

    b_detail_res = await client.get(f"/api/v1/graph/nodes/{user_a_node_id}")
    assert b_detail_res.status_code == 404
    assert b_detail_res.headers["content-type"] == "application/problem+json"

    app.dependency_overrides[get_current_principal] = lambda: AuthenticatedPrincipal(
        subject=user_a_subject
    )


async def test_recursive_cte_subgraph_traversal(source_context: Any) -> None:
    app = source_context.application
    session_factory = app.state.session_factory
    principal = source_context.principal

    from app.modules.knowledge_graph.repository import KnowledgeGraphRepository

    async with session_factory() as db_session:
        repo = KnowledgeGraphRepository(db_session)
        node_a = await repo.upsert_node(
            owner_subject=principal.subject,
            source_id=None,
            last_session_id=None,
            concept_name="Node A",
            domain="tech",
            status="grounded",
            summary="Node A summary",
            verified_pillar_indices=[0, 1],
            total_pillars=2,
        )
        node_b = await repo.upsert_node(
            owner_subject=principal.subject,
            source_id=None,
            last_session_id=None,
            concept_name="Node B",
            domain="tech",
            status="grounded",
            summary="Node B summary",
            verified_pillar_indices=[0, 1],
            total_pillars=2,
        )
        node_c = await repo.upsert_node(
            owner_subject=principal.subject,
            source_id=None,
            last_session_id=None,
            concept_name="Node C",
            domain="tech",
            status="grounded",
            summary="Node C summary",
            verified_pillar_indices=[0, 1],
            total_pillars=2,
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

        assert await repo.get_connected_node_ids_cte(node_a.id, principal.subject, max_depth=1) == {
            node_a.id,
            node_b.id,
        }
        assert await repo.get_connected_node_ids_cte(node_a.id, principal.subject, max_depth=2) == {
            node_a.id,
            node_b.id,
            node_c.id,
        }
        edges_1 = await repo.get_edges_for_node(node_a.id, principal.subject, max_depth=1)
        assert len(edges_1) == 1
        edges_2 = await repo.get_edges_for_node(node_a.id, principal.subject, max_depth=2)
        assert len(edges_2) == 2


async def test_grounded_node_does_not_regress_on_low_effort_retry(source_context: Any) -> None:
    client = source_context.client

    source_item = (await client.get("/api/v1/sources/curated?domain=tech")).json()[0]
    source_id = source_item["id"]

    sess1_id = (await client.post("/api/v1/sessions", json={"source_id": source_id})).json()["id"]
    await client.post(
        f"/api/v1/sessions/{sess1_id}/turns",
        json={
            "content": (
                "Sequential log entries are flushed to disk before memory pages mutate because durability is ensured "
                "and write-ahead logging guarantees atomic crash recovery for database transactions."
            )
        },
    )
    eval1_data = (await client.post(f"/api/v1/sessions/{sess1_id}/evaluate")).json()
    assert eval1_data["grounded"] is True

    graph1_nodes = (await client.get("/api/v1/graph")).json()["nodes"]
    assert graph1_nodes[0]["status"] == "grounded"
    initial_summary = graph1_nodes[0]["summary"]

    # Retry with low-effort explanation
    sess2_id = (await client.post("/api/v1/sessions", json={"source_id": source_id})).json()["id"]
    await client.post(
        f"/api/v1/sessions/{sess2_id}/turns",
        json={"content": "It writes data."},
    )
    eval2_data = (await client.post(f"/api/v1/sessions/{sess2_id}/evaluate")).json()
    assert eval2_data["grounded"] is True  # Node retains grounded status

    graph2_nodes = (await client.get("/api/v1/graph")).json()["nodes"]
    assert graph2_nodes[0]["status"] == "grounded"
    assert graph2_nodes[0]["summary"] == initial_summary
