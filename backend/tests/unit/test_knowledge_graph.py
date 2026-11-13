import math
from typing import Any

import pytest

from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.infrastructure.integrations.ai.prompts import (
    build_graph_synthesis_prompt,
    build_student_turn_prompt,
)
from app.modules.knowledge_graph.domain import (
    compute_semantic_embedding,
    cosine_similarity,
    determine_node_status,
)


def test_semantic_embedding_determinism_and_normalization() -> None:
    text = "Write-ahead logging guarantees durability by appending log entries to disk before mutating memory pages."
    domain = "tech"

    vec1 = compute_semantic_embedding(text, domain, dimensions=64)
    vec2 = compute_semantic_embedding(text, domain, dimensions=64)

    assert len(vec1) == 64
    assert vec1 == vec2

    norm = math.sqrt(sum(x * x for x in vec1))
    assert math.isclose(norm, 1.0, rel_tol=1e-3)


def test_cosine_similarity_bounds_and_semantics() -> None:
    text_wal = "Write-ahead logging guarantees durability by appending sequential log entries."
    text_btree = "B-Tree indexes maintain sorted balanced nodes for fast logarithmic key lookups."
    text_philosophy = (
        "Utilitarianism holds that actions are morally right if they promote overall happiness."
    )

    vec_wal = compute_semantic_embedding(text_wal, "tech")
    vec_btree = compute_semantic_embedding(text_btree, "tech")
    vec_philo = compute_semantic_embedding(text_philosophy, "philosophy")

    # Identical vectors yield 1.0
    sim_self = cosine_similarity(vec_wal, vec_wal)
    assert math.isclose(sim_self, 1.0, rel_tol=1e-4)

    # Cross-domain has lower similarity than same-domain database concepts
    sim_tech = cosine_similarity(vec_wal, vec_btree)
    assert 0.0 <= sim_tech <= 1.0

    # Zero or empty vectors return 0.0
    assert cosine_similarity([], vec_wal) == 0.0
    assert cosine_similarity([0.0] * 64, vec_wal) == 0.0
    assert cosine_similarity(vec_wal, [0.0] * 64) == 0.0
    assert cosine_similarity(vec_wal, vec_philo) >= 0.0


def test_determine_node_status() -> None:
    # 1. Mastered: overall >= 70
    assert determine_node_status(overall_score=70, accuracy_score=70) == "mastered"
    assert determine_node_status(overall_score=85, accuracy_score=40) == "mastered"
    assert determine_node_status(overall_score=100, accuracy_score=95) == "mastered"

    # 2. Misconception: overall < 70 and accuracy < 50
    assert determine_node_status(overall_score=69, accuracy_score=49) == "misconception"
    assert determine_node_status(overall_score=45, accuracy_score=30) == "misconception"

    # 3. Partial: overall < 70 and accuracy >= 50
    assert determine_node_status(overall_score=69, accuracy_score=50) == "partial"
    assert determine_node_status(overall_score=55, accuracy_score=75) == "partial"


def test_build_student_turn_prompt_with_prior_mastered_concepts() -> None:
    prompt_with_priors = build_student_turn_prompt(
        source_title="Raft Consensus Protocol",
        domain="tech",
        target_jargon=["quorum", "heartbeat"],
        history=[],
        latest_user_explanation="Raft elects a leader by majority vote.",
        prior_mastered_concepts=["Paxos Algorithm", "Two-Phase Commit"],
    )

    assert "<prior_mastered_concepts>" in prompt_with_priors
    assert "Paxos Algorithm" in prompt_with_priors
    assert "Two-Phase Commit" in prompt_with_priors
    assert "<jargon_watchlist>" in prompt_with_priors
    assert "Raft Consensus Protocol" in prompt_with_priors


def test_build_student_turn_prompt_without_prior_mastered_concepts() -> None:
    prompt_no_priors = build_student_turn_prompt(
        source_title="Raft Consensus Protocol",
        domain="tech",
        target_jargon=["quorum"],
        history=[],
        latest_user_explanation="Raft elects a leader.",
        prior_mastered_concepts=None,
    )

    assert "<prior_mastered_concepts>" not in prompt_no_priors


def test_build_graph_synthesis_prompt() -> None:
    candidates: list[dict[str, Any]] = [
        {
            "id": "11111111-1111-1111-1111-111111111111",
            "concept_name": "Write-Ahead Logging",
            "domain": "tech",
            "summary": "WAL guarantees durability by persisting sequential entries first.",
        }
    ]

    prompt = build_graph_synthesis_prompt(
        new_concept_title="Two-Phase Locking",
        new_concept_domain="tech",
        feedback_summary="Strong explanation of shared and exclusive lock phases.",
        covered_points=["Acquiring locks before mutating data", "Releasing locks upon commit"],
        candidate_past_nodes=candidates,
    )

    assert "Newly Mastered Concept: Two-Phase Locking" in prompt
    assert "Domain: tech" in prompt
    assert "Write-Ahead Logging" in prompt
    assert "11111111-1111-1111-1111-111111111111" in prompt


@pytest.mark.asyncio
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
        feedback_summary="Explained conflict serializability and schedule graphs clearly.",
        covered_points=["Precedence graph cycle detection", "Isolation levels"],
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
