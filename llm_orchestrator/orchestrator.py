"""Main orchestration class for LLM requests."""

import logging
import uuid
from typing import Any, Dict, Iterator, List, Optional

from .config.manager import ConfigManager, OrchestratorConfig
from .cost_tracker import CostTracker
from .exceptions import AllFallbacksFailedError, ProviderError
from .models.registry import ModelRegistry
from .providers.base import BaseLLMProvider, LLMResponse
from .providers.openai_adapter import OpenAIAdapter
from .providers.anthropic_adapter import AnthropicAdapter
from .providers.gemini_adapter import GeminiAdapter

logger = logging.getLogger(__name__)


class LLMOrchestrator:
    """Main orchestration class for multi-provider LLM requests."""

    def __init__(self, config_path: str) -> None:
        """Initialize orchestrator with config file.

        Args:
            config_path: Path to YAML configuration file

        Raises:
            ConfigurationError: If configuration is invalid
        """
        logger.info("Initializing LLM Orchestrator")

        # Load configuration
        self.config = ConfigManager.load_config(config_path)

        # Initialize providers
        self.providers = self._initialize_providers()

        # Initialize model registry
        self.registry = ModelRegistry(self.providers)

        # Initialize cost tracker
        self.cost_tracker = CostTracker(
            enabled=self.config.cost_tracking.enabled,
            log_path=self.config.cost_tracking.log_path,
        )

        # Generate session ID
        self.session_id = self._generate_session_id()

        # Refresh models on initialization
        logger.info("Refreshing model registry from providers")
        try:
            self.registry.refresh_models()
        except Exception as e:
            logger.warning(f"Failed to refresh models during init: {e}")

        logger.info(
            f"Orchestrator initialized with provider={self.config.active_provider}, "
            f"model={self.config.active_model}, session_id={self.session_id}"
        )

    def _initialize_providers(self) -> Dict[str, BaseLLMProvider]:
        """Initialize all configured providers.

        Returns:
            Dictionary mapping provider names to provider instances

        Raises:
            ConfigurationError: If provider initialization fails
        """
        providers = {}

        for provider_name, provider_config in self.config.providers.items():
            try:
                if provider_name == "openai":
                    providers[provider_name] = OpenAIAdapter(
                        api_key=provider_config.api_key
                    )
                elif provider_name == "anthropic":
                    providers[provider_name] = AnthropicAdapter(
                        api_key=provider_config.api_key
                    )
                elif provider_name == "gemini":
                    providers[provider_name] = GeminiAdapter(
                        api_key=provider_config.api_key
                    )
                else:
                    logger.warning(f"Unknown provider: {provider_name}, skipping")
                    continue

                logger.debug(f"Initialized provider: {provider_name}")

            except Exception as e:
                logger.error(f"Failed to initialize provider {provider_name}: {e}")
                raise

        return providers

    def _generate_session_id(self) -> str:
        """Generate unique session ID.

        Returns:
            Session ID string
        """
        return str(uuid.uuid4())

    def send_request(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Send non-streaming request with automatic fallback.

        Falls back to next model in fallback_models list (same provider only).
        Raises AllFallbacksFailedError if all models fail.

        Args:
            messages: List of message dicts with "role" and "content"
            temperature: Sampling temperature (0.0 to 1.0+)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters

        Returns:
            LLMResponse: Normalized response

        Raises:
            AllFallbacksFailedError: If all fallback models fail
        """
        provider_name = self.config.active_provider
        provider = self.providers[provider_name]
        fallback_models = self.config.providers[provider_name].fallback_models

        logger.info(
            f"Sending request to {provider_name} with {len(fallback_models)} "
            f"fallback models"
        )

        last_error = None
        for i, model in enumerate(fallback_models):
            try:
                if i > 0:
                    logger.warning(
                        f"Attempting fallback model {i+1}/{len(fallback_models)}: {model}"
                    )

                response = provider.send_request(
                    messages=messages,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **kwargs,
                )

                # Track cost
                self.cost_tracker.log_usage(
                    provider=provider_name,
                    model=model,
                    tokens=response.tokens_used,
                    session_id=self.session_id,
                )

                logger.info(
                    f"Request successful with model {model}. "
                    f"Tokens: {response.tokens_used['total']}"
                )

                return response

            except ProviderError as e:
                logger.warning(
                    f"Model {model} failed with error: {e}. "
                    f"{'Trying next fallback...' if i < len(fallback_models) - 1 else 'No more fallbacks.'}"
                )
                last_error = e
                continue
            except Exception as e:
                logger.error(f"Unexpected error with model {model}: {e}")
                last_error = e
                continue

        # All fallbacks failed
        error_msg = (
            f"All {len(fallback_models)} fallback models failed for {provider_name}. "
            f"Last error: {last_error}"
        )
        logger.error(error_msg)
        raise AllFallbacksFailedError(error_msg)

    def send_streaming_request(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> Iterator[str]:
        """Send streaming request with automatic fallback.

        Yields content chunks as strings.

        Args:
            messages: List of message dicts with "role" and "content"
            temperature: Sampling temperature (0.0 to 1.0+)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters

        Yields:
            str: Content chunks

        Raises:
            AllFallbacksFailedError: If all fallback models fail
        """
        provider_name = self.config.active_provider
        provider = self.providers[provider_name]
        fallback_models = self.config.providers[provider_name].fallback_models

        logger.info(
            f"Sending streaming request to {provider_name} with "
            f"{len(fallback_models)} fallback models"
        )

        last_error = None
        for i, model in enumerate(fallback_models):
            try:
                if i > 0:
                    logger.warning(
                        f"Attempting fallback model {i+1}/{len(fallback_models)}: {model}"
                    )

                # Get streaming iterator
                stream = provider.send_streaming_request(
                    messages=messages,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **kwargs,
                )

                # Yield chunks and collect for token estimation
                chunks = []
                for chunk in stream:
                    chunks.append(chunk)
                    yield chunk

                # Estimate tokens for cost tracking
                # This is approximate since we don't have exact token counts from streaming
                full_content = "".join(chunks)
                prompt_text = " ".join(msg["content"] for msg in messages)

                estimated_tokens = {
                    "prompt": len(prompt_text) // 4,  # Rough estimate
                    "completion": len(full_content) // 4,
                    "total": (len(prompt_text) + len(full_content)) // 4,
                }

                self.cost_tracker.log_usage(
                    provider=provider_name,
                    model=model,
                    tokens=estimated_tokens,
                    session_id=self.session_id,
                )

                logger.info(f"Streaming request successful with model {model}")

                # Success - exit function
                return

            except ProviderError as e:
                logger.warning(
                    f"Model {model} failed with error: {e}. "
                    f"{'Trying next fallback...' if i < len(fallback_models) - 1 else 'No more fallbacks.'}"
                )
                last_error = e
                continue
            except Exception as e:
                logger.error(f"Unexpected error with model {model}: {e}")
                last_error = e
                continue

        # All fallbacks failed
        error_msg = (
            f"All {len(fallback_models)} fallback models failed for {provider_name}. "
            f"Last error: {last_error}"
        )
        logger.error(error_msg)
        raise AllFallbacksFailedError(error_msg)

    def get_available_models(self, provider_name: str) -> List[str]:
        """Get available models for specific provider.

        Args:
            provider_name: Name of the provider

        Returns:
            List of model names

        Raises:
            ValueError: If provider not found
        """
        return self.registry.get_available_models(provider_name)

    def refresh_models(self, provider_name: Optional[str] = None) -> None:
        """Manually refresh model lists from providers.

        Args:
            provider_name: Specific provider to refresh, or None for all
        """
        logger.info(
            f"Refreshing models for {'all providers' if not provider_name else provider_name}"
        )
        self.registry.refresh_models(provider_name)

    def get_session_cost(self) -> float:
        """Get total cost for current session.

        Returns:
            Total cost in dollars
        """
        return self.cost_tracker.get_session_cost(self.session_id)

    def get_usage_report(self) -> Dict:
        """Get usage report for current session.

        Returns:
            Usage report dictionary
        """
        return self.cost_tracker.get_usage_report()

    def export_costs_to_csv(self, output_path: str) -> None:
        """Export cost tracking data to CSV.

        Args:
            output_path: Path to output CSV file
        """
        self.cost_tracker.export_to_csv(output_path)
