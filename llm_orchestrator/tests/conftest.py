"""Pytest fixtures and configuration for test suite."""

import os
import tempfile
from typing import Dict
from unittest.mock import Mock

import pytest
import yaml

from llm_orchestrator.providers.base import BaseLLMProvider, LLMResponse


@pytest.fixture
def mock_openai_provider() -> Mock:
    """Create a mock OpenAI provider."""
    provider = Mock(spec=BaseLLMProvider)
    provider.send_request.return_value = LLMResponse(
        content="Test response",
        model="gpt-4",
        tokens_used={"prompt": 10, "completion": 20, "total": 30},
        provider="openai",
    )
    provider.get_available_models.return_value = ["gpt-4", "gpt-3.5-turbo"]
    provider.validate_model.return_value = True
    return provider


@pytest.fixture
def mock_anthropic_provider() -> Mock:
    """Create a mock Anthropic provider."""
    provider = Mock(spec=BaseLLMProvider)
    provider.send_request.return_value = LLMResponse(
        content="Test response",
        model="claude-3-opus-20240229",
        tokens_used={"prompt": 15, "completion": 25, "total": 40},
        provider="anthropic",
    )
    provider.get_available_models.return_value = [
        "claude-3-opus-20240229",
        "claude-3-sonnet-20240229",
    ]
    provider.validate_model.return_value = True
    return provider


@pytest.fixture
def mock_gemini_provider() -> Mock:
    """Create a mock Gemini provider."""
    provider = Mock(spec=BaseLLMProvider)
    provider.send_request.return_value = LLMResponse(
        content="Test response",
        model="gemini-pro",
        tokens_used={"prompt": 12, "completion": 18, "total": 30},
        provider="gemini",
    )
    provider.get_available_models.return_value = ["gemini-pro"]
    provider.validate_model.return_value = True
    return provider


@pytest.fixture
def sample_config() -> Dict:
    """Create a sample configuration dictionary."""
    return {
        "active_provider": "openai",
        "active_model": "gpt-4",
        "providers": {
            "openai": {
                "api_key": "test-key-openai",
                "fallback_models": ["gpt-4", "gpt-3.5-turbo"],
            },
            "anthropic": {
                "api_key": "test-key-anthropic",
                "fallback_models": [
                    "claude-3-opus-20240229",
                    "claude-3-sonnet-20240229",
                ],
            },
            "gemini": {
                "api_key": "test-key-gemini",
                "fallback_models": ["gemini-pro"],
            },
        },
        "cost_tracking": {
            "enabled": True,
            "log_path": "./test_costs.log",
        },
    }


@pytest.fixture
def sample_config_file(sample_config: Dict, tmp_path) -> str:
    """Create a temporary config file."""
    config_path = tmp_path / "test_config.yaml"
    with open(config_path, "w") as f:
        yaml.dump(sample_config, f)
    return str(config_path)


@pytest.fixture
def sample_config_with_env_vars(tmp_path) -> str:
    """Create a config file with environment variable references."""
    config = {
        "active_provider": "openai",
        "active_model": "gpt-4",
        "providers": {
            "openai": {
                "api_key": "${OPENAI_API_KEY}",
                "fallback_models": ["gpt-4"],
            },
        },
        "cost_tracking": {
            "enabled": False,
        },
    }

    config_path = tmp_path / "test_config_env.yaml"
    with open(config_path, "w") as f:
        yaml.dump(config, f)

    # Set environment variable
    os.environ["OPENAI_API_KEY"] = "test-env-key"

    yield str(config_path)

    # Cleanup
    if "OPENAI_API_KEY" in os.environ:
        del os.environ["OPENAI_API_KEY"]


@pytest.fixture
def sample_messages() -> list:
    """Create sample message list."""
    return [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is 2+2?"},
    ]
