import json
import re

import httpx
from pydantic import BaseModel, Field


class RubricPayload(BaseModel):
    core_concepts: list[str] = Field(default_factory=list)
    causal_claims: list[str] = Field(default_factory=list)
    target_jargon: list[str] = Field(default_factory=list)
    common_misconceptions: list[str] = Field(default_factory=list)


class GroqClient:
    def __init__(
        self,
        api_key: str | None = None,
        model: str = "llama-3.3-70b-versatile",
        base_url: str = "https://api.groq.com/openai/v1",
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.transport = transport

    async def extract_rubric(self, title: str, content_markdown: str) -> RubricPayload:
        if not self.api_key or not self.api_key.strip():
            return self._extract_fallback_rubric(title, content_markdown)

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        prompt = (
            "You are an expert cognitive evaluator. Extract a Ground-Truth Rubric from the following article "
            "for assessing a student's conceptual mastery using the Feynman Technique.\n"
            "Respond ONLY with a valid JSON object containing exactly these four keys:\n"
            "- 'core_concepts': list of 3 to 6 essential conceptual pillars that must be understood.\n"
            "- 'causal_claims': list of 3 to 6 cause-and-effect explanations describing how or why mechanisms work.\n"
            "- 'target_jargon': list of 3 to 8 domain-specific technical terms that must be explained simply.\n"
            "- 'common_misconceptions': list of 2 to 4 frequent intuitive errors, fallacies, or false assumptions.\n\n"
            f"Title: {title}\n\n"
            f"Content:\n{content_markdown[:6000]}"
        )
        body = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a precise educational rubric extractor. Output valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        }
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                transport=self.transport,
            ) as client:
                response = await client.post(url, headers=headers, json=body)
                if response.status_code >= 400:
                    return self._extract_fallback_rubric(title, content_markdown)

                data = response.json()
                raw_text = data["choices"][0]["message"]["content"]
                parsed = json.loads(raw_text)
                return RubricPayload(
                    core_concepts=list(parsed.get("core_concepts", [])) or [title],
                    causal_claims=list(parsed.get("causal_claims", [])),
                    target_jargon=list(parsed.get("target_jargon", [])),
                    common_misconceptions=list(parsed.get("common_misconceptions", [])),
                )
        except Exception:
            return self._extract_fallback_rubric(title, content_markdown)

    def _extract_fallback_rubric(self, title: str, content_markdown: str) -> RubricPayload:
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
            if len(clean_s) > 25 and len(clean_s) < 200:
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
        candidate_jargon = [
            w.lower() for w in words if w.lower() not in common_words and len(w) > 5
        ]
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
