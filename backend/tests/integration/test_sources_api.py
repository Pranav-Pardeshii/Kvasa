from typing import Any
from unittest.mock import AsyncMock, patch
from uuid import UUID

import httpx
import pytest
from sqlalchemy import select

from app.core.config import Settings
from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.infrastructure.integrations.jina_reader import ExtractedContent, JinaReaderError
from app.modules.sources.curated_data import CURATED_ARTICLES
from app.modules.sources.models import Rubric

pytestmark = pytest.mark.skipif(
    not Settings().test_database_url,
    reason="Set APP_TEST_DATABASE_URL to an isolated PostgreSQL test database.",
)


async def test_list_curated_sources_and_domain_filter(
    source_context: Any,
) -> None:
    client = source_context.client
    response = await client.get("/api/v1/sources/curated")
    assert response.status_code == 200
    articles = response.json()
    assert len(articles) == len(CURATED_ARTICLES)

    domains = {item["domain"] for item in articles}
    assert domains == {"tech", "science", "psychology", "economics", "philosophy"}

    # Verify rubric fields are strictly never exposed in curated feed response
    for item in articles:
        assert item["is_curated"] is True
        assert "rubric" not in item
        assert "core_concepts" not in item
        assert "causal_claims" not in item
        assert "target_jargon" not in item
        assert "common_misconceptions" not in item

    # Test domain filtering
    tech_response = await client.get("/api/v1/sources/curated?domain=tech")
    assert tech_response.status_code == 200
    tech_articles = tech_response.json()
    assert len(tech_articles) >= 1
    assert all(a["domain"] == "tech" for a in tech_articles)


async def test_create_source_with_raw_markdown_and_verify_hidden_rubric(
    source_context: Any,
) -> None:
    client = source_context.client
    payload = {
        "title": "Quantum Error Correction",
        "domain": "science",
        "content_markdown": (
            "# Quantum Error Correction\n\n"
            "Quantum systems decohere easily because of environmental noise and thermal fluctuations. "
            "Therefore, topological surface codes distribute quantum information across entangled physical qubits. "
            "This ensures fault-tolerant syndrome measurements can detect bit-flip and phase-flip errors without "
            "measuring the state directly."
        ),
    }
    response = await client.post("/api/v1/sources", json=payload)
    assert response.status_code == 201
    source_data = response.json()

    assert source_data["title"] == "Quantum Error Correction"
    assert source_data["domain"] == "science"
    assert source_data["is_curated"] is False
    source_id = UUID(source_data["id"])
    assert response.headers["location"] == f"/api/v1/sources/{source_id}"

    # Verify rubric is NEVER exposed in creation response
    assert "rubric" not in source_data
    assert "core_concepts" not in source_data
    assert "causal_claims" not in source_data

    # Verify rubric is persisted in the database via session
    session_factory = source_context.application.state.session_factory
    async with session_factory() as session:
        rubric_row = await session.scalar(select(Rubric).where(Rubric.source_id == source_id))
        assert rubric_row is not None
        assert len(rubric_row.core_concepts) > 0
        assert len(rubric_row.topic_hooks) == len(rubric_row.core_concepts)
        assert len(rubric_row.causal_claims) > 0
        assert len(rubric_row.target_jargon) > 0
        assert len(rubric_row.common_misconceptions) > 0


async def test_create_source_via_url_with_mocked_jina_reader(
    source_context: Any,
) -> None:
    client = source_context.client
    fake_extracted = ExtractedContent(
        title="Attention Is All You Need",
        content_markdown=(
            "# Attention Is All You Need\n\n"
            "The dominant sequence transduction models rely on recurrent or convolutional neural networks. "
            "The Transformer architecture eschews recurrence entirely because multi-head self-attention mechanisms "
            "allow global dependency modeling in parallel. This significantly improves training efficiency and translation quality."
        ),
    )

    with patch(
        "app.infrastructure.integrations.jina_reader.JinaReaderClient.fetch",
        new_callable=AsyncMock,
        return_value=fake_extracted,
    ):
        response = await client.post(
            "/api/v1/sources",
            json={
                "url": "https://arxiv.org/abs/1706.03762",
                "domain": "tech",
            },
        )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Attention Is All You Need"
    assert data["url"] == "https://arxiv.org/abs/1706.03762"
    assert data["domain"] == "tech"
    assert "rubric" not in data


async def test_create_source_via_url_handles_jina_error(
    source_context: Any,
) -> None:
    client = source_context.client
    with patch(
        "app.infrastructure.integrations.jina_reader.JinaReaderClient.fetch",
        new_callable=AsyncMock,
        side_effect=JinaReaderError("Jina Reader timeout", status_code=502),
    ):
        response = await client.post(
            "/api/v1/sources",
            json={"url": "https://blocked-paywall.com/article", "domain": "tech"},
        )

    assert response.status_code == 502
    problem = response.json()
    assert "timeout" in problem["detail"].lower()


