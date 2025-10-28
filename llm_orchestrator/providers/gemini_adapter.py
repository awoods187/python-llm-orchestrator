"""Google Gemini provider adapter."""

import logging
from typing import Any, Dict, Iterator, List, Optional

import google.generativeai as genai
from google.api_core import exceptions as google_exceptions

from .base import BaseLLMProvider, LLMResponse
from ..exceptions import ProviderError

logger = logging.getLogger(__name__)


class GeminiAdapter(BaseLLMProvider):
    """Adapter for Google Gemini API."""

    def __init__(self, api_key: str, **config: Any) -> None:
        """Initialize Gemini client.

        Args:
            api_key: Google API key
            **config: Additional configuration
        """
        self.api_key = api_key
        genai.configure(api_key=api_key)
        self.provider_name = "gemini"
        logger.info("Gemini adapter initialized")

    def _convert_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Convert common message format to Gemini format.

        Gemini uses "user" and "model" roles, and system messages
        are typically included as the first user message.

        Args:
            messages: Common message format

        Returns:
            List of Gemini-formatted messages
        """
        gemini_messages = []
        system_content = None

        for msg in messages:
            if msg["role"] == "system":
                system_content = msg["content"]
            elif msg["role"] == "user":
                content = msg["content"]
                # Prepend system message to first user message
                if system_content:
                    content = f"{system_content}\n\n{content}"
                    system_content = None  # Only add once
                gemini_messages.append({"role": "user", "parts": [content]})
            elif msg["role"] == "assistant":
                gemini_messages.append({"role": "model", "parts": [msg["content"]]})

        return gemini_messages

    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count for text.

        This is a rough estimate using character count / 4.
        Gemini doesn't always provide token counts in responses.

        Args:
            text: Text to estimate tokens for

        Returns:
            int: Estimated token count
        """
        return len(text) // 4

    def send_request(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Send non-streaming request to Gemini.

        Args:
            messages: List of message dicts with "role" and "content"
            model: Model identifier (e.g., "gemini-pro")
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional Gemini parameters

        Returns:
            LLMResponse: Normalized response

        Raises:
            ProviderError: If the API request fails
        """
        try:
            logger.debug(f"Sending request to Gemini model: {model}")

            # Create model instance
            gemini_model = genai.GenerativeModel(model)

            # Convert messages
            gemini_messages = self._convert_messages(messages)

            # Build generation config
            generation_config = {
                "temperature": temperature,
            }

            if max_tokens is not None:
                generation_config["max_output_tokens"] = max_tokens

            # Add any additional kwargs to generation config
            generation_config.update(kwargs)

            # Start chat or generate response
            if len(gemini_messages) > 1:
                # Multi-turn conversation
                chat = gemini_model.start_chat(history=gemini_messages[:-1])
                response = chat.send_message(
                    gemini_messages[-1]["parts"][0],
                    generation_config=generation_config,
                )
            else:
                # Single message
                response = gemini_model.generate_content(
                    gemini_messages[0]["parts"][0],
                    generation_config=generation_config,
                )

            # Extract content
            content = response.text

            # Extract or estimate token usage
            # Note: Gemini may not always provide token counts
            prompt_tokens = self._estimate_tokens(
                " ".join(msg["content"] for msg in messages)
            )
            completion_tokens = self._estimate_tokens(content)

            tokens_used = {
                "prompt": prompt_tokens,
                "completion": completion_tokens,
                "total": prompt_tokens + completion_tokens,
            }

            logger.debug(f"Gemini request successful. Tokens used: {tokens_used}")

            return LLMResponse(
                content=content,
                model=model,
                tokens_used=tokens_used,
                provider=self.provider_name,
                raw_response={"text": content, "candidates": response.candidates},
            )

        except google_exceptions.Unauthenticated as e:
            logger.error(f"Gemini authentication failed: {e}")
            raise ProviderError(f"Gemini authentication failed: {e}") from e
        except google_exceptions.ResourceExhausted as e:
            logger.error(f"Gemini rate limit exceeded: {e}")
            raise ProviderError(f"Gemini rate limit exceeded: {e}") from e
        except google_exceptions.GoogleAPIError as e:
            logger.error(f"Gemini API error: {e}")
            raise ProviderError(f"Gemini API error: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in Gemini request: {e}")
            raise ProviderError(f"Unexpected Gemini error: {e}") from e

    def send_streaming_request(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> Iterator[str]:
        """Send streaming request to Gemini.

        Args:
            messages: List of message dicts with "role" and "content"
            model: Model identifier
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional Gemini parameters

        Yields:
            str: Content chunks

        Raises:
            ProviderError: If the API request fails
        """
        try:
            logger.debug(f"Sending streaming request to Gemini model: {model}")

            # Create model instance
            gemini_model = genai.GenerativeModel(model)

            # Convert messages
            gemini_messages = self._convert_messages(messages)

            # Build generation config
            generation_config = {
                "temperature": temperature,
            }

            if max_tokens is not None:
                generation_config["max_output_tokens"] = max_tokens

            # Add any additional kwargs to generation config
            generation_config.update(kwargs)

            # Start chat or generate response with streaming
            if len(gemini_messages) > 1:
                # Multi-turn conversation
                chat = gemini_model.start_chat(history=gemini_messages[:-1])
                response = chat.send_message(
                    gemini_messages[-1]["parts"][0],
                    generation_config=generation_config,
                    stream=True,
                )
            else:
                # Single message
                response = gemini_model.generate_content(
                    gemini_messages[0]["parts"][0],
                    generation_config=generation_config,
                    stream=True,
                )

            # Yield content chunks
            for chunk in response:
                if chunk.text:
                    yield chunk.text

            logger.debug("Gemini streaming request completed")

        except google_exceptions.Unauthenticated as e:
            logger.error(f"Gemini authentication failed: {e}")
            raise ProviderError(f"Gemini authentication failed: {e}") from e
        except google_exceptions.ResourceExhausted as e:
            logger.error(f"Gemini rate limit exceeded: {e}")
            raise ProviderError(f"Gemini rate limit exceeded: {e}") from e
        except google_exceptions.GoogleAPIError as e:
            logger.error(f"Gemini API error: {e}")
            raise ProviderError(f"Gemini API error: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in Gemini streaming: {e}")
            raise ProviderError(f"Unexpected Gemini error: {e}") from e

    def get_available_models(self) -> List[str]:
        """Fetch available models from Gemini API.

        Returns:
            List[str]: List of available model identifiers

        Raises:
            ProviderError: If the API request fails
        """
        try:
            logger.debug("Fetching available models from Gemini")

            models = genai.list_models()
            model_names = []

            for model in models:
                # Extract model name and filter for text generation models
                if "generateContent" in model.supported_generation_methods:
                    # Extract just the model name (e.g., "gemini-pro")
                    name = model.name.split("/")[-1] if "/" in model.name else model.name
                    model_names.append(name)

            logger.info(f"Found {len(model_names)} Gemini models")
            return sorted(model_names)

        except Exception as e:
            logger.error(f"Failed to fetch Gemini models: {e}")
            raise ProviderError(f"Failed to fetch Gemini models: {e}") from e

    def validate_model(self, model: str) -> bool:
        """Test if model is available.

        Args:
            model: Model identifier to validate

        Returns:
            bool: True if model is available, False otherwise
        """
        try:
            logger.debug(f"Validating Gemini model: {model}")

            # Try to create a model instance and get info
            available_models = self.get_available_models()
            is_valid = model in available_models

            logger.debug(f"Model {model} validation result: {is_valid}")
            return is_valid

        except Exception as e:
            logger.debug(f"Model {model} validation failed: {e}")
            return False
