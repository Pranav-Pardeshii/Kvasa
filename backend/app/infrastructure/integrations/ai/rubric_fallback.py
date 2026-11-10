import re

from pydantic import BaseModel, Field


class RubricPayload(BaseModel):
    core_concepts: list[str] = Field(default_factory=list)
    causal_claims: list[str] = Field(default_factory=list)
    target_jargon: list[str] = Field(default_factory=list)
    common_misconceptions: list[str] = Field(default_factory=list)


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
    # Preserve order while deduplicating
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
