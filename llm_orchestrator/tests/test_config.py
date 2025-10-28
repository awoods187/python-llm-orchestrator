"""Tests for configuration management."""

import os

import pytest
import yaml

from llm_orchestrator.config.manager import ConfigManager, OrchestratorConfig
from llm_orchestrator.exceptions import ConfigurationError


def test_yaml_parsing(sample_config_file: str) -> None:
    """Test YAML config loading."""
    config = ConfigManager.load_config(sample_config_file)

    assert isinstance(config, OrchestratorConfig)
    assert config.active_provider == "openai"
    assert config.active_model == "gpt-4"
    assert "openai" in config.providers
    assert "anthropic" in config.providers
    assert "gemini" in config.providers


def test_env_var_resolution(sample_config_with_env_vars: str) -> None:
    """Test ${VAR} replacement."""
    config = ConfigManager.load_config(sample_config_with_env_vars)

    assert config.providers["openai"].api_key == "test-env-key"


def test_missing_env_var(tmp_path) -> None:
    """Test error when environment variable is missing."""
    config_dict = {
        "active_provider": "openai",
        "active_model": "gpt-4",
        "providers": {
            "openai": {
                "api_key": "${MISSING_API_KEY}",
                "fallback_models": ["gpt-4"],
            },
        },
    }

    config_path = tmp_path / "test_config.yaml"
    with open(config_path, "w") as f:
        yaml.dump(config_dict, f)

    # Ensure env var doesn't exist
    if "MISSING_API_KEY" in os.environ:
        del os.environ["MISSING_API_KEY"]

    with pytest.raises(ConfigurationError, match="Environment variable.*not found"):
        ConfigManager.load_config(str(config_path))


def test_invalid_active_provider(tmp_path) -> None:
    """Test validation error for invalid active_provider."""
    config_dict = {
        "active_provider": "nonexistent",
        "active_model": "gpt-4",
        "providers": {
            "openai": {
                "api_key": "test-key",
                "fallback_models": ["gpt-4"],
            },
        },
    }

    config_path = tmp_path / "test_config.yaml"
    with open(config_path, "w") as f:
        yaml.dump(config_dict, f)

    with pytest.raises(ConfigurationError, match="not found in providers"):
        ConfigManager.load_config(str(config_path))


def test_missing_required_fields(tmp_path) -> None:
    """Test validation error for missing required fields."""
    config_dict = {
        "active_provider": "openai",
        # Missing active_model
        "providers": {
            "openai": {
                "api_key": "test-key",
            },
        },
    }

    config_path = tmp_path / "test_config.yaml"
    with open(config_path, "w") as f:
        yaml.dump(config_dict, f)

    with pytest.raises(ConfigurationError):
        ConfigManager.load_config(str(config_path))


def test_empty_config_file(tmp_path) -> None:
    """Test error on empty config file."""
    config_path = tmp_path / "empty_config.yaml"
    config_path.write_text("")

    with pytest.raises(ConfigurationError, match="Empty configuration file"):
        ConfigManager.load_config(str(config_path))


def test_missing_config_file() -> None:
    """Test error when config file doesn't exist."""
    with pytest.raises(ConfigurationError, match="not found"):
        ConfigManager.load_config("nonexistent_config.yaml")


def test_create_example_config(tmp_path) -> None:
    """Test creation of example config."""
    output_path = tmp_path / "example_config.yaml"

    ConfigManager.create_example_config(str(output_path))

    assert output_path.exists()

    # Verify it can be loaded
    with open(output_path) as f:
        config_dict = yaml.safe_load(f)

    assert "active_provider" in config_dict
    assert "providers" in config_dict
    assert "openai" in config_dict["providers"]


def test_fallback_models_defaults(tmp_path) -> None:
    """Test that fallback_models defaults to empty list."""
    config_dict = {
        "active_provider": "openai",
        "active_model": "gpt-4",
        "providers": {
            "openai": {
                "api_key": "test-key",
                # No fallback_models specified
            },
        },
    }

    config_path = tmp_path / "test_config.yaml"
    with open(config_path, "w") as f:
        yaml.dump(config_dict, f)

    config = ConfigManager.load_config(str(config_path))

    assert config.providers["openai"].fallback_models == ["gpt-4"]  # Active model added


def test_cost_tracking_defaults(tmp_path) -> None:
    """Test that cost_tracking has sensible defaults."""
    config_dict = {
        "active_provider": "openai",
        "active_model": "gpt-4",
        "providers": {
            "openai": {
                "api_key": "test-key",
                "fallback_models": ["gpt-4"],
            },
        },
        # No cost_tracking specified
    }

    config_path = tmp_path / "test_config.yaml"
    with open(config_path, "w") as f:
        yaml.dump(config_dict, f)

    config = ConfigManager.load_config(str(config_path))

    assert config.cost_tracking.enabled is True
    assert config.cost_tracking.log_path == "./llm_costs.log"
