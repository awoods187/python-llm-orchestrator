"""Tests for the main orchestrator."""

from unittest.mock import Mock, patch

import pytest

from llm_orchestrator.orchestrator import LLMOrchestrator
from llm_orchestrator.providers.base import LLMResponse
from llm_orchestrator.exceptions import AllFallbacksFailedError, ProviderError


def test_orchestrator_initialization(sample_config_file: str) -> None:
    """Test orchestrator initialization."""
    with patch("llm_orchestrator.orchestrator.OpenAIAdapter") as mock_openai, \
         patch("llm_orchestrator.orchestrator.AnthropicAdapter") as mock_anthropic, \
         patch("llm_orchestrator.orchestrator.GeminiAdapter") as mock_gemini:

        # Mock the get_available_models method
        for mock_adapter in [mock_openai, mock_anthropic, mock_gemini]:
            mock_instance = Mock()
            mock_instance.get_available_models.return_value = []
            mock_adapter.return_value = mock_instance

        orchestrator = LLMOrchestrator(sample_config_file)

        assert orchestrator.config.active_provider == "openai"
        assert orchestrator.config.active_model == "gpt-4"
        assert "openai" in orchestrator.providers
        assert "anthropic" in orchestrator.providers
        assert "gemini" in orchestrator.providers


def test_send_request_success(sample_config_file: str, sample_messages: list) -> None:
    """Test successful request."""
    with patch("llm_orchestrator.orchestrator.OpenAIAdapter") as mock_openai, \
         patch("llm_orchestrator.orchestrator.AnthropicAdapter"), \
         patch("llm_orchestrator.orchestrator.GeminiAdapter"):

        # Setup mock response
        mock_instance = Mock()
        mock_instance.get_available_models.return_value = []
        mock_instance.send_request.return_value = LLMResponse(
            content="Test response",
            model="gpt-4",
            tokens_used={"prompt": 10, "completion": 20, "total": 30},
            provider="openai",
        )
        mock_openai.return_value = mock_instance

        orchestrator = LLMOrchestrator(sample_config_file)
        response = orchestrator.send_request(messages=sample_messages)

        assert response.content == "Test response"
        assert response.model == "gpt-4"
        assert mock_instance.send_request.call_count == 1


def test_send_request_with_fallback(sample_config_file: str, sample_messages: list) -> None:
    """Test fallback to next model when first fails."""
    with patch("llm_orchestrator.orchestrator.OpenAIAdapter") as mock_openai, \
         patch("llm_orchestrator.orchestrator.AnthropicAdapter"), \
         patch("llm_orchestrator.orchestrator.GeminiAdapter"):

        # Setup mock to fail first call, succeed second
        mock_instance = Mock()
        mock_instance.get_available_models.return_value = []

        # First call fails, second succeeds
        mock_instance.send_request.side_effect = [
            ProviderError("First model failed"),
            LLMResponse(
                content="Fallback response",
                model="gpt-3.5-turbo",
                tokens_used={"prompt": 10, "completion": 20, "total": 30},
                provider="openai",
            ),
        ]

        mock_openai.return_value = mock_instance

        orchestrator = LLMOrchestrator(sample_config_file)
        response = orchestrator.send_request(messages=sample_messages)

        # Should have tried both models
        assert mock_instance.send_request.call_count == 2
        assert response.content == "Fallback response"
        assert response.model == "gpt-3.5-turbo"


def test_all_fallbacks_failed(sample_config_file: str, sample_messages: list) -> None:
    """Test error when all fallback models fail."""
    with patch("llm_orchestrator.orchestrator.OpenAIAdapter") as mock_openai, \
         patch("llm_orchestrator.orchestrator.AnthropicAdapter"), \
         patch("llm_orchestrator.orchestrator.GeminiAdapter"):

        # Setup mock to fail all calls
        mock_instance = Mock()
        mock_instance.get_available_models.return_value = []
        mock_instance.send_request.side_effect = ProviderError("All models failed")

        mock_openai.return_value = mock_instance

        orchestrator = LLMOrchestrator(sample_config_file)

        with pytest.raises(AllFallbacksFailedError, match="All .* fallback models failed"):
            orchestrator.send_request(messages=sample_messages)


