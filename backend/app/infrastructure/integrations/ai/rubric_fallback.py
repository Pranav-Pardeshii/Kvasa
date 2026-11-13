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


class JudgeEvaluationPayload(BaseModel):
    accuracy_score: int
    clarity_score: int
    jargon_simplicity_score: int
    completeness_score: int
    overall_score: int
    covered_points: list[str] = Field(default_factory=list)
    missed_points: list[str] = Field(default_factory=list)
    feedback_summary: str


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


def evaluate_fallback_session(
    source_title: str,
    core_concepts: list[str],
    causal_claims: list[str],
    target_jargon: list[str],
    common_misconceptions: list[str],
    turns: list[dict[str, str]],
) -> JudgeEvaluationPayload:
    """Deterministic fallback judge evaluation when no API key is configured."""
    # 1. Extract user explanation text
    user_texts = [t.get("content", "") for t in turns if t.get("role") == "user"]
    combined_user_text = " ".join(user_texts)
    lower_text = combined_user_text.lower()

    # 2. Count total words in user explanations
    total_words = len(combined_user_text.split())

    # 3. Count causal indicators present
    causal_indicators = [
        "because",
        "therefore",
        "causes",
        "leads to",
        "like a",
        "for example",
        "imagine",
        "works by",
        "when",
        "if",
    ]
    causal_indicator_count = sum(1 for ind in causal_indicators if ind in lower_text)

    # 4. Count how many core_concepts keywords appear in user explanation text (case-insensitive)
    concepts_covered = sum(1 for concept in core_concepts if concept.lower() in lower_text)

    # 5. Count unresolved flagged_jargon across all student turns that also appear in target_jargon
    student_flagged: set[str] = set()
    for t in turns:
        if t.get("role") == "student":
            flagged = t.get("flagged_jargon", [])
            if isinstance(flagged, list):
                for term in flagged:
                    student_flagged.add(str(term).strip().lower())
    jargon_lower = {j.strip().lower() for j in target_jargon}
    unresolved_jargon_count = len(student_flagged & jargon_lower)

    # HIGH MASTERY PATH
    if (
        (total_words >= 25 or concepts_covered >= 1)
        and causal_indicator_count >= 1
        and unresolved_jargon_count == 0
    ):
        covered = [str(c) for c in core_concepts[:3]]
        missed_raw = core_concepts[3:]
        missed = (
            [str(c) for c in missed_raw]
            if missed_raw
            else ["Deeper causal chain analysis was not fully explored"]
        )
        return JudgeEvaluationPayload(
            accuracy_score=80,
            clarity_score=78,
            jargon_simplicity_score=85,
            completeness_score=72,
            overall_score=79,
            covered_points=covered,
            missed_points=missed,
            feedback_summary=(
                "Your explanation demonstrated clear causal reasoning in plain language. "
                "The core mechanism was well articulated. Consider exploring edge cases and "
                "failure modes to deepen mastery. Good job avoiding unexplained jargon."
            ),
        )

    # LOW MASTERY PATH
    covered_low = [str(core_concepts[0])] if core_concepts else ["Basic topic introduction"]
    missed_low = (
        [str(c) for c in core_concepts[1:4]]
        if len(core_concepts) > 1
        else [
            "Causal mechanism explanation",
            "Plain-language definition of technical terms",
            "Concrete analogies or examples",
        ]
    )
    return JudgeEvaluationPayload(
        accuracy_score=50,
        clarity_score=48,
        jargon_simplicity_score=45,
        completeness_score=55,
        overall_score=50,
        covered_points=covered_low,
        missed_points=missed_low,
        feedback_summary=(
            "The explanation was too brief or relied on unexplained technical terminology. "
            "Focus on explaining the causal mechanism in plain language—how does one step cause the next? "
            "Use simple analogies and avoid jargon without definition."
        ),
    )
