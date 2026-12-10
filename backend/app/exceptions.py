"""Typed application exceptions mapped to clean HTTP error responses."""


class AppError(Exception):
    """Base application exception with HTTP status code and machine-readable code."""

    def __init__(self, message: str, status_code: int = 500, error_code: str = "internal_error") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


class ValidationAppError(AppError):
    """Raised when user input or uploaded document validation fails."""

    def __init__(self, message: str, error_code: str = "validation_error") -> None:
        super().__init__(message=message, status_code=400, error_code=error_code)


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str, error_code: str = "not_found") -> None:
        super().__init__(message=message, status_code=404, error_code=error_code)


class ExternalServiceError(AppError):
    """Raised when an upstream LLM, embedding, or vector store call fails."""

    def __init__(self, message: str, status_code: int = 502, error_code: str = "external_service_error") -> None:
        super().__init__(message=message, status_code=status_code, error_code=error_code)


class ConfigurationError(AppError):
    """Raised when required configuration such as API keys is missing."""

    def __init__(self, message: str, error_code: str = "configuration_error") -> None:
        super().__init__(message=message, status_code=500, error_code=error_code)

