"""Abstract base class for all LLM providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Iterator, List, Optional


@dataclass
class LLMResponse:
    """Normalized response format across all providers."""

    content: str
    model: str
    tokens_used: Dict[str, int]  # {"prompt": X, "completion": Y, "total": Z}
    provider: str
    raw_response: Optional[Dict] = field(default=None, repr=False)


class BaseLLMProvider(ABC):
    """Abstract base class for all LLM providers."""

    @abstractmethod
    def __init__(self, api_key: str, **config: Dict) -> None:
        """Initialize provider with API key and optional config.

        Args:
            api_key: API key for the provider
            **config: Additional provider-specific configuration
        """
        pass

    @abstractmethod
    def send_request(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Dict,
    ) -> LLMResponse:
        """Send non-streaming request. Returns normalized response.

        Args:
            messages: List of message dicts with "role" and "content"
            model: Model identifier
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters

        Returns:
            LLMResponse: Normalized response object

        Raises:
            ProviderError: If the API request fails
        """
        pass

    @abstractmethod
    def send_streaming_request(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Dict,
    ) -> Iterator[str]:
        """Send streaming request. Yields content chunks as strings.

        Args:
            messages: List of message dicts with "role" and "content"
            model: Model identifier
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters

        Yields:
            str: Content chunks

        Raises:
            ProviderError: If the API request fails
        """
        pass

    @abstractmethod
    def get_available_models(self) -> List[str]:
        """Fetch current model list from provider API.

        Returns:
            List[str]: List of available model identifiers

        Raises:
            ProviderError: If the API request fails
        """
        pass

    @abstractmethod
    def validate_model(self, model: str) -> bool:
        """Test if model is available via API call.

        Args:
            model: Model identifier to validate

        Returns:
            bool: True if model is available, False otherwise
        """
        pass
