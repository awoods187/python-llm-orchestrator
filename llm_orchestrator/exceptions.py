"""Custom exceptions for LLM orchestrator."""


class OrchestratorError(Exception):
    """Base exception for orchestrator."""

    pass


class ProviderError(OrchestratorError):
    """Provider-specific error."""

    pass


class AllFallbacksFailedError(OrchestratorError):
    """All fallback models failed."""

    pass


class ConfigurationError(OrchestratorError):
    """Invalid configuration."""

    pass


class ModelNotFoundError(OrchestratorError):
    """Requested model not available."""

    pass