def test_streaming_request(sample_config_file: str, sample_messages: list) -> None:
    """Test streaming request."""
    with patch("llm_orchestrator.orchestrator.OpenAIAdapter") as mock_openai, \
         patch("llm_orchestrator.orchestrator.AnthropicAdapter"), \
         patch("llm_orchestrator.orchestrator.GeminiAdapter"):

        # Setup mock streaming response
        mock_instance = Mock()
        mock_instance.get_available_models.return_value = []
        mock_instance.send_streaming_request.return_value = iter(["Hello", " ", "world"])

        mock_openai.return_value = mock_instance

        orchestrator = LLMOrchestrator(sample_config_file)
        chunks = list(orchestrator.send_streaming_request(messages=sample_messages))

        assert chunks == ["Hello", " ", "world"]
        assert mock_instance.send_streaming_request.call_count == 1


def test_cost_tracking(sample_config_file: str, sample_messages: list) -> None:
    """Test that cost tracking works."""
    with patch("llm_orchestrator.orchestrator.OpenAIAdapter") as mock_openai, \
         patch("llm_orchestrator.orchestrator.AnthropicAdapter"), \
         patch("llm_orchestrator.orchestrator.GeminiAdapter"):

        # Setup mock response
        mock_instance = Mock()
        mock_instance.get_available_models.return_value = []
        mock_instance.send_request.return_value = LLMResponse(
            content="Test response",
            model="gpt-4",
            tokens_used={"prompt": 1000, "completion": 500, "total": 1500},
            provider="openai",
        )
        mock_openai.return_value = mock_instance

        orchestrator = LLMOrchestrator(sample_config_file)
        orchestrator.send_request(messages=sample_messages)

        # Check that cost was tracked
        session_cost = orchestrator.get_session_cost()
        assert session_cost > 0


def test_get_available_models(sample_config_file: str) -> None:
    """Test getting available models."""
    with patch("llm_orchestrator.orchestrator.OpenAIAdapter") as mock_openai, \
         patch("llm_orchestrator.orchestrator.AnthropicAdapter"), \
         patch("llm_orchestrator.orchestrator.GeminiAdapter"):

        # Setup mock
        mock_instance = Mock()
        mock_instance.get_available_models.return_value = ["gpt-4", "gpt-3.5-turbo"]
        mock_openai.return_value = mock_instance

        orchestrator = LLMOrchestrator(sample_config_file)
        orchestrator.refresh_models("openai")

        models = orchestrator.get_available_models("openai")

        assert "gpt-4" in models
        assert "gpt-3.5-turbo" in models


@pytest.mark.integration
def test_real_orchestrator_request() -> None:
    """Integration test with real API (requires OPENAI_API_KEY)."""
    import os
    import tempfile

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        pytest.skip("OPENAI_API_KEY not set")

    # Create temporary config
    config = {
        "active_provider": "openai",
        "active_model": "gpt-3.5-turbo",
        "providers": {
            "openai": {
                "api_key": api_key,
                "fallback_models": ["gpt-3.5-turbo"],
            },
        },
        "cost_tracking": {
            "enabled": True,
        },
    }

    import yaml

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(config, f)
        config_path = f.name

    try:
        orchestrator = LLMOrchestrator(config_path)

        messages = [{"role": "user", "content": "Say 'test' once."}]

        response = orchestrator.send_request(
            messages=messages,
            temperature=0.0,
            max_tokens=10,
        )

        assert response.content
        assert response.tokens_used["total"] > 0

        # Check cost was tracked
        cost = orchestrator.get_session_cost()
        assert cost > 0

    finally:
        import os

        os.unlink(config_path)
