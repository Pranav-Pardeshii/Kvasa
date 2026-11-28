"""Pure domain logic for epistemic ConceptNode status determination."""

from typing import Literal

ConceptNodeStatus = Literal["misaligned", "forming", "grounded", "synthesized"]


def determine_node_status(
    *,
    verified_pillar_indices: list[int],
    total_pillars: int,
    misconception_caught: str | None = None,
    unresolved_jargon: list[str] | None = None,
    stress_test_passed: bool = False,
    existing_status: str | None = None,
    has_synthesized_bridge: bool = False,
) -> ConceptNodeStatus:
    """Single authoritative source of truth for ConceptNode epistemic lifecycle status.

    Rules:
    1. If misconception_caught is non-empty AND existing_status not in ("grounded", "synthesized"):
       return "misaligned".
    2. If existing_status == "synthesized": return "synthesized".
    3. If existing_status == "grounded":
       return "synthesized" if has_synthesized_bridge else "grounded".
    4. All pillars verified AND not misconception_caught AND len(unresolved_jargon) == 0
       AND stress_test_passed:
       return "synthesized" if has_synthesized_bridge else "grounded".
    5. Otherwise: return "forming".
    """
    has_misconception = bool(misconception_caught and misconception_caught.strip())
    has_jargon_crutch = bool(unresolved_jargon and len(unresolved_jargon) > 0)

    if has_misconception and existing_status not in ("grounded", "synthesized"):
        return "misaligned"

    if existing_status == "synthesized":
        return "synthesized"

    if existing_status == "grounded":
        return "synthesized" if has_synthesized_bridge else "grounded"

    all_pillars_verified = total_pillars > 0 and len(set(verified_pillar_indices)) >= total_pillars
    if (
        all_pillars_verified
        and not has_misconception
        and not has_jargon_crutch
        and stress_test_passed
    ):
        return "synthesized" if has_synthesized_bridge else "grounded"

    return "forming"


__all__ = ["ConceptNodeStatus", "determine_node_status"]
