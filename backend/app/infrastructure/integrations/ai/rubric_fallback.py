import re
from typing import Literal

from pydantic import BaseModel, Field

ComprehensionStage = Literal[
    "confused",
    "grasping_basics",
    "probing_mechanisms",
    "ready_for_evaluation",
]


class RubricPayload(BaseModel):
    core_concepts: list[str] = Field(default_factory=list)
    causal_claims: list[str] = Field(default_factory=list)
    target_jargon: list[str] = Field(default_factory=list)
    common_misconceptions: list[str] = Field(default_factory=list)


class StudentTurnPayload(BaseModel):
    reply: str
    flagged_jargon: list[str] = Field(default_factory=list)
    comprehension_stage: ComprehensionStage = "confused"


def extract_fallback_rubric(title: str, content_markdown: str) -> RubricPayload:
    """Deterministically extracts a rubric from markdown structure when no API key is provided."""
    headings: list[str] = []
    for line in content_markdown.splitlines():
        line_str = line.strip()
        if line_str.startswith("#"):
            heading_text = re.sub(r"^#+\s*", "", line_str).strip()
            if heading_text and heading_text.lower() != title.lower():
                headings.append(heading_text)

    core_concepts = list(headings[:5]) if headings else []
    fallbacks = [title, f"{title} Fundamentals", "Core Principles", "Practical Applications"]
    for fb in fallbacks:
        if len(core_concepts) >= 3:
            break
        if fb not in core_concepts:
            core_concepts.append(fb)

    # Extract sentences with causal indicators
    sentences = re.split(r"(?<=[.!?])\s+", content_markdown)
    causal_indicators = [
        "because",
        "therefore",
        "leads to",
        "results in",
        "enables",
        "causes",
        "ensures",
        "by ",
        "relies on",
    ]
    causal_claims: list[str] = []
    for s in sentences:
        clean_s = s.strip().replace("\n", " ")
        if 25 < len(clean_s) < 200:
            if any(ind in clean_s.lower() for ind in causal_indicators):
                causal_claims.append(clean_s)
                if len(causal_claims) >= 4:
                    break

    if not causal_claims:
        causal_claims = [
            f"{title} establishes core causal mechanisms that govern system behavior.",
            f"Understanding the fundamental constraints directly enables predictable outcomes in {title}.",
            "Failure to account for underlying invariants leads to system breakdown.",
        ]

    # Extract technical terms / jargon
    words = re.findall(r"\b[A-Z][a-z]{3,}\b|\b[a-z]{5,}\b", content_markdown)
    common_words = {
        "about",
        "after",
        "again",
        "almost",
        "always",
        "another",
        "because",
        "before",
        "between",
        "could",
        "during",
        "every",
        "first",
        "great",
        "might",
        "never",
        "other",
        "people",
        "should",
        "their",
        "there",
        "these",
        "thing",
        "think",
        "those",
        "through",
        "under",
        "where",
        "which",
        "while",
        "would",
        "article",
        "section",
        "system",
        "content",
        "markdown",
    }
    candidate_jargon = [w.lower() for w in words if w.lower() not in common_words and len(w) > 5]
    seen: set[str] = set()
    deduped_jargon: list[str] = []
    for w in candidate_jargon:
        if w not in seen:
            seen.add(w)
            deduped_jargon.append(w)
            if len(deduped_jargon) >= 6:
                break

    if not deduped_jargon:
        deduped_jargon = ["heuristic", "paradigm", "invariant", "abstraction"]

    common_misconceptions = [
        f"Believing that {title} can be applied without understanding its prerequisites.",
        f"Confusing surface syntax or vocabulary with true operational comprehension of {title}.",
        "Assuming that correlation implies direct causation in the described mechanism.",
    ]

    return RubricPayload(
        core_concepts=core_concepts,
        causal_claims=causal_claims,
        target_jargon=deduped_jargon,
        common_misconceptions=common_misconceptions,
    )


def generate_fallback_student_turn(
    source_title: str,
    target_jargon: list[str],
    history: list[dict[str, str]],
    latest_user_explanation: str,
) -> StudentTurnPayload:
    """Deterministic offline fallback for Student AI responses."""
    lower_explanation = latest_user_explanation.lower()
    flagged: list[str] = []
    for term in target_jargon:
        clean_term = term.strip().lower()
        if not clean_term:
            continue
        pattern = r"\b" + re.escape(clean_term) + r"\b"
        if re.search(pattern, lower_explanation):
            flagged.append(clean_term)

    user_turn_count = sum(1 for turn in history if turn.get("role") == "user") + 1

    if flagged:
        primary_jargon = flagged[0]
        stage: ComprehensionStage = "confused" if user_turn_count <= 1 else "grasping_basics"
        reply = (
            f"Wait, you mentioned '{primary_jargon}', but I've never heard that word before! "
            f"Could you explain what '{primary_jargon}' actually means using an everyday analogy or simpler words?"
        )
        return StudentTurnPayload(
            reply=reply,
            flagged_jargon=flagged,
            comprehension_stage=stage,
        )

    if user_turn_count <= 1:
        stage = "grasping_basics"
        reply = (
            f"Okay, I think I follow the broad idea of {source_title}, but wait—how does the first step actually cause the next step? "
            "Could you walk me through what's happening under the hood?"
        )
    elif user_turn_count == 2:
        stage = "probing_mechanisms"
        reply = (
            "Oh, so it works like a coordinated chain reaction! "
            "What happens if one of the steps fails or gets delayed? How does the whole thing stay stable?"
        )
    else:
        stage = "ready_for_evaluation"
        reply = (
            "That makes a lot of sense now! The way you broke down the mechanism without using confusing buzzwords really helped it click for me. "
            "I feel like I actually understand how this works now. Ready for the Judge to evaluate your teaching?"
        )

    return StudentTurnPayload(
        reply=reply,
        flagged_jargon=[],
        comprehension_stage=stage,
    )
