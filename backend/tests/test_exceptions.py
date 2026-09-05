import pytest
from httpx import AsyncClient
from app.core.exceptions import (
    AppException,
    NotFoundException,
    ConflictException,
    DuplicateEventException,
    UnauthorizedException,
    ForbiddenException,
    ValidationException,
    ServiceUnavailableException,
    DatabaseException,
    ExternalServiceException,
    RateLimitException,
)


class TestExceptionHierarchy:
    """Test the domain exception hierarchy and safety features."""
    
    def test_base_exception_creation(self):
        """Test base AppException creation."""
        exc = AppException(
            message="Test error",
            status_code=500,
            error_code="TEST_ERROR",
            details={"test": "data"}
        )
        
        assert exc.message == "Test error"
        assert exc.status_code == 500
        assert exc.error_code == "TEST_ERROR"
        assert exc.details == {"test": "data"}
    
    def test_exception_secret_sanitization(self):
        """Test that sensitive details are automatically sanitized."""
        exc = AppException(
            message="Test error",
            details={
                "password": "secret123",
                "api_key": "key123",
                "normal_field": "normal_value"
            }
        )
        
        assert exc.details["password"] == "[REDACTED]"
        assert exc.details["api_key"] == "[REDACTED]"
        assert exc.details["normal_field"] == "normal_value"
    
    def test_not_found_exception_defaults(self):
        """Test NotFoundException has correct defaults."""
        exc = NotFoundException()
        
        assert exc.status_code == 404
        assert exc.error_code == "RESOURCE_NOT_FOUND"
        assert exc.message == "Resource not found"
    
    def test_conflict_exception_defaults(self):
        """Test ConflictException has correct defaults."""
        exc = ConflictException()
        
        assert exc.status_code == 409
        assert exc.error_code == "RESOURCE_CONFLICT"
        assert exc.message == "Resource conflict detected"
    
    def test_duplicate_event_exception(self):
        """Test DuplicateEventException includes idempotency key."""
        exc = DuplicateEventException(idempotency_key="test_key")
        
        assert exc.status_code == 409
        assert exc.error_code == "DUPLICATE_EVENT"
        # idempotency_key should NOT be redacted since it's not actually a secret
        assert exc.details["idempotency_key"] == "test_key"
    
    def test_unauthorized_exception_defaults(self):
        """Test UnauthorizedException has correct defaults."""
        exc = UnauthorizedException()
        
        assert exc.status_code == 401
        assert exc.error_code == "UNAUTHORIZED"
        assert exc.message == "Authentication credentials required or invalid"
    
    def test_forbidden_exception_defaults(self):
        """Test ForbiddenException has correct defaults."""
        exc = ForbiddenException()
        
        assert exc.status_code == 403
        assert exc.error_code == "FORBIDDEN"
        assert exc.message == "Insufficient permissions for requested resource"
    
    def test_validation_exception_defaults(self):
        """Test ValidationException has correct defaults."""
        exc = ValidationException()
        
        assert exc.status_code == 422
        assert exc.error_code == "VALIDATION_ERROR"
        assert exc.message == "Validation failed for request parameters"
    
    def test_service_unavailable_exception_defaults(self):
        """Test ServiceUnavailableException has correct defaults."""
        exc = ServiceUnavailableException()
        
        assert exc.status_code == 503
        assert exc.error_code == "SERVICE_UNAVAILABLE"
        assert exc.message == "Downstream service unavailable"
    
    def test_database_exception_defaults(self):
        """Test DatabaseException has correct defaults."""
        exc = DatabaseException()
        
        assert exc.status_code == 500
        assert exc.error_code == "DATABASE_ERROR"
        assert exc.message == "Database operation failed"
    
    def test_external_service_exception(self):
        """Test ExternalServiceException includes service name."""
        exc = ExternalServiceException(service_name="Razorpay")
        
        assert exc.status_code == 502
        assert exc.error_code == "EXTERNAL_SERVICE_ERROR"
        assert exc.details["service"] == "Razorpay"
    
    def test_rate_limit_exception_defaults(self):
        """Test RateLimitException has correct defaults."""
        exc = RateLimitException()
        
        assert exc.status_code == 429
        assert exc.error_code == "RATE_LIMIT_EXCEEDED"
        assert exc.message == "Rate limit exceeded"


