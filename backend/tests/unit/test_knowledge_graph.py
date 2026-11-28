import json
from typing import Any

import httpx

from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.infrastructure.integrations.ai.prompts import (
    build_catalog_selector_prompt,
    build_graph_synthesis_prompt,
)
from app.modules.knowledge_graph.domain import determine_node_status


def test_determine_node_status_authoritative_rules() -> None:
    # 1. Misconception caught -> misaligned (unless already grounded/synthesized)
    assert (
        determine_node_status(
            verified_pillar_indices=[0, 1, 2],
            total_pillars=3,
            misconception_caught="Reversed cause and effect.",
            unresolved_jargon=[],
            stress_test_passed=True,
        )
        == "misaligned"
    )
    assert (
        determine_node_status(
            verified_pillar_indices=[0, 1, 2],
            total_pillars=3,
            misconception_caught="Minor confusion on retry.",
            existing_status="grounded",
        )
        == "grounded"
    )

    # 2. Existing synthesized always remains synthesized
    assert (
        determine_node_status(
            verified_pillar_indices=[0],
            total_pillars=4,
            existing_status="synthesized",
        )
        == "synthesized"
    )

    # 3. Existing grounded promotes to synthesized only when bridged
    assert (
        determine_node_status(
            verified_pillar_indices=[0],
            total_pillars=4,
            existing_status="grounded",
            has_synthesized_bridge=False,
        )
        == "grounded"
    )
    assert (
        determine_node_status(
            verified_pillar_indices=[0],
            total_pillars=4,
            existing_status="grounded",
            has_synthesized_bridge=True,
        )
        == "synthesized"
    )

    # 4. Dual-gate grounding: ALL pillars + NO misconception + NO jargon + stress_test_passed
    assert (
        determine_node_status(
            verified_pillar_indices=[0, 1, 2],
            total_pillars=3,
            misconception_caught=None,
            unresolved_jargon=[],
            stress_test_passed=True,
            has_synthesized_bridge=False,
        )
        == "grounded"
    )
    assert (
        determine_node_status(
            verified_pillar_indices=[0, 1, 2],
            total_pillars=3,
            misconception_caught=None,
            unresolved_jargon=[],
            stress_test_passed=True,
            has_synthesized_bridge=True,
        )
        == "synthesized"
    )

    # 5. Dual-gate failures stay forming even with all pillars verified
    assert (
        determine_node_status(
            verified_pillar_indices=[0, 1, 2],
            total_pillars=3,
            misconception_caught=None,
            unresolved_jargon=["quorum"],
            stress_test_passed=True,
        )
        == "forming"
    )
    assert (
        determine_node_status(
            verified_pillar_indices=[0, 1, 2],
            total_pillars=3,
            misconception_caught=None,
            unresolved_jargon=[],
            stress_test_passed=False,
        )
        == "forming"
    )
    assert (
        determine_node_status(
            verified_pillar_indices=[0, 1],
            total_pillars=3,
            misconception_caught=None,
            unresolved_jargon=[],
            stress_test_passed=True,
        )
        == "forming"
    )


def test_build_catalog_selector_and_synthesis_prompts() -> None:
    candidates: list[dict[str, Any]] = [
        {
            "id": "11111111-1111-1111-1111-111111111111",
            "concept_name": "Write-Ahead Logging",
            "domain": "tech",
            "summary": "WAL guarantees durability by persisting sequential entries first.",
        }
    ]
    cat_prompt = build_catalog_selector_prompt(
        new_title="Raft Consensus",
        new_domain="tech",
        new_context="leader election, log replication",
        catalog_nodes=candidates,
        max_results=2,
    )
    assert "<catalog_nodes>" in cat_prompt
    assert "Write-Ahead Logging" in cat_prompt
    assert "Maximum Selections: 2" in cat_prompt

    synth_prompt = build_graph_synthesis_prompt(
        new_concept_title="Two-Phase Locking",
        new_concept_domain="tech",
        debrief_summary="Strong explanation of shared and exclusive lock phases.",
        verified_points=["Acquiring locks before mutating data", "Releasing locks upon commit"],
        candidate_past_nodes=candidates,
    )
    assert "Newly Grounded Concept: Two-Phase Locking" in synth_prompt
    assert "Write-Ahead Logging" in synth_prompt
    assert "11111111-1111-1111-1111-111111111111" in synth_prompt


async def test_select_relevant_prior_nodes_returns_empty_when_unrelated() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": json.dumps({"selected_node_ids": []})}}]},
            request=req,
        )

    client = GroqClient(api_key="test-key", transport=httpx.MockTransport(handler))
    selected = await client.select_relevant_prior_nodes(
        new_title="CRISPR-Cas9",
        new_domain="science",
        new_context="DNA cleavage trigger",
        catalog_nodes=[
            {
                "id": "11111111-1111-1111-1111-111111111111",
                "concept_name": "Comparative Advantage",
                "domain": "economics",
                "summary": "Opportunity cost specialization.",
            }
        ],
        max_results=2,
    )
    assert selected == []


async def test_groq_client_synthesize_graph_connections() -> None:
    client = GroqClient(api_key="test-key")
    candidates = [
        {
            "id": "22222222-2222-2222-2222-222222222222",
            "concept_name": "Database ACID Guarantees",
            "domain": "tech",
            "summary": "ACID properties govern transactional correctness.",
        }
    ]

    result = await client.synthesize_graph_connections(
        new_concept_title="Serializability",
        new_concept_domain="tech",
        debrief_summary="Explained conflict serializability and schedule graphs clearly.",
        verified_points=["Precedence graph cycle detection", "Isolation levels"],
        candidate_past_nodes=candidates,
    )

    assert result.node_summary
    assert len(result.edges) >= 1
    assert result.edges[0].target_node_id == "22222222-2222-2222-2222-222222222222"
    assert result.edges[0].relation_type in [
        "prerequisite_for",
        "causal_mechanism",
        "analogous_structure",
        "contrasts_with",
        "extends",
    ]
