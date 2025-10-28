"""Anthropic provider adapter."""

import logging
from typing import Any, Dict, Iterator, List, Optional

from anthropic import Anthropic
from anthropic import (
    AuthenticationError,
    RateLimitError,
    APIError,
    APIConnectionError,
)

from .base import BaseLLMProvider, LLMResponse
from ..exceptions import ProviderError

logger = logging.getLogger(__name__)


class AnthropicAdapter(BaseLLMProvider):
    """Adapter for Anthropic API."""

    def __init__(self, api_key: str, **config: Any) -> None:
        """Initialize Anthropic client.

        Args:
            api_key: Anthropic API key
            **config: Additional configuration
        """
        self.api_key = api_key
        self.client = Anthropic(api_key=api_key, **config)
        self.provider_name = "anthropic"
        logger.info("Anthropic adapter initialized")

    def _convert_messages(
        self, messages: List[Dict[str, str]]
    ) -> tuple[Optional[str], List[Dict[str, str]]]:
        """Convert common message format to Anthropic format.

        Anthropic requires system messages to be separate from the messages list.

        Args:
            messages: Common message format

        Returns:
            Tuple of (system_message, anthropic_messages)
        """
        system_message = None
        anthropic_messages = []

        for msg in messages:
            if msg["role"] == "system":
                # Anthropic uses a separate system parameter
                system_message = msg["content"]
            else:
                anthropic_messages.append(
                    {"role": msg["role"], "content": msg["content"]}
                )

        return system_message, anthropic_messages

    def send_request(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Send non-streaming request to Anthropic.

        Args:
            messages: List of message dicts with "role" and "content"
            model: Model identifier (e.g., "claude-3-opus-20240229")
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate (required by Anthropic)
            **kwargs: Additional Anthropic parameters

        Returns:
            LLMResponse: Normalized response

        Raises:
            ProviderError: If the API request fails
        """
        try:
            logger.debug(f"Sending request to Anthropic model: {model}")

            # Convert message format
            system_message, anthropic_messages = self._convert_messages(messages)

            # Build request parameters
            request_params: Dict[str, Any] = {
                "model": model,
                "messages": anthropic_messages,
                "temperature": temperature,
                "max_tokens": max_tokens or 1024,  # Anthropic requires max_tokens
            }

            # Add system message if present
            if system_message:
                request_params["system"] = system_message

            # Add any additional kwargs
            request_params.update(kwargs)

            # Make the API call
            response = self.client.messages.create(**request_params)

            # Extract content (Anthropic returns list of content blocks)
            content = ""
            for block in response.content:
                if hasattr(block, "text"):
                    content += block.text

            # Extract token usage
            tokens_used = {
                "prompt": response.usage.input_tokens if response.usage else 0,
                "completion": response.usage.output_tokens if response.usage else 0,
                "total": (response.usage.input_tokens + response.usage.output_tokens)
                if response.usage
                else 0,
            }

            logger.debug(f"Anthropic request successful. Tokens used: {tokens_used}")

            return LLMResponse(
                content=content,
                model=model,
                tokens_used=tokens_used,
                provider=self.provider_name,
                raw_response=response.model_dump(),
            )

        except AuthenticationError as e:
            logger.error(f"Anthropic authentication failed: {e}")
            raise ProviderError(f"Anthropic authentication failed: {e}") from e
        except RateLimitError as e:
            logger.error(f"Anthropic rate limit exceeded: {e}")
            raise ProviderError(f"Anthropic rate limit exceeded: {e}") from e
        except APIConnectionError as e:
            logger.error(f"Anthropic connection error: {e}")
            raise ProviderError(f"Anthropic connection error: {e}") from e
        except APIError as e:
            logger.error(f"Anthropic API error: {e}")
            raise ProviderError(f"Anthropic API error: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in Anthropic request: {e}")
            raise ProviderError(f"Unexpected Anthropic error: {e}") from e

    def send_streaming_request(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> Iterator[str]:
        """Send streaming request to Anthropic.

        Args:
            messages: List of message dicts with "role" and "content"
            model: Model identifier
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional Anthropic parameters

        Yields:
            str: Content chunks

        Raises:
            ProviderError: If the API request fails
        """
        try:
            logger.debug(f"Sending streaming request to Anthropic model: {model}")

            # Convert message format
            system_message, anthropic_messages = self._convert_messages(messages)

            # Build request parameters
            request_params: Dict[str, Any] = {
                "model": model,
                "messages": anthropic_messages,
                "temperature": temperature,
                "max_tokens": max_tokens or 1024,
                "stream": True,
            }

            # Add system message if present
            if system_message:
                request_params["system"] = system_message

            # Add any additional kwargs
            request_params.update(kwargs)

            # Make the streaming API call
            with self.client.messages.stream(**request_params) as stream:
                for text in stream.text_stream:
                    yield text

            logger.debug("Anthropic streaming request completed")

        except AuthenticationError as e:
            logger.error(f"Anthropic authentication failed: {e}")
            raise ProviderError(f"Anthropic authentication failed: {e}") from e
        except RateLimitError as e:
            logger.error(f"Anthropic rate limit exceeded: {e}")
            raise ProviderError(f"Anthropic rate limit exceeded: {e}") from e
        except APIConnectionError as e:
            logger.error(f"Anthropic connection error: {e}")
            raise ProviderError(f"Anthropic connection error: {e}") from e
        except APIError as e:
            logger.error(f"Anthropic API error: {e}")
            raise ProviderError(f"Anthropic API error: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in Anthropic streaming: {e}")
            raise ProviderError(f"Unexpected Anthropic error: {e}") from e

    def get_available_models(self) -> List[str]:
        """Fetch available models from Anthropic.

        Note: Anthropic doesn't provide a models list endpoint, so we return
        a hardcoded list of known models.

        Returns:
            List[str]: List of known Anthropic models
        """
        logger.debug("Returning known Anthropic models (no API endpoint available)")

        # Anthropic doesn't have a models list API endpoint
        # Return known models as of the implementation date
        known_models = [
            "claude-3-opus-20240229",
            "claude-3-sonnet-20240229",
            "claude-3-haiku-20240307",
            "claude-2.1",
            "claude-2.0",
            "claude-instant-1.2",
        ]

        return known_models

    def validate_model(self, model: str) -> bool:
        """Test if model is available.

        Since Anthropic doesn't provide a models list endpoint, we validate
        by checking against known models or attempting a minimal API call.

        Args:
            model: Model identifier to validate

        Returns:
            bool: True if model is available, False otherwise
        """
        try:
            logger.debug(f"Validating Anthropic model: {model}")

            # Try a minimal API call to validate the model
            self.client.messages.create(
                model=model,
                messages=[{"role": "user", "content": "Hi"}],
                max_tokens=1,
            )

            logger.debug(f"Model {model} is valid")
            return True

        except Exception as e:
            logger.debug(f"Model {model} validation failed: {e}")
            return False
