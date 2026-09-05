from typing import Any, Dict, Optional


class AppException(Exception):
    """Base application exception with safe defaults."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: str = "INTERNAL_SERVER_ERROR",
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = self._sanitize_details(details or {})
        super().__init__(self.message)

    def _sanitize_details(self, details: Dict[str, Any]) -> Dict[str, Any]:
        """Remove potentially sensitive information from exception details."""
        sensitive_keys = ['password', 'secret', 'token', 'auth', 'credential', 'api_key']
        # Be more specific to avoid false positives like 'idempotency_key'
        return self._sanitize_dict_recursive(details, sensitive_keys)
    
    def _sanitize_dict_recursive(self, data: Any, sensitive_keys: list) -> Any:
        """Recursively sanitize dictionaries and nested structures."""
        if isinstance(data, dict):
            sanitized = {}
            for key, value in data.items():
                key_lower = key.lower()
                if any(sensitive in key_lower for sensitive in sensitive_keys):
                    sanitized[key] = "[REDACTED]"
                else:
                    sanitized[key] = self._sanitize_dict_recursive(value, sensitive_keys)
            return sanitized
        elif isinstance(data, list):
            return [self._sanitize_dict_recursive(item, sensitive_keys) for item in data]
        else:
            return data


class NotFoundException(AppException):
    def __init__(
        self,
        message: str = "Resource not found",
        error_code: str = "RESOURCE_NOT_FOUND",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=404,
            error_code=error_code,
            details=details,
        )


class ConflictException(AppException):
    def __init__(
        self,
        message: str = "Resource conflict detected",
        error_code: str = "RESOURCE_CONFLICT",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=409,
            error_code=error_code,
            details=details,
        )


class DuplicateEventException(ConflictException):
    def __init__(
        self,
        message: str = "Duplicate event received and rejected by idempotency control",
        idempotency_key: Optional[str] = None,
    ):
        details = {"idempotency_key": idempotency_key} if idempotency_key else {}
        super().__init__(
            message=message,
            error_code="DUPLICATE_EVENT",
            details=details,
        )


class UnauthorizedException(AppException):
    def __init__(
        self,
        message: str = "Authentication credentials required or invalid",
        error_code: str = "UNAUTHORIZED",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=401,
            error_code=error_code,
            details=details,
        )


class ForbiddenException(AppException):
    def __init__(
        self,
        message: str = "Insufficient permissions for requested resource",
        error_code: str = "FORBIDDEN",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=403,
            error_code=error_code,
            details=details,
        )


class ValidationException(AppException):
    def __init__(
        self,
        message: str = "Validation failed for request parameters",
        error_code: str = "VALIDATION_ERROR",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=422,
            error_code=error_code,
            details=details,
        )


class ServiceUnavailableException(AppException):
    def __init__(
        self,
        message: str = "Downstream service unavailable",
        error_code: str = "SERVICE_UNAVAILABLE",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=503,
            error_code=error_code,
            details=details,
        )


class DatabaseException(AppException):
    """Database-related exceptions."""

    def __init__(
        self,
        message: str = "Database operation failed",
        error_code: str = "DATABASE_ERROR",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=500,
            error_code=error_code,
            details=details,
        )


class ExternalServiceException(AppException):
    """External service integration exceptions."""

    def __init__(
        self,
        message: str = "External service integration failed",
        error_code: str = "EXTERNAL_SERVICE_ERROR",
        service_name: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        final_details = details or {}
        if service_name:
            final_details["service"] = service_name
        
        super().__init__(
            message=message,
            status_code=502,
            error_code=error_code,
            details=final_details,
        )


class RateLimitException(AppException):
    """Rate limiting exceptions."""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        error_code: str = "RATE_LIMIT_EXCEEDED",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=429,
            error_code=error_code,
            details=details,
        )


class RecoverableException(AppException):
    """Exception for recoverable errors in the recovery pipeline."""

    def __init__(
        self,
        message: str = "Recovery pipeline encountered a recoverable error",
        error_code: str = "RECOVERABLE_ERROR",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            status_code=500,
            error_code=error_code,
            details=details,
        )
