"""Pure domain logic for semantic embeddings, similarity and status determination."""

import hashlib
import math
import re

STOPWORDS = {
    "a",
    "about",
    "above",
    "after",
    "again",
    "against",
    "all",
    "am",
    "an",
    "and",
    "any",
    "are",
    "as",
    "at",
    "be",
    "because",
    "been",
    "before",
    "being",
    "below",
    "between",
    "both",
    "but",
    "by",
    "could",
    "did",
    "do",
    "does",
    "doing",
    "down",
    "during",
    "each",
    "few",
    "for",
    "from",
    "further",
    "had",
    "has",
    "have",
    "having",
    "he",
    "her",
    "here",
    "hers",
    "herself",
    "him",
    "himself",
    "his",
    "how",
    "i",
    "if",
    "in",
    "into",
    "is",
    "it",
    "its",
    "itself",
    "me",
    "more",
    "most",
    "my",
    "myself",
    "no",
    "nor",
    "not",
    "of",
    "off",
    "on",
    "once",
    "only",
    "or",
    "other",
    "ought",
    "our",
    "ours",
    "ourselves",
    "out",
    "over",
    "own",
    "same",
    "she",
    "should",
    "so",
    "some",
    "such",
    "than",
    "that",
    "the",
    "their",
    "theirs",
    "them",
    "themselves",
    "then",
    "there",
    "these",
    "they",
    "this",
    "those",
    "through",
    "to",
    "too",
    "under",
    "until",
    "up",
    "very",
    "was",
    "we",
    "were",
    "what",
    "when",
    "where",
    "which",
    "while",
    "who",
    "whom",
    "why",
    "with",
    "would",
    "you",
    "your",
    "yours",
    "yourself",
    "yourselves",
}


def compute_semantic_embedding(text: str, domain: str, dimensions: int = 64) -> list[float]:
    """Compute a deterministic, L2-normalized semantic vector for concept text and domain.

    Uses tokenization, bigram extraction, domain weighting, and SHA-256 feature hashing.
    Runs with zero external C binaries or network calls, suitable for PostgreSQL JSONB storage.
    """
    raw_tokens = re.findall(r"\b[a-z0-9_-]+\b", text.lower())
    meaningful_words = [w for w in raw_tokens if len(w) >= 2 and w not in STOPWORDS]

    tokens: list[str] = []
    # Heavily weight domain features to cluster similar knowledge domains
    clean_domain = domain.strip().lower()
    for _ in range(3):
        tokens.append(f"__domain__{clean_domain}")

    # Add unigrams
    tokens.extend(meaningful_words)

    # Add bigrams for compound concepts (e.g. write_ahead, event_driven)
    for i in range(len(meaningful_words) - 1):
        tokens.append(f"{meaningful_words[i]}_{meaningful_words[i + 1]}")

    if not tokens:
        tokens = [f"__domain__{clean_domain}"]

    vec = [0.0] * dimensions
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dimensions
        # Signed hash trick provides unbiased expectation
        sign = 1.0 if (digest[4] % 2 == 0) else -1.0
        vec[idx] += sign

    # L2 Normalization
    norm_sq = sum(x * x for x in vec)
    norm = math.sqrt(norm_sq)
    if norm > 1e-9:
        return [round(x / norm, 6) for x in vec]
    return [0.0] * dimensions


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute exact cosine similarity between two float vectors clamped to [0.0, 1.0]."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0

    dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=True))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))

    if norm_a <= 1e-9 or norm_b <= 1e-9:
        return 0.0

    sim = dot / (norm_a * norm_b)
    return max(0.0, min(1.0, float(sim)))


def determine_node_status(
    overall_score: int,
    accuracy_score: int,
    mastered_pillars_count: int = 0,
    total_pillars: int = 0,
    existing_status: str | None = None,
) -> str:
    """Determine concept node status from session evaluation scores and pillar progress.

    - If already 'mastered', retain high-water 'mastered' status.
    - If total_pillars > 0:
      - mastered_pillars_count >= total_pillars: 'mastered'
      - else if accuracy_score < 50: 'misconception'
      - else: 'partial'
    - Else fallback to score:
      - overall_score >= 70: 'mastered'
      - else if accuracy_score < 50: 'misconception'
      - else: 'partial'
    """
    if existing_status == "mastered":
        return "mastered"

    if total_pillars > 0:
        if mastered_pillars_count >= total_pillars:
            return "mastered"
        if accuracy_score < 50:
            return "misconception"
        return "partial"

    if overall_score >= 70:
        return "mastered"
    if accuracy_score < 50:
        return "misconception"
    return "partial"


__all__ = [
    "compute_semantic_embedding",
    "cosine_similarity",
    "determine_node_status",
]
