from unittest.mock import AsyncMock, patch

import pytest

from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.infrastructure.integrations.jina_reader import JinaReaderClient, JinaReaderError


async def test_jina_reader_invalid_url_raises_422() -> None:
    client = JinaReaderClient()
    with pytest.raises(JinaReaderError) as exc_info:
        await client.fetch("not-a-valid-url")
    assert exc_info.value.status_code == 422


async def test_jina_reader_content_too_short_raises_422() -> None:
    client = JinaReaderClient()
    with patch("httpx.AsyncClient.get") as mock_get:
        mock_res = AsyncMock()
        mock_res.status_code = 200
        mock_res.text = "Too short"
        mock_get.return_value = mock_res

        with pytest.raises(JinaReaderError) as exc_info:
            await client.fetch("https://example.com/short")
        assert exc_info.value.status_code == 422
        assert "too short" in exc_info.value.message.lower()


async def test_groq_client_deterministic_fallback_rubric() -> None:
    # When api_key is None, extract_rubric produces deterministic rubric
    client = GroqClient(api_key=None)
    title = "Neural Networks and Backpropagation"
    content = (
        "# Neural Networks and Backpropagation\n\n"
        "## Gradient Descent\n\n"
        "Optimization algorithms adjust weights in neural networks because error gradients point toward minimal loss. "
        "Therefore, the chain rule of calculus enables backward propagation of errors through deep layers. "
        "This ensures that multi-layer perceptrons can approximate arbitrary continuous functions."
    )
    rubric = await client.extract_rubric(title, content)
    assert len(rubric.core_concepts) >= 3
    assert len(rubric.causal_claims) >= 1
    assert len(rubric.target_jargon) >= 1
    assert len(rubric.common_misconceptions) >= 1