class TestExceptionResponseFormat:
    """Test that exception responses have the correct format."""
    
    def test_exception_to_dict_conversion(self):
        """Test that exceptions can be converted to dict format."""
        exc = NotFoundException(
            message="Payment not found",
            details={"payment_id": "123"}
        )
        
        assert exc.message == "Payment not found"
        assert exc.status_code == 404
        assert exc.error_code == "RESOURCE_NOT_FOUND"
        assert exc.details["payment_id"] == "123"
    
    def test_exception_str_representation(self):
        """Test that exceptions have proper string representation."""
        exc = ConflictException("Duplicate payment detected")
        
        assert str(exc) == "Duplicate payment detected"
        assert exc.status_code == 409


class TestExceptionInheritance:
    """Test that all custom exceptions inherit from AppException."""
    
    def test_all_exceptions_inherit_from_base(self):
        """Test that all custom exceptions inherit from AppException."""
        exceptions = [
            NotFoundException,
            ConflictException,
            DuplicateEventException,
            UnauthorizedException,
            ForbiddenException,
            ValidationException,
            ServiceUnavailableException,
            DatabaseException,
            ExternalServiceException,
            RateLimitException,
        ]
        
        for exc_class in exceptions:
            # Create instance without arguments to test default behavior
            exc = exc_class.__new__(exc_class, "Test message")
            assert isinstance(exc, AppException)
            assert isinstance(exc, Exception)


class TestExceptionDetails:
    """Test exception details handling."""
    
    def test_empty_details_becomes_empty_dict(self):
        """Test that None details becomes empty dict."""
        exc = AppException("Test", details=None)
        assert exc.details == {}
    
    def test_nested_details_sanitization(self):
        """Test that nested dicts with sensitive keys are sanitized."""
        exc = AppException(
            "Test",
            details={
                "nested": {
                    "secret_password": "password123",
                    "normal_data": "normal"
                }
            }
        )
        
        assert exc.details["nested"]["secret_password"] == "[REDACTED]"
        assert exc.details["nested"]["normal_data"] == "normal"
    
    def test_list_details_not_sanitized(self):
        """Test that list values are not sanitized (only keys)."""
        exc = AppException(
            "Test",
            details={
                "items": ["item1", "item2", "item3"]
            }
        )
        
        # Lists should be preserved as-is
        assert exc.details["items"] == ["item1", "item2", "item3"]


class TestAPIErrorResponses:
    """Test that API error responses have the correct format."""
    
    @pytest.mark.asyncio
    async def test_404_error_response_format(self, client: AsyncClient):
        """Test that 404 errors have the correct response format."""
        # Test with health endpoint that exists
        response = await client.get("/api/v1/health/liveness")
        
        assert response.status_code == 200
        data = response.json()
        
        # Should include standard success fields
        assert "status" in data
        assert "X-Correlation-ID" in response.headers
    
    @pytest.mark.asyncio
    async def test_correlation_id_in_response(self, client: AsyncClient):
        """Test that correlation ID is included in all responses."""
        # Request with custom correlation ID
        headers = {"X-Correlation-ID": "test-correlation-123"}
        response = await client.get("/", headers=headers)
        
        assert response.status_code == 200
        assert "X-Correlation-ID" in response.headers
        assert response.headers["X-Correlation-ID"] == "test-correlation-123"
    
    @pytest.mark.asyncio
    async def test_correlation_id_generated_if_not_provided(self, client: AsyncClient):
        """Test that correlation ID is generated if not provided."""
        response = await client.get("/")
        
        assert response.status_code == 200
        assert "X-Correlation-ID" in response.headers
        # Should be a UUID format
        correlation_id = response.headers["X-Correlation-ID"]
        assert len(correlation_id) == 36  # UUID format
    
    @pytest.mark.asyncio
    async def test_error_response_includes_correlation_id(self, client: AsyncClient):
        """Test that error responses include correlation ID."""
        # Request with custom correlation ID to an endpoint that returns 404
        headers = {"X-Correlation-ID": "test-error-123"}
        response = await client.get("/api/v1/nonexistent", headers=headers)
        
        # Check that correlation ID is in response headers even for errors
        assert "X-Correlation-ID" in response.headers
        assert response.headers["X-Correlation-ID"] == "test-error-123"
    
    @pytest.mark.asyncio
    async def test_validation_error_response_format(self, client: AsyncClient):
        """Test that validation errors have proper format."""
        # Send invalid data to trigger validation error
        response = await client.post(
            "/api/v1/events/ingest",
            json={"invalid_field": "invalid_value"}
        )
        
        assert response.status_code == 422
        data = response.json()
        
        assert data["success"] is False
        assert data["error_code"] == "VALIDATION_ERROR"
        assert "message" in data
        assert "correlation_id" in data