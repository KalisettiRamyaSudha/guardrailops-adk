"""Application-specific errors with stable API semantics."""


class GuardrailOpsError(Exception):
    """Base class for expected application errors."""


class ModelCredentialsMissingError(GuardrailOpsError):
    """Raised when a live model call is attempted without credentials."""


class AgentResponseError(GuardrailOpsError):
    """Raised when ADK completes without producing a usable final response."""

class ModelServiceUnavailableError(GuardrailOpsError):
    """Raised when the model provider is temporarily unavailable."""