async def test_source_detail_and_per_user_isolation(
    source_context: Any,
) -> None:
    client = source_context.client
    # User A creates a source
    created = await client.post(
        "/api/v1/sources",
        json={
            "title": "Private Concept",
            "domain": "philosophy",
            "content_markdown": "# Private Concept\n\nConfidential reasoning and causal proofs.",
        },
    )
    assert created.status_code == 201
    source_id = created.json()["id"]

    # User A fetches detail
    detail = await client.get(f"/api/v1/sources/{source_id}")
    assert detail.status_code == 200
    assert (
        detail.json()["content_markdown"]
        == "# Private Concept\n\nConfidential reasoning and causal proofs."
    )
    # Verify rubric is NOT in detail response either
    assert "rubric" not in detail.json()
    assert "core_concepts" not in detail.json()

    # User B attempts to access User A's private source
    source_context.principal.subject = "different-user-subject"

    # User B cannot see it in list
    listed = await client.get("/api/v1/sources")
    assert listed.status_code == 200
    assert listed.json()["items"] == []

    # User B gets 404 Not Found on detail and delete (concealment)
    assert (await client.get(f"/api/v1/sources/{source_id}")).status_code == 404
    assert (await client.delete(f"/api/v1/sources/{source_id}")).status_code == 404


async def test_curated_source_detail_accessible_and_cannot_be_deleted(
    source_context: Any,
) -> None:
    client = source_context.client
    curated_list = await client.get("/api/v1/sources/curated")
    first_curated = curated_list.json()[0]
    curated_id = first_curated["id"]

    # Any authenticated user can read full curated article
    detail = await client.get(f"/api/v1/sources/{curated_id}")
    assert detail.status_code == 200
    assert detail.json()["is_curated"] is True
    assert len(detail.json()["content_markdown"]) > 100

    # Curated articles cannot be deleted by users (returns 404)
    del_res = await client.delete(f"/api/v1/sources/{curated_id}")
    assert del_res.status_code == 404


async def test_source_pagination(
    source_context: Any,
) -> None:
    client = source_context.client
    for i in range(3):
        res = await client.post(
            "/api/v1/sources",
            json={
                "title": f"Article {i}",
                "domain": "tech",
                "content_markdown": f"# Article {i}\n\nContent for article {i} with sufficient words.",
            },
        )
        assert res.status_code == 201

    page1 = await client.get("/api/v1/sources?limit=2&offset=0")
    assert page1.status_code == 200
    data1 = page1.json()
    assert len(data1["items"]) == 2
    assert data1["pagination"]["has_more"] is True

    page2 = await client.get("/api/v1/sources?limit=2&offset=2")
    assert page2.status_code == 200
    data2 = page2.json()
    assert len(data2["items"]) == 1
    assert data2["pagination"]["has_more"] is False


async def test_delete_source_cascades_rubric_deletion(
    source_context: Any,
) -> None:
    client = source_context.client
    created = await client.post(
        "/api/v1/sources",
        json={
            "title": "To Be Deleted",
            "domain": "economics",
            "content_markdown": "# To Be Deleted\n\nEconomic theories on market structures.",
        },
    )
    source_id = UUID(created.json()["id"])

    session_factory = source_context.application.state.session_factory
    async with session_factory() as session:
        rubric_before = await session.scalar(select(Rubric).where(Rubric.source_id == source_id))
        assert rubric_before is not None

    delete_res = await client.delete(f"/api/v1/sources/{source_id}")
    assert delete_res.status_code == 204

    # Verify source is gone
    get_res = await client.get(f"/api/v1/sources/{source_id}")
    assert get_res.status_code == 404

    # Verify rubric was cascaded
    async with session_factory() as session:
        rubric_after = await session.scalar(select(Rubric).where(Rubric.source_id == source_id))
        assert rubric_after is None


async def test_create_source_when_groq_fails_returns_503(
    source_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = source_context.client

    # Mock Groq upstream 503 error
    error_transport = httpx.MockTransport(
        lambda req: httpx.Response(503, text="Service Unavailable", request=req)
    )
    monkeypatch.setattr(GroqClient, "_default_transport", error_transport)

    res = await client.post(
        "/api/v1/sources",
        json={
            "title": "Failing Source",
            "domain": "tech",
            "content_markdown": "# Failing Source\n\nContent explaining mechanisms.",
        },
    )
    assert res.status_code == 503
    data = res.json()
    assert data["status"] == 503
    assert "upstream error" in data["detail"].lower()


async def test_ensure_curated_sources_seeded_syncs_stale_markdown_and_title(
    source_context: Any,
) -> None:
    from app.modules.sources.models import Source
    from app.modules.sources.public import seed_curated_sources

    target_article = CURATED_ARTICLES[4]
    target_id = UUID(target_article["id"])
    session_factory = source_context.application.state.session_factory

    async with session_factory() as session:
        existing = await session.scalar(select(Source).where(Source.id == target_id))
        assert existing is not None
        existing.title = "Stale Curated Title"
        existing.content_markdown = "Stale $S$ and $P$ markdown content."
        await session.commit()

    async with session_factory() as session:
        await seed_curated_sources(session)

    async with session_factory() as session:
        refreshed = await session.scalar(select(Source).where(Source.id == target_id))
        assert refreshed is not None
        assert refreshed.title == target_article["title"]
        assert refreshed.content_markdown == target_article["content_markdown"]
