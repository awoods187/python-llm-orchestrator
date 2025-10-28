"""LLM Orchestrator - A unified interface for multi-provider LLM orchestration.

This library provides a clean, unified interface to OpenAI, Anthropic, and Google Gemini
models with dynamic model discovery, intelligent fallback, and comprehensive cost tracking.

Example usage:
    >>> from llm_orchestrator import LLMOrchestrator
    >>> orchestrator = LLMOrchestrator("config.yaml")
    >>> response = orchestrator.send_request(
    ...     messages=[{"role": "user", "content": "Hello!"}]
    ... )
    >>> print(response.content)
"""

__version__ = "0.1.0"

from .orchestrator import LLMOrchestrator
from .providers.base import LLMResponse
from .config.manager import ConfigManager
from .cost_tracker import CostTracker, UsageRecord
from .exceptions import (
    OrchestratorError,
    ProviderError,
    AllFallbacksFailedError,
    ConfigurationError,
    ModelNotFoundError,
)

__all__ = [
    # Main classes
    "LLMOrchestrator",
    "LLMResponse",
    "ConfigManager",
    "CostTracker",
    "UsageRecord",
    # Exceptions
    "OrchestratorError",
    "ProviderError",
    "AllFallbacksFailedError",
    "ConfigurationError",
    "ModelNotFoundError",
]
