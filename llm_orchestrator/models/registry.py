"""Model registry for discovery and caching."""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from ..providers.base import BaseLLMProvider
from ..exceptions import ModelNotFoundError

logger = logging.getLogger(__name__)


@dataclass
class ModelInfo:
    """Model metadata."""

    name: str
    provider: str
    deprecated: bool = False
    last_validated: Optional[datetime] = None


class ModelRegistry:
    """Manages model discovery and caching."""

    def __init__(self, providers: Dict[str, BaseLLMProvider]) -> None:
        """Initialize model registry.

        Args:
            providers: Dictionary mapping provider names to provider instances
        """
        self.providers = providers
        self.cache: Dict[str, List[ModelInfo]] = {}
        self.cache_timestamp: Optional[datetime] = None
        logger.info(f"Model registry initialized with {len(providers)} providers")

    def refresh_models(self, provider_name: Optional[str] = None) -> None:
        """Fetch fresh model lists from provider APIs.

        This method calls the provider's get_available_models() API and updates
        the cache. Models that were in the previous cache but not in the new
        list are marked as deprecated (not removed).

        Args:
            provider_name: Specific provider to refresh, or None for all providers
        """
        if provider_name:
            if provider_name not in self.providers:
                raise ValueError(f"Provider '{provider_name}' not found")
            providers_to_refresh = {provider_name: self.providers[provider_name]}
        else:
            providers_to_refresh = self.providers

        logger.info(
            f"Refreshing models for {len(providers_to_refresh)} provider(s)"
        )

        for prov_name, provider in providers_to_refresh.items():
            try:
                # Fetch fresh model list from API
                new_models = provider.get_available_models()
                logger.debug(f"Fetched {len(new_models)} models from {prov_name}")

                # Get existing cache for this provider
                existing_models = {
                    m.name: m for m in self.cache.get(prov_name, [])
                }

                # Build new cache
                updated_cache = []

                # Add new models or update existing
                for model_name in new_models:
                    if model_name in existing_models:
                        # Update existing model (mark as not deprecated)
                        model_info = existing_models[model_name]
                        model_info.deprecated = False
                        model_info.last_validated = datetime.now()
                    else:
                        # New model
                        model_info = ModelInfo(
                            name=model_name,
                            provider=prov_name,
                            deprecated=False,
                            last_validated=datetime.now(),
                        )
                    updated_cache.append(model_info)

                # Mark models no longer in API as deprecated
                for model_name, model_info in existing_models.items():
                    if model_name not in new_models:
                        logger.info(
                            f"Model {model_name} no longer available, marking deprecated"
                        )
                        model_info.deprecated = True
                        updated_cache.append(model_info)

                # Update cache
                self.cache[prov_name] = updated_cache
                logger.info(
                    f"Updated cache for {prov_name}: {len(updated_cache)} models "
                    f"({len([m for m in updated_cache if not m.deprecated])} active)"
                )

            except Exception as e:
                logger.error(f"Failed to refresh models for {prov_name}: {e}")
                # Don't raise, continue with other providers

        # Update cache timestamp
        self.cache_timestamp = datetime.now()

    def get_available_models(
        self,
        provider_name: str,
        include_deprecated: bool = False,
    ) -> List[str]:
        """Get cached model list for provider.

        Args:
            provider_name: Name of the provider
            include_deprecated: Whether to include deprecated models

        Returns:
            List of model names

        Raises:
            ValueError: If provider not found
        """
        if provider_name not in self.providers:
            raise ValueError(f"Provider '{provider_name}' not found")

        if provider_name not in self.cache:
            logger.warning(
                f"No cached models for {provider_name}, returning empty list. "
                "Call refresh_models() first."
            )
            return []

        models = self.cache[provider_name]

        if include_deprecated:
            return [m.name for m in models]
        else:
            return [m.name for m in models if not m.deprecated]

    def is_model_deprecated(self, provider_name: str, model_name: str) -> bool:
        """Check if model is marked deprecated.

        Args:
            provider_name: Name of the provider
            model_name: Name of the model

        Returns:
            bool: True if deprecated, False otherwise

        Raises:
            ModelNotFoundError: If model not in cache
        """
        if provider_name not in self.cache:
            raise ModelNotFoundError(
                f"No models cached for provider '{provider_name}'"
            )

        for model in self.cache[provider_name]:
            if model.name == model_name:
                return model.deprecated

        raise ModelNotFoundError(
            f"Model '{model_name}' not found in cache for provider '{provider_name}'"
        )

    def validate_model(self, provider_name: str, model_name: str) -> bool:
        """Test model availability with actual API call.

        Args:
            provider_name: Name of the provider
            model_name: Name of the model

        Returns:
            bool: True if model is available, False otherwise

        Raises:
            ValueError: If provider not found
        """
        if provider_name not in self.providers:
            raise ValueError(f"Provider '{provider_name}' not found")

        provider = self.providers[provider_name]
        is_valid = provider.validate_model(model_name)

        # Update cache if model is in cache
        if provider_name in self.cache:
            for model in self.cache[provider_name]:
                if model.name == model_name:
                    model.last_validated = datetime.now()
                    if is_valid and model.deprecated:
                        logger.info(
                            f"Model {model_name} validated successfully, "
                            "marking as not deprecated"
                        )
                        model.deprecated = False
                    break

        return is_valid

    def get_model_info(self, provider_name: str, model_name: str) -> Optional[ModelInfo]:
        """Get detailed info about a specific model.

        Args:
            provider_name: Name of the provider
            model_name: Name of the model

        Returns:
            ModelInfo or None if not found
        """
        if provider_name not in self.cache:
            return None

        for model in self.cache[provider_name]:
            if model.name == model_name:
                return model

        return None
