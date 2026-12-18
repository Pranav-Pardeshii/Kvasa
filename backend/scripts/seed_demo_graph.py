#!/usr/bin/env python3
"""Standalone dev-only script to seed a diverse demo Knowledge Graph for local stress-testing.

Never imported by application code or pytest. Refuses to execute when
``Settings().environment == "production"``.

Usage (from ``backend/``):
    uv run --locked python scripts/seed_demo_graph.py --owner-subject <supabase_user_uuid>
    uv run --locked python scripts/seed_demo_graph.py --owner-subject <supabase_user_uuid> --reset
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast
from uuid import UUID

from sqlalchemy import CursorResult, delete, select

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import Settings  # noqa: E402
from app.infrastructure.database.session import (  # noqa: E402
    create_database_engine,
    create_session_factory,
)
from app.modules.knowledge_graph.domain import ConceptNodeStatus  # noqa: E402
from app.modules.knowledge_graph.models import ConceptEdge, ConceptNode  # noqa: E402
from app.modules.knowledge_graph.schemas import DomainType  # noqa: E402


@dataclass(frozen=True)
class DemoNodeSpec:
    key: str
    concept_name: str
    domain: DomainType
    status: ConceptNodeStatus
    summary: str
    verified_pillar_indices: tuple[int, ...]
    total_pillars: int


@dataclass(frozen=True)
class DemoEdgeSpec:
    source_key: str
    target_key: str
    relation_type: str
    explanation: str
    weight: float


DEMO_NODES: tuple[DemoNodeSpec, ...] = (
    # Tech (5)
    DemoNodeSpec(
        key="N01",
        concept_name="State Machine Replication",
        domain="tech",
        status="synthesized",
        summary=(
            "Every server maintains identical state by executing the exact same ordered sequence "
            "of log commands through a deterministic state machine."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N02",
        concept_name="Raft Consensus",
        domain="tech",
        status="synthesized",
        summary=(
            "Combines heartbeat-guarded leader terms, randomized election timeouts, and "
            "majority-quorum log checks so committed entries survive crashes and partitions."
        ),
        verified_pillar_indices=(0, 1, 2, 3),
        total_pillars=4,
    ),
    DemoNodeSpec(
        key="N03",
        concept_name="Write-Ahead Logging",
        domain="tech",
        status="synthesized",
        summary=(
            "Guarantees crash durability by flushing sequential append-only log records to disk "
            "before mutating in-memory data pages."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N04",
        concept_name="CAP Theorem",
        domain="tech",
        status="grounded",
        summary=(
            "During a network partition, a distributed store must choose between rejecting "
            "requests for linearizable consistency or remaining available with potentially stale reads."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N05",
        concept_name="Byzantine Fault Tolerance",
        domain="tech",
        status="forming",
        summary=(
            "Tolerates arbitrary or adversarial node behavior using 3f + 1 replicas, though the "
            "view-change quorum intersection proof still needs clear plain-language defense."
        ),
        verified_pillar_indices=(0, 1),
        total_pillars=4,
    ),
    # Science (5)
    DemoNodeSpec(
        key="N06",
        concept_name="CRISPR-Cas9 Cleavage",
        domain="science",
        status="synthesized",
        summary=(
            "A programmable 20-nucleotide guide RNA directs Cas9 to complementary DNA only after "
            "adjacent PAM recognition, producing a double-strand break repaired by NHEJ or HDR."
        ),
        verified_pillar_indices=(0, 1, 2, 3),
        total_pillars=4,
    ),
    DemoNodeSpec(
        key="N07",
        concept_name="Natural Selection",
        domain="science",
        status="synthesized",
        summary=(
            "Heritable trait variation paired with differential reproductive success under "
            "environmental constraints shifts population allele frequencies across generations."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N08",
        concept_name="Homeostatic Feedback Loops",
        domain="science",
        status="synthesized",
        summary=(
            "Biological sensors detect deviations from physiological setpoints and drive opposing "
            "effectors to preserve internal stability against external fluctuations."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N09",
        concept_name="Cellular ATP Coupling",
        domain="science",
        status="grounded",
        summary=(
            "Cells drive thermodynamically unfavorable reactions by coupling them mechanically or "
            "chemically to exergonic hydrolysis of ATP's terminal phosphate bond."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N10",
        concept_name="Enzyme Allosteric Regulation",
        domain="science",
        status="misaligned",
        summary=(
            "Misconception caught: claimed competitive inhibitors permanently denature active "
            "sites instead of reversibly binding catalytic pockets or shifting conformational equilibria."
        ),
        verified_pillar_indices=(0,),
        total_pillars=3,
    ),
    # Psychology (5)
    DemoNodeSpec(
        key="N11",
        concept_name="Testing Effect",
        domain="psychology",
        status="synthesized",
        summary=(
            "Effortful active retrieval strengthens memory accessibility and reveals causal "
            "gaps far more durably than passive re-reading."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N12",
        concept_name="Spaced Repetition",
        domain="psychology",
        status="synthesized",
        summary=(
            "Timing active recall right before forgetting occurs creates desirable retrieval "
            "difficulty that stabilizes long-term synaptic consolidation."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N13",
        concept_name="Cognitive Dissonance",
        domain="psychology",
        status="synthesized",
        summary=(
            "Simultaneously holding conflicting beliefs or actions creates aversive tension that "
            "motivates post-hoc rationalization or attitude revision."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N14",
        concept_name="Working Memory Bottleneck",
        domain="psychology",
        status="grounded",
        summary=(
            "Attention holds only a few unchunked elements simultaneously, so organizing ideas "
            "into integrated schemas frees capacity for multi-step causal reasoning."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N15",
        concept_name="Operant Conditioning",
        domain="psychology",
        status="forming",
        summary=(
            "Reinforcement contingencies shape voluntary behavior rates, though variable-ratio "
            "extinction resistance still needs explicit boundary examples."
        ),
        verified_pillar_indices=(0,),
        total_pillars=3,
    ),
    # Economics (5)
    DemoNodeSpec(
        key="N16",
        concept_name="Opportunity Cost",
        domain="economics",
        status="synthesized",
        summary=(
            "Every resource choice incurs the full value of the highest-ranked forgone "
            "alternative rather than merely explicit accounting outlay."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N17",
        concept_name="Comparative Advantage",
        domain="economics",
        status="synthesized",
        summary=(
            "Specializing in goods with the lowest relative opportunity cost lets trading partners "
            "expand joint output even when one holds an absolute productivity advantage."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N18",
        concept_name="Incentive Compatibility",
        domain="economics",
        status="synthesized",
        summary=(
            "Mechanism rules align self-interested strategies with truthful preference revelation "
            "so agents cannot profit by misreporting private information."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N19",
        concept_name="Tragedy of the Commons",
        domain="economics",
        status="grounded",
        summary=(
            "Rivalrous non-excludable resources suffer systematic over-depletion because each "
            "user captures full marginal gain while socializing exhaustion costs."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N20",
        concept_name="Price Elasticity of Demand",
        domain="economics",
        status="forming",
        summary=(
            "Demand sensitivity reflects substitute availability and adjustment horizon, though "
            "tax incidence splitting across buyers and sellers remains partial."
        ),
        verified_pillar_indices=(0, 1),
        total_pillars=4,
    ),
    # Philosophy (5)
    DemoNodeSpec(
        key="N21",
        concept_name="Gettier Problem",
        domain="philosophy",
        status="synthesized",
        summary=(
            "Justified true belief fails to constitute knowledge whenever a belief happens to be "
            "true purely through epistemic luck disconnected from the justification."
        ),
        verified_pillar_indices=(0, 1, 2, 3),
        total_pillars=4,
    ),
    DemoNodeSpec(
        key="N22",
        concept_name="Falsificationism",
        domain="philosophy",
        status="synthesized",
        summary=(
            "Empirical theories earn scientific standing by making risky, refutable predictions "
            "rather than accumulating corroborating confirmations."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N23",
        concept_name="Veil of Ignorance",
        domain="philosophy",
        status="grounded",
        summary=(
            "Choosing institutional rules without knowing one's future talents or social station "
            "compels rational negotiators to safeguard the least advantaged position."
        ),
        verified_pillar_indices=(0, 1, 2),
        total_pillars=3,
    ),
    DemoNodeSpec(
        key="N24",
        concept_name="Bayesian Epistemology",
        domain="philosophy",
        status="forming",
        summary=(
            "Updates graded credences using likelihood ratios, though Dutch-book coherence "
            "constraints and prior sensitivity still need plain-language articulation."
        ),
        verified_pillar_indices=(0, 1),
        total_pillars=4,
    ),
    DemoNodeSpec(
        key="N25",
        concept_name="Moral Relativism",
        domain="philosophy",
        status="misaligned",
        summary=(
            "Misconception caught: conflated descriptive anthropological disagreement across "
            "cultures with normative proof that no ethical claims admit rational critique."
        ),
        verified_pillar_indices=(),
        total_pillars=3,
    ),
)

DEMO_EDGES: tuple[DemoEdgeSpec, ...] = (
    # prerequisite_for (7)
    DemoEdgeSpec(
        source_key="N01",
        target_key="N02",
        relation_type="prerequisite_for",
        explanation=(
            "State Machine Replication supplies the deterministic command-log execution model "
            "that Raft coordinates across unreliable networks."
        ),
        weight=0.95,
    ),
    DemoEdgeSpec(
        source_key="N03",
        target_key="N02",
        relation_type="prerequisite_for",
        explanation=(
            "Write-ahead disk persistence underpins how Raft nodes safely record log entries "
            "before acknowledging consensus votes or commits."
        ),
        weight=0.88,
    ),
    DemoEdgeSpec(
        source_key="N16",
        target_key="N17",
        relation_type="prerequisite_for",
        explanation=(
            "Identifying forgone alternatives via opportunity cost is required to determine "
            "which activity each trading partner performs at lower relative cost."
        ),
        weight=0.94,
    ),
    DemoEdgeSpec(
        source_key="N11",
        target_key="N12",
        relation_type="prerequisite_for",
        explanation=(
            "Retrieval-driven consolidation from the testing effect provides the memory "
            "strengthening mechanism scheduled by spaced repetition."
        ),
        weight=0.92,
    ),
    DemoEdgeSpec(
        source_key="N16",
        target_key="N18",
        relation_type="prerequisite_for",
        explanation=(
            "Mechanism designers model participants' opportunity costs when structuring rules "
            "that make truthful reporting dominant."
        ),
        weight=0.82,
    ),
    DemoEdgeSpec(
        source_key="N07",
        target_key="N06",
        relation_type="prerequisite_for",
        explanation=(
            "Evolutionary phage pressure under natural selection explains how bacteria evolved "
            "CRISPR-Cas9 adaptive immunity prior to biotechnology."
        ),
        weight=0.84,
    ),
    DemoEdgeSpec(
        source_key="N21",
        target_key="N22",
        relation_type="prerequisite_for",
        explanation=(
            "Recognizing how lucky coincidences defeat passive justification motivates "
            "falsificationism's demand for severe error-exposing tests."
        ),
        weight=0.79,
    ),
    # causal_mechanism (7)
    DemoEdgeSpec(
        source_key="N02",
        target_key="N01",
        relation_type="causal_mechanism",
        explanation=(
            "Raft's majority-quorum commit rule and election restriction cause every live replica "
            "to feed the same committed log sequence into its state machine."
        ),
        weight=0.93,
    ),
    DemoEdgeSpec(
        source_key="N08",
        target_key="N07",
        relation_type="causal_mechanism",
        explanation=(
            "Homeostatic feedback keeps organisms viable across environmental swings, shaping "
            "which heritable variants persist under natural selection."
        ),
        weight=0.76,
    ),
    DemoEdgeSpec(
        source_key="N12",
        target_key="N11",
        relation_type="causal_mechanism",
        explanation=(
            "Spacing practice drives controlled forgetting between sessions, amplifying the "
            "retrieval effort that powers the testing effect."
        ),
        weight=0.91,
    ),
    DemoEdgeSpec(
        source_key="N17",
        target_key="N16",
        relation_type="causal_mechanism",
        explanation=(
            "Specialization under comparative advantage shifts marginal production frontiers, "
            "altering relative opportunity costs across sectors."
        ),
        weight=0.81,
    ),
    DemoEdgeSpec(
        source_key="N13",
        target_key="N21",
        relation_type="causal_mechanism",
        explanation=(
            "Dissonance-driven rationalization shows how agents fabricate plausible-sounding "
            "justifications detached from truth-tracking conditions."
        ),
        weight=0.74,
    ),
    DemoEdgeSpec(
        source_key="N22",
        target_key="N06",
        relation_type="causal_mechanism",
        explanation=(
            "Falsificationist experimental design drives off-target cleavage screens and negative "
            "PAM controls to verify CRISPR-Cas9 specificity."
        ),
        weight=0.72,
    ),
    DemoEdgeSpec(
        source_key="N03",
        target_key="N01",
        relation_type="causal_mechanism",
        explanation=(
            "Sequential log flushing before page mutation prevents torn partial writes from "
            "diverging deterministic state machine replay."
        ),
        weight=0.87,
    ),
    # analogous_structure (7)
    DemoEdgeSpec(
        source_key="N02",
        target_key="N08",
        relation_type="analogous_structure",
        explanation=(
            "Periodic Raft heartbeats and timeout failovers mirror homeostatic sensors and "
            "effectors restoring cluster stability after disturbances."
        ),
        weight=0.78,
    ),
    DemoEdgeSpec(
        source_key="N18",
        target_key="N02",
        relation_type="analogous_structure",
        explanation=(
            "Incentive compatibility structures payoffs so global honesty holds automatically, "
            "analogous to quorum intersection preserving safety despite partial failures."
        ),
        weight=0.75,
    ),
    DemoEdgeSpec(
        source_key="N06",
        target_key="N03",
        relation_type="analogous_structure",
        explanation=(
            "Cas9's mandatory PAM gate before cutting DNA parallels Write-Ahead Logging's "
            "pre-mutation disk flush safeguard against self-corruption."
        ),
        weight=0.8,
    ),
    DemoEdgeSpec(
        source_key="N11",
        target_key="N22",
        relation_type="analogous_structure",
        explanation=(
            "Active retrieval exposes illusions of competence in learners much as falsification "
            "experiments expose brittle hypotheses in science."
        ),
        weight=0.85,
    ),
    DemoEdgeSpec(
        source_key="N07",
        target_key="N17",
        relation_type="analogous_structure",
        explanation=(
            "Ecological niche differentiation under selection mirrors comparative advantage "
            "allocating effort to the lowest relative opportunity cost."
        ),
        weight=0.77,
    ),
    DemoEdgeSpec(
        source_key="N13",
        target_key="N08",
        relation_type="analogous_structure",
        explanation=(
            "Cognitive dissonance reduction operates like a psychological feedback loop "
            "restoring internal belief consistency when actions and values diverge."
        ),
        weight=0.73,
    ),
    DemoEdgeSpec(
        source_key="N12",
        target_key="N02",
        relation_type="analogous_structure",
        explanation=(
            "Staggered spacing intervals desynchronize recall windows just as randomized "
            "election timeouts break symmetric split votes."
        ),
        weight=0.68,
    ),
    # contrasts_with (7)
    DemoEdgeSpec(
        source_key="N13",
        target_key="N22",
        relation_type="contrasts_with",
        explanation=(
            "Cognitive dissonance protects prior beliefs through rationalization, whereas "
            "falsificationism actively seeks observations that overturn favored claims."
        ),
        weight=0.86,
    ),
    DemoEdgeSpec(
        source_key="N02",
        target_key="N07",
        relation_type="contrasts_with",
        explanation=(
            "Raft enforces single-leader global serialization per term, contrasting with "
            "blind decentralized variation in natural selection."
        ),
        weight=0.66,
    ),
    DemoEdgeSpec(
        source_key="N11",
        target_key="N13",
        relation_type="contrasts_with",
        explanation=(
            "Testing forces honest confrontation with missing recall, contrasting with "
            "dissonance-driven avoidance of disconfirming feedback."
        ),
        weight=0.71,
    ),
    DemoEdgeSpec(
        source_key="N18",
        target_key="N16",
        relation_type="contrasts_with",
        explanation=(
            "Incentive compatibility engineers formal rules to align choices, contrasting with "
            "uncoordinated opportunity-cost trade-offs."
        ),
        weight=0.69,
    ),
    DemoEdgeSpec(
        source_key="N06",
        target_key="N07",
        relation_type="contrasts_with",
        explanation=(
            "CRISPR-Cas9 applies directed programmable edits to specific loci, contrasting with "
            "undirected random mutation in Darwinian selection."
        ),
        weight=0.83,
    ),
    DemoEdgeSpec(
        source_key="N21",
        target_key="N13",
        relation_type="contrasts_with",
        explanation=(
            "Gettier counterexamples demand objective truth-tracking justification, contrasting "
            "with subjective coherence manufactured to quiet cognitive dissonance."
        ),
        weight=0.74,
    ),
    DemoEdgeSpec(
        source_key="N03",
        target_key="N12",
        relation_type="contrasts_with",
        explanation=(
            "Write-ahead logging enforces immediate sequential durability, contrasting with "
            "spaced repetition's deliberate delay before re-encoding."
        ),
        weight=0.62,
    ),
    # extends (7)
    DemoEdgeSpec(
        source_key="N02",
        target_key="N03",
        relation_type="extends",
        explanation=(
            "Raft extends single-machine write-ahead logging into a distributed replicated log "
            "protected by majority quorum overlap."
        ),
        weight=0.89,
    ),
    DemoEdgeSpec(
        source_key="N17",
        target_key="N18",
        relation_type="extends",
        explanation=(
            "Comparative advantage extends into mechanism design when multi-party specialization "
            "must remain incentive-compatible under private information."
        ),
        weight=0.79,
    ),
    DemoEdgeSpec(
        source_key="N22",
        target_key="N21",
        relation_type="extends",
        explanation=(
            "Falsificationism extends Gettier-style skepticism of lucky confirmation by "
            "centering scientific rigor on refutation attempts."
        ),
        weight=0.76,
    ),
    DemoEdgeSpec(
        source_key="N08",
        target_key="N06",
        relation_type="extends",
        explanation=(
            "Synthetic biology extends natural homeostatic feedback by wiring CRISPR-based "
            "repression circuits into programmable cellular controllers."
        ),
        weight=0.75,
    ),
    DemoEdgeSpec(
        source_key="N18",
        target_key="N17",
        relation_type="extends",
        explanation=(
            "Incentive-compatible auction and trade mechanisms extend comparative advantage so "
            "participants truthfully reveal relative costs."
        ),
        weight=0.8,
    ),
    DemoEdgeSpec(
        source_key="N22",
        target_key="N07",
        relation_type="extends",
        explanation=(
            "Falsificationism extends evolutionary explanation by requiring specific testable "
            "selection predictions rather than retrospective adaptation stories."
        ),
        weight=0.73,
    ),
    DemoEdgeSpec(
        source_key="N07",
        target_key="N13",
        relation_type="extends",
        explanation=(
            "Evolutionary cognitive science extends natural selection to explain dissonance "
            "rationalization as a social coherence and reputation heuristic."
        ),
        weight=0.7,
    ),
)


def _validate_seed_catalog() -> None:
    node_by_key = {node.key: node for node in DEMO_NODES}
    if len(DEMO_NODES) != 25 or len(node_by_key) != 25:
        raise ValueError(f"Expected 25 unique demo nodes, got {len(DEMO_NODES)}")
    seen_pairs: set[tuple[str, str]] = set()
    connected_keys: set[str] = set()
    for edge in DEMO_EDGES:
        if edge.source_key not in node_by_key or edge.target_key not in node_by_key:
            raise ValueError(f"Unknown edge endpoint: {edge.source_key} -> {edge.target_key}")
        if edge.source_key == edge.target_key:
            raise ValueError(f"Self-loop edge not permitted: {edge.source_key}")
        pair = (edge.source_key, edge.target_key)
        if pair in seen_pairs:
            raise ValueError(f"Duplicate directed edge pair: {pair}")
        seen_pairs.add(pair)
        connected_keys.add(edge.source_key)
        connected_keys.add(edge.target_key)

    for key, node in node_by_key.items():
        if node.status == "synthesized" and key not in connected_keys:
            raise ValueError(f"Synthesized node {key} ({node.concept_name}) has no edges")
        if node.status == "grounded" and key in connected_keys:
            raise ValueError(f"Grounded node {key} ({node.concept_name}) should not have edges")


async def seed_demo_graph(*, owner_subject: str, reset: bool) -> int:
    _validate_seed_catalog()
    importlib.import_module("app.infrastructure.database.model_registry")
    settings = Settings()

    if settings.environment == "production":
        sys.stderr.write(
            "Refusing to run seed_demo_graph.py when APP_ENVIRONMENT is 'production'.\n"
        )
        return 2

    if not settings.database_url or not settings.database_url.strip():
        sys.stderr.write("Error: APP_DATABASE_URL must be configured to seed the demo graph.\n")
        return 2

    engine = create_database_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    deleted_edges = 0
    deleted_nodes = 0
    created_nodes = 0
    reused_nodes = 0
    created_edges = 0
    updated_edges = 0

    try:
        async with session_factory() as session:
            if reset:
                edge_del_res = cast(
                    CursorResult[Any],
                    await session.execute(
                        delete(ConceptEdge).where(ConceptEdge.owner_subject == owner_subject)
                    ),
                )
                node_del_res = cast(
                    CursorResult[Any],
                    await session.execute(
                        delete(ConceptNode).where(ConceptNode.owner_subject == owner_subject)
                    ),
                )
                deleted_edges = int(edge_del_res.rowcount or 0)
                deleted_nodes = int(node_del_res.rowcount or 0)
                await session.flush()

            existing_nodes_res = await session.execute(
                select(ConceptNode).where(ConceptNode.owner_subject == owner_subject)
            )
            existing_by_name: dict[str, ConceptNode] = {
                node.concept_name: node for node in existing_nodes_res.scalars().all()
            }

            node_id_by_key: dict[str, UUID] = {}
            for spec in DEMO_NODES:
                existing = existing_by_name.get(spec.concept_name)
                if existing is not None:
                    node_id_by_key[spec.key] = existing.id
                    reused_nodes += 1
                    continue
                new_node = ConceptNode(
                    owner_subject=owner_subject,
                    source_id=None,
                    last_session_id=None,
                    concept_name=spec.concept_name,
                    domain=spec.domain,
                    status=spec.status,
                    summary=spec.summary,
                    verified_pillar_indices=list(spec.verified_pillar_indices),
                    total_pillars=spec.total_pillars,
                )
                session.add(new_node)
                await session.flush()
                node_id_by_key[spec.key] = new_node.id
                created_nodes += 1

            existing_edges_res = await session.execute(
                select(ConceptEdge).where(ConceptEdge.owner_subject == owner_subject)
            )
            existing_edge_by_pair: dict[tuple[UUID, UUID], ConceptEdge] = {
                (edge.source_node_id, edge.target_node_id): edge
                for edge in existing_edges_res.scalars().all()
            }

            for edge_spec in DEMO_EDGES:
                src_id = node_id_by_key[edge_spec.source_key]
                dst_id = node_id_by_key[edge_spec.target_key]
                existing_edge = existing_edge_by_pair.get((src_id, dst_id))
                if existing_edge is not None:
                    existing_edge.relation_type = edge_spec.relation_type
                    existing_edge.explanation = edge_spec.explanation
                    existing_edge.weight = edge_spec.weight
                    updated_edges += 1
                else:
                    new_edge = ConceptEdge(
                        owner_subject=owner_subject,
                        source_node_id=src_id,
                        target_node_id=dst_id,
                        relation_type=edge_spec.relation_type,
                        explanation=edge_spec.explanation,
                        weight=edge_spec.weight,
                    )
                    session.add(new_edge)
                    created_edges += 1

            await session.commit()
    finally:
        await engine.dispose()

    print(f"Seeded demo Knowledge Graph for owner_subject={owner_subject}")
    if reset:
        print(f"  Reset removed: {deleted_nodes} nodes, {deleted_edges} edges")
    print(f"  Nodes: {created_nodes} created, {reused_nodes} existing (catalog={len(DEMO_NODES)})")
    print(f"  Edges: {created_edges} created, {updated_edges} updated (catalog={len(DEMO_EDGES)})")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--owner-subject",
        required=True,
        help="Supabase user UUID (JWT sub) that owns the seeded demo graph.",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing concept_edges and concept_nodes for owner_subject before seeding.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    owner_subject = str(args.owner_subject).strip()
    if not owner_subject:
        sys.stderr.write("Error: --owner-subject cannot be empty.\n")
        sys.exit(2)

    exit_code = asyncio.run(seed_demo_graph(owner_subject=owner_subject, reset=bool(args.reset)))
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
