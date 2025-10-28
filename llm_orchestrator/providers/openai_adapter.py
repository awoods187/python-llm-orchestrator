"""OpenAI provider adapter."""

import logging
from typing import Any, Dict, Iterator, List, Optional

from openai import OpenAI
from openai import AuthenticationError, RateLimitError, APIError, APIConnectionError

from .base import BaseLLMProvider, LLMResponse
from ..exceptions import ProviderError

logger = logging.getLogger(__name__)


class OpenAIAdapter(BaseLLMProvider):
    """Adapter for OpenAI API."""

    def __init__(self, api_key: str, **config: Any) -> None:
        """Initialize OpenAI client.

        Args:
            api_key: OpenAI API key
            **config: Additional configuration (e.g., organization, base_url)
        """
        self.api_key = api_key
        self.client = OpenAI(api_key=api_key, **config)
        self.provider_name = "openai"
        logger.info("OpenAI adapter initialized")

    def send_request(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Send non-streaming request to OpenAI.

        Args:
            messages: List of message dicts with "role" and "content"
            model: Model identifier (e.g., "gpt-4", "gpt-3.5-turbo")
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional OpenAI parameters

        Returns:
            LLMResponse: Normalized response

        Raises:
            ProviderError: If the API request fails
        """
        try:
            logger.debug(f"Sending request to OpenAI model: {model}")

            # Build request parameters
            request_params: Dict[str, Any] = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
            }

            if max_tokens is not None:
                request_params["max_tokens"] = max_tokens

            # Add any additional kwargs
            request_params.update(kwargs)

            # Make the API call
            response = self.client.chat.completions.create(**request_params)

            # Extract content
            content = response.choices[0].message.content or ""

            # Extract token usage
            tokens_used = {
                "prompt": response.usage.prompt_tokens if response.usage else 0,
                "completion": response.usage.completion_tokens
                if response.usage
                else 0,
                "total": response.usage.total_tokens if response.usage else 0,
            }

            logger.debug(f"OpenAI request successful. Tokens used: {tokens_used}")

            return LLMResponse(
                content=content,
                model=model,
                tokens_used=tokens_used,
                provider=self.provider_name,
                raw_response=response.model_dump(),
            )

        except AuthenticationError as e:
            logger.error(f"OpenAI authentication failed: {e}")
            raise ProviderError(f"OpenAI authentication failed: {e}") from e
        except RateLimitError as e:
            logger.error(f"OpenAI rate limit exceeded: {e}")
            raise ProviderError(f"OpenAI rate limit exceeded: {e}") from e
        except APIConnectionError as e:
            logger.error(f"OpenAI connection error: {e}")
            raise ProviderError(f"OpenAI connection error: {e}") from e
        except APIError as e:
            logger.error(f"OpenAI API error: {e}")
            raise ProviderError(f"OpenAI API error: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in OpenAI request: {e}")
            raise ProviderError(f"Unexpected OpenAI error: {e}") from e

    def send_streaming_request(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> Iterator[str]:
        """Send streaming request to OpenAI.

        Args:
            messages: List of message dicts with "role" and "content"
            model: Model identifier
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional OpenAI parameters

        Yields:
            str: Content chunks

        Raises:
            ProviderError: If the API request fails
        """
        try:
            logger.debug(f"Sending streaming request to OpenAI model: {model}")

            # Build request parameters
            request_params: Dict[str, Any] = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "stream": True,
            }

            if max_tokens is not None:
                request_params["max_tokens"] = max_tokens

            # Add any additional kwargs
            request_params.update(kwargs)

            # Make the streaming API call
            stream = self.client.chat.completions.create(**request_params)

            # Yield content chunks
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

            logger.debug("OpenAI streaming request completed")

        except AuthenticationError as e:
            logger.error(f"OpenAI authentication failed: {e}")
            raise ProviderError(f"OpenAI authentication failed: {e}") from e
        except RateLimitError as e:
            logger.error(f"OpenAI rate limit exceeded: {e}")
            raise ProviderError(f"OpenAI rate limit exceeded: {e}") from e
        except APIConnectionError as e:
            logger.error(f"OpenAI connection error: {e}")
            raise ProviderError(f"OpenAI connection error: {e}") from e
        except APIError as e:
            logger.error(f"OpenAI API error: {e}")
            raise ProviderError(f"OpenAI API error: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in OpenAI streaming: {e}")
            raise ProviderError(f"Unexpected OpenAI error: {e}") from e

    def get_available_models(self) -> List[str]:
        """Fetch available models from OpenAI API.

        Returns:
            List[str]: List of base model identifiers (excludes fine-tuned models)

        Raises:
            ProviderError: If the API request fails
        """
        try:
            logger.debug("Fetching available models from OpenAI")

            models_response = self.client.models.list()
            all_models = [model.id for model in models_response.data]

            # Filter out fine-tuned models (contain "ft-" or ":")
            base_models = [
                m
                for m in all_models
                if "ft-" not in m.lower() and ":" not in m
            ]

            logger.info(f"Found {len(base_models)} OpenAI base models")
            return sorted(base_models)

        except Exception as e:
            logger.error(f"Failed to fetch OpenAI models: {e}")
            raise ProviderError(f"Failed to fetch OpenAI models: {e}") from e

    def validate_model(self, model: str) -> bool:
        """Test if model is available via API call.

        Args:
            model: Model identifier to validate

        Returns:
            bool: True if model is available, False otherwise
        """
        try:
            logger.debug(f"Validating OpenAI model: {model}")

            # Try to retrieve the model
            self.client.models.retrieve(model)

            logger.debug(f"Model {model} is valid")
            return True

        except Exception as e:
            logger.debug(f"Model {model} validation failed: {e}")
            return False
