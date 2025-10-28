"""Tests for provider adapters."""

import os

import pytest

from llm_orchestrator.providers.base import LLMResponse
from llm_orchestrator.providers.openai_adapter import OpenAIAdapter
from llm_orchestrator.providers.anthropic_adapter import AnthropicAdapter
from llm_orchestrator.providers.gemini_adapter import GeminiAdapter
from llm_orchestrator.exceptions import ProviderError


@pytest.mark.integration
def test_openai_request() -> None:
    """Test OpenAI adapter with real API.

    Uses cheapest model (gpt-3.5-turbo).
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        pytest.skip("OPENAI_API_KEY not set")

    provider = OpenAIAdapter(api_key=api_key)

    messages = [{"role": "user", "content": "Say 'test' once."}]

    response = provider.send_request(
        messages=messages,
        model="gpt-3.5-turbo",
        temperature=0.0,
        max_tokens=10,
    )

    assert isinstance(response, LLMResponse)
    assert response.content
    assert response.model == "gpt-3.5-turbo"
    assert response.provider == "openai"
    assert response.tokens_used["total"] > 0
    assert "prompt" in response.tokens_used
    assert "completion" in response.tokens_used


@pytest.mark.integration
def test_openai_streaming() -> None:
    """Test OpenAI streaming."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        pytest.skip("OPENAI_API_KEY not set")

    provider = OpenAIAdapter(api_key=api_key)

    messages = [{"role": "user", "content": "Count to 3."}]

    chunks = []
    for chunk in provider.send_streaming_request(
        messages=messages,
        model="gpt-3.5-turbo",
        temperature=0.0,
        max_tokens=20,
    ):
        assert isinstance(chunk, str)
        chunks.append(chunk)

    # Verify we got multiple chunks
    assert len(chunks) > 0

    # Verify chunks can be joined
    full_content = "".join(chunks)
    assert len(full_content) > 0


@pytest.mark.integration
def test_anthropic_request() -> None:
    """Test Anthropic adapter with real API."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        pytest.skip("ANTHROPIC_API_KEY not set")

    provider = AnthropicAdapter(api_key=api_key)

    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Say 'test' once."},
    ]

    response = provider.send_request(
        messages=messages,
        model="claude-3-haiku-20240307",  # Cheapest model
        temperature=0.0,
        max_tokens=10,
    )

    assert isinstance(response, LLMResponse)
    assert response.content
    assert "claude" in response.model
    assert response.provider == "anthropic"
    assert response.tokens_used["total"] > 0


@pytest.mark.integration
def test_anthropic_streaming() -> None:
    """Test Anthropic streaming."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        pytest.skip("ANTHROPIC_API_KEY not set")

    provider = AnthropicAdapter(api_key=api_key)

    messages = [{"role": "user", "content": "Count to 3."}]

    chunks = []
    for chunk in provider.send_streaming_request(
        messages=messages,
        model="claude-3-haiku-20240307",
        temperature=0.0,
        max_tokens=20,
    ):
        assert isinstance(chunk, str)
        chunks.append(chunk)

    assert len(chunks) > 0
    full_content = "".join(chunks)
    assert len(full_content) > 0


@pytest.mark.integration
def test_gemini_request() -> None:
    """Test Gemini adapter with real API."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        pytest.skip("GEMINI_API_KEY not set")

    provider = GeminiAdapter(api_key=api_key)

    messages = [{"role": "user", "content": "Say 'test' once."}]

    response = provider.send_request(
        messages=messages,
        model="gemini-pro",
        temperature=0.0,
        max_tokens=10,
    )

    assert isinstance(response, LLMResponse)
    assert response.content
    assert response.model == "gemini-pro"
    assert response.provider == "gemini"
    assert response.tokens_used["total"] > 0


@pytest.mark.integration
def test_gemini_streaming() -> None:
    """Test Gemini streaming."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        pytest.skip("GEMINI_API_KEY not set")

    provider = GeminiAdapter(api_key=api_key)

    messages = [{"role": "user", "content": "Count to 3."}]

    chunks = []
    for chunk in provider.send_streaming_request(
        messages=messages,
        model="gemini-pro",
        temperature=0.0,
        max_tokens=20,
    ):
        assert isinstance(chunk, str)
        chunks.append(chunk)

    assert len(chunks) > 0
    full_content = "".join(chunks)
    assert len(full_content) > 0


def test_openai_error_handling() -> None:
    """Test OpenAI error handling."""
    provider = OpenAIAdapter(api_key="invalid-key")

    messages = [{"role": "user", "content": "test"}]

    with pytest.raises(ProviderError, match="authentication"):
        provider.send_request(messages=messages, model="gpt-3.5-turbo")


def test_anthropic_error_handling() -> None:
    """Test Anthropic error handling."""
    provider = AnthropicAdapter(api_key="invalid-key")

    messages = [{"role": "user", "content": "test"}]

    with pytest.raises(ProviderError, match="authentication"):
        provider.send_request(messages=messages, model="claude-3-haiku-20240307")


def test_gemini_error_handling() -> None:
    """Test Gemini error handling."""
    provider = GeminiAdapter(api_key="invalid-key")

    messages = [{"role": "user", "content": "test"}]

    with pytest.raises(ProviderError):
        provider.send_request(messages=messages, model="gemini-pro")


def test_anthropic_message_conversion() -> None:
    """Test Anthropic message format conversion."""
    provider = AnthropicAdapter(api_key="test-key")

    messages = [
        {"role": "system", "content": "System message"},
        {"role": "user", "content": "User message"},
        {"role": "assistant", "content": "Assistant message"},
    ]

    system, anthropic_messages = provider._convert_messages(messages)

    assert system == "System message"
    assert len(anthropic_messages) == 2
    assert anthropic_messages[0]["role"] == "user"
    assert anthropic_messages[1]["role"] == "assistant"


def test_gemini_message_conversion() -> None:
    """Test Gemini message format conversion."""
    provider = GeminiAdapter(api_key="test-key")

    messages = [
        {"role": "system", "content": "System message"},
        {"role": "user", "content": "User message"},
        {"role": "assistant", "content": "Assistant message"},
    ]

    gemini_messages = provider._convert_messages(messages)

    # System message should be prepended to first user message
    assert len(gemini_messages) == 2
    assert gemini_messages[0]["role"] == "user"
    assert "System message" in gemini_messages[0]["parts"][0]
    assert gemini_messages[1]["role"] == "model"
