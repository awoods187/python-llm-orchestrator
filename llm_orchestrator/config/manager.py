"""Configuration management with Pydantic validation."""

import logging
import os
from typing import Dict, List

import yaml
from pydantic import BaseModel, field_validator, model_validator

from ..exceptions import ConfigurationError

logger = logging.getLogger(__name__)


class ProviderConfig(BaseModel):
    """Configuration for a single provider."""

    api_key: str
    fallback_models: List[str] = []

    @field_validator("api_key")
    @classmethod
    def resolve_env_var(cls, v: str) -> str:
        """Resolve ${VAR_NAME} to environment variable.

        Args:
            v: The value to resolve

        Returns:
            Resolved value from environment or original value

        Raises:
            ConfigurationError: If env var is referenced but not found
        """
        if v.startswith("${") and v.endswith("}"):
            var_name = v[2:-1]
            env_value = os.getenv(var_name)
            if env_value is None:
                raise ConfigurationError(
                    f"Environment variable '{var_name}' not found"
                )
            logger.debug(f"Resolved environment variable: {var_name}")
            return env_value
        return v


class CostTrackingConfig(BaseModel):
    """Cost tracking configuration."""

    enabled: bool = True
    log_path: str = "./llm_costs.log"


class OrchestratorConfig(BaseModel):
    """Main orchestrator configuration."""

    active_provider: str
    active_model: str
    providers: Dict[str, ProviderConfig]
    cost_tracking: CostTrackingConfig = CostTrackingConfig()

    @model_validator(mode="after")
    def validate_active_provider(self) -> "OrchestratorConfig":
        """Ensure active_provider exists in providers dict.

        Returns:
            Self after validation

        Raises:
            ConfigurationError: If active_provider not in providers
        """
        if self.active_provider not in self.providers:
            raise ConfigurationError(
                f"active_provider '{self.active_provider}' not found in providers"
            )
        return self

    @model_validator(mode="after")
    def validate_active_model(self) -> "OrchestratorConfig":
        """Ensure active_model is in the active provider's fallback_models.

        Returns:
            Self after validation

        Raises:
            ConfigurationError: If active_model not in fallback_models
        """
        provider_config = self.providers.get(self.active_provider)
        if provider_config:
            if (
                provider_config.fallback_models
                and self.active_model not in provider_config.fallback_models
            ):
                logger.warning(
                    f"active_model '{self.active_model}' not in "
                    f"fallback_models for '{self.active_provider}'. "
                    "Adding it as the first fallback model."
                )
                # Insert active_model as first fallback if not present
                provider_config.fallback_models.insert(0, self.active_model)
        return self


class ConfigManager:
    """Handles YAML config loading and validation."""

    @staticmethod
    def load_config(config_path: str) -> OrchestratorConfig:
        """Load and validate YAML configuration.

        Args:
            config_path: Path to YAML configuration file

        Returns:
            OrchestratorConfig: Validated configuration object

        Raises:
            ConfigurationError: If config file is invalid or missing
        """
        try:
            logger.info(f"Loading configuration from: {config_path}")

            with open(config_path) as f:
                raw_config = yaml.safe_load(f)

            if not raw_config:
                raise ConfigurationError(f"Empty configuration file: {config_path}")

            # Pydantic validation
            config = OrchestratorConfig(**raw_config)

            logger.info(
                f"Configuration loaded successfully. "
                f"Active provider: {config.active_provider}, "
                f"Active model: {config.active_model}"
            )

            return config

        except FileNotFoundError as e:
            raise ConfigurationError(f"Configuration file not found: {config_path}") from e
        except yaml.YAMLError as e:
            raise ConfigurationError(f"Invalid YAML in config file: {e}") from e
        except Exception as e:
            raise ConfigurationError(f"Failed to load configuration: {e}") from e

    @staticmethod
    def create_example_config(output_path: str = "config.yaml") -> None:
        """Create an example configuration file.

        Args:
            output_path: Where to write the example config
        """
        example_config = {
            "active_provider": "openai",
            "active_model": "gpt-4",
            "providers": {
                "openai": {
                    "api_key": "${OPENAI_API_KEY}",
                    "fallback_models": ["gpt-4", "gpt-3.5-turbo"],
                },
                "anthropic": {
                    "api_key": "${ANTHROPIC_API_KEY}",
                    "fallback_models": [
                        "claude-3-opus-20240229",
                        "claude-3-sonnet-20240229",
                    ],
                },
                "gemini": {
                    "api_key": "${GEMINI_API_KEY}",
                    "fallback_models": ["gemini-pro"],
                },
            },
            "cost_tracking": {
                "enabled": True,
                "log_path": "./llm_costs.log",
            },
        }

        with open(output_path, "w") as f:
            yaml.dump(example_config, f, default_flow_style=False, sort_keys=False)

        logger.info(f"Example configuration written to: {output_path}")
