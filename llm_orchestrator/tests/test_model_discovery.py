"""Tests for model discovery and registry."""

from datetime import datetime
from unittest.mock import Mock

import pytest

from llm_orchestrator.models.registry import ModelInfo, ModelRegistry
from llm_orchestrator.exceptions import ModelNotFoundError


def test_model_caching(mock_openai_provider, mock_anthropic_provider) -> None:
    """Verify caching mechanism works."""
    providers = {
        "openai": mock_openai_provider,
        "anthropic": mock_anthropic_provider,
    }

    registry = ModelRegistry(providers)

    # First refresh - should call API
    registry.refresh_models()

    assert mock_openai_provider.get_available_models.call_count == 1
    assert mock_anthropic_provider.get_available_models.call_count == 1

    # Get from cache - should not call API again
    models = registry.get_available_models("openai")

    assert mock_openai_provider.get_available_models.call_count == 1  # No new calls
    assert len(models) == 2


def test_refresh_single_provider(mock_openai_provider, mock_anthropic_provider) -> None:
    """Test refreshing a single provider."""
    providers = {
        "openai": mock_openai_provider,
        "anthropic": mock_anthropic_provider,
    }

    registry = ModelRegistry(providers)

    # Refresh only OpenAI
    registry.refresh_models("openai")

    assert mock_openai_provider.get_available_models.call_count == 1
    assert mock_anthropic_provider.get_available_models.call_count == 0


def test_deprecated_model_marking() -> None:
    """Test deprecated flag when model removed."""
    # Create provider that returns different models on subsequent calls
    provider = Mock()
    provider.get_available_models.side_effect = [
        ["model-1", "model-2", "model-3"],  # First call
        ["model-1", "model-2"],  # Second call - model-3 removed
    ]

    registry = ModelRegistry({"test": provider})

    # First refresh
    registry.refresh_models()
    models = registry.get_available_models("test", include_deprecated=False)
    assert len(models) == 3

    # Second refresh - model-3 should be marked deprecated
    registry.refresh_models()

    active_models = registry.get_available_models("test", include_deprecated=False)
    all_models = registry.get_available_models("test", include_deprecated=True)

    assert len(active_models) == 2
    assert len(all_models) == 3  # Still in cache but deprecated

    # Verify deprecated flag
    assert registry.is_model_deprecated("test", "model-3") is True
    assert registry.is_model_deprecated("test", "model-1") is False


def test_model_validation(mock_openai_provider) -> None:
    """Test model validation via API call."""
    providers = {"openai": mock_openai_provider}
    registry = ModelRegistry(providers)

    # Setup mock to return True for valid model
    mock_openai_provider.validate_model.return_value = True

    is_valid = registry.validate_model("openai", "gpt-4")

    assert is_valid is True
    mock_openai_provider.validate_model.assert_called_once_with("gpt-4")


def test_get_model_info(mock_openai_provider) -> None:
    """Test getting detailed model info."""
    providers = {"openai": mock_openai_provider}
    registry = ModelRegistry(providers)

    registry.refresh_models()

    info = registry.get_model_info("openai", "gpt-4")

    assert info is not None
    assert isinstance(info, ModelInfo)
    assert info.name == "gpt-4"
    assert info.provider == "openai"
    assert info.deprecated is False


def test_get_model_info_nonexistent() -> None:
    """Test getting info for nonexistent model."""
    provider = Mock()
    provider.get_available_models.return_value = ["model-1"]

    registry = ModelRegistry({"test": provider})
    registry.refresh_models()

    info = registry.get_model_info("test", "nonexistent")

    assert info is None


def test_invalid_provider_name(mock_openai_provider) -> None:
    """Test error when provider not found."""
    providers = {"openai": mock_openai_provider}
    registry = ModelRegistry(providers)

    with pytest.raises(ValueError, match="Provider.*not found"):
        registry.get_available_models("nonexistent")


def test_cache_timestamp_updates(mock_openai_provider) -> None:
    """Test that cache timestamp is updated on refresh."""
    providers = {"openai": mock_openai_provider}
    registry = ModelRegistry(providers)

    assert registry.cache_timestamp is None

    registry.refresh_models()

    assert registry.cache_timestamp is not None
    assert isinstance(registry.cache_timestamp, datetime)


def test_empty_cache_warning(mock_openai_provider, caplog) -> None:
    """Test warning when accessing empty cache."""
    providers = {"openai": mock_openai_provider}
    registry = ModelRegistry(providers)

    # Try to get models without refreshing first
    models = registry.get_available_models("openai")

    assert len(models) == 0
    assert "No cached models" in caplog.text


def test_model_not_found_error(mock_openai_provider) -> None:
    """Test ModelNotFoundError for deprecated check on missing model."""
    providers = {"openai": mock_openai_provider}
    registry = ModelRegistry(providers)

    registry.refresh_models()

    with pytest.raises(ModelNotFoundError, match="not found in cache"):
        registry.is_model_deprecated("openai", "nonexistent-model")


def test_refresh_models_continues_on_error(caplog) -> None:
    """Test that refresh continues if one provider fails."""
    # Create providers where one fails
    good_provider = Mock()
    good_provider.get_available_models.return_value = ["model-1"]

    bad_provider = Mock()
    bad_provider.get_available_models.side_effect = Exception("API Error")

    providers = {
        "good": good_provider,
        "bad": bad_provider,
    }

    registry = ModelRegistry(providers)
    registry.refresh_models()

    # Good provider should be cached
    assert len(registry.get_available_models("good")) == 1

    # Bad provider should have error logged
    assert "Failed to refresh models" in caplog.text


@pytest.mark.integration
def test_fetch_openai_models_real() -> None:
    """Verify OpenAI API returns model list (integration test).

    This test requires a real OpenAI API key.
    """
    import os
    from llm_orchestrator.providers.openai_adapter import OpenAIAdapter

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        pytest.skip("OPENAI_API_KEY not set")

    try:
        provider = OpenAIAdapter(api_key=api_key)
        models = provider.get_available_models()

        assert isinstance(models, list)
        assert len(models) > 0
        assert all(isinstance(m, str) for m in models)

        # Check for expected models
        assert "gpt-3.5-turbo" in models or "gpt-4" in models

    except Exception as e:
        pytest.fail(f"OpenAI model discovery failed: {e}")


@pytest.mark.integration
def test_all_providers_model_discovery() -> None:
    """Integration test for all three providers.

    Requires real API keys for all providers.
    """
    import os
    from llm_orchestrator.providers.openai_adapter import OpenAIAdapter
    from llm_orchestrator.providers.anthropic_adapter import AnthropicAdapter
    from llm_orchestrator.providers.gemini_adapter import GeminiAdapter

    openai_key = os.getenv("OPENAI_API_KEY")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")

    if not all([openai_key, anthropic_key, gemini_key]):
        pytest.skip("Not all API keys are set")

    try:
        providers = {
            "openai": OpenAIAdapter(api_key=openai_key),
            "anthropic": AnthropicAdapter(api_key=anthropic_key),
            "gemini": GeminiAdapter(api_key=gemini_key),
        }

        registry = ModelRegistry(providers)
        registry.refresh_models()

        # Verify each provider has models
        for provider_name in providers:
            models = registry.get_available_models(provider_name)
            assert len(models) > 0, f"No models found for {provider_name}"

    except Exception as e:
        pytest.fail(f"Multi-provider model discovery failed: {e}")
