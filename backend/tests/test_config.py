import os
import pytest
from app.core.config import Settings, get_settings


@pytest.fixture(autouse=True)
def clean_environment():
    """Clean environment variables before each test."""
    # Store original values
    original_env = os.environ.copy()
    
    # Clear relevant environment variables
    env_vars_to_clear = [
        "ENVIRONMENT", "DEBUG", "LOG_LEVEL", "SECRET_KEY",
        "RAZORPAY_KEY_ID", "RAZORPAY_KEY_SECRET", "RAZORPAY_WEBHOOK_SECRET",
        "LLM_API_KEY", "ALLOWED_ORIGINS"
    ]
    for var in env_vars_to_clear:
        if var in os.environ:
            del os.environ[var]
    
    yield
    
    # Restore original environment
    os.environ.clear()
    os.environ.update(original_env)


def test_development_config_with_defaults():
    """Test that development environment accepts default placeholder values."""
    os.environ["ENVIRONMENT"] = "development"
    settings = Settings()
    
    assert settings.ENVIRONMENT == "development"
    assert settings.DEBUG is True
    assert settings.SECRET_KEY == "dev_secret_key_change_in_production_minimum_32_characters"
    assert settings.RAZORPAY_KEY_ID == "rzp_test_dev_placeholder"
    
    # Test secret masking
    masked_key = settings.mask_secret(settings.SECRET_KEY)
    assert len(masked_key) == len(settings.SECRET_KEY)
    assert masked_key[:4] == settings.SECRET_KEY[:4]
    assert "*" in masked_key
    
    # Test safe config
    safe_config = settings.get_safe_config()
    assert "secret_key" in safe_config
    assert safe_config["secret_key"] != settings.SECRET_KEY
    assert "*" in safe_config["secret_key"]


def test_production_config_rejects_placeholders():
    """Test that production environment rejects placeholder values."""
    os.environ["ENVIRONMENT"] = "production"
    os.environ["SECRET_KEY"] = "dev_secret_key_change_in_production_minimum_32_characters"
    
    with pytest.raises(ValueError) as exc_info:
        Settings()
    
    assert "Production configuration validation failed" in str(exc_info.value)
    assert "SECRET_KEY" in str(exc_info.value)


def test_production_config_accepts_real_secrets():
    """Test that production environment accepts real secret values."""
    os.environ["ENVIRONMENT"] = "production"
    os.environ["SECRET_KEY"] = "a" * 32  # Valid 32-character secret
    os.environ["RAZORPAY_KEY_ID"] = "rzp_live_real_key_id"
    os.environ["RAZORPAY_KEY_SECRET"] = "real_secret_key"
    os.environ["RAZORPAY_WEBHOOK_SECRET"] = "real_webhook_secret"
    os.environ["LLM_API_KEY"] = "real_llm_api_key"
    
    settings = Settings()
    
    assert settings.ENVIRONMENT == "production"
    assert settings.SECRET_KEY == "a" * 32
    assert settings.RAZORPAY_KEY_ID == "rzp_live_real_key_id"


def test_environment_validation():
    """Test that only valid environment values are accepted."""
    valid_environments = ["development", "testing", "staging"]
    
    for env in valid_environments:
        os.environ["ENVIRONMENT"] = env
        settings = Settings()
        assert settings.ENVIRONMENT == env
    
    # Test production separately with real secrets
    os.environ["ENVIRONMENT"] = "production"
    os.environ["SECRET_KEY"] = "a" * 32
    os.environ["RAZORPAY_KEY_ID"] = "rzp_live_real_key_id"
    os.environ["RAZORPAY_KEY_SECRET"] = "real_secret_key"
    os.environ["RAZORPAY_WEBHOOK_SECRET"] = "real_webhook_secret"
    os.environ["LLM_API_KEY"] = "real_llm_api_key"
    
    settings = Settings()
    assert settings.ENVIRONMENT == "production"


def test_invalid_environment_rejected():
    """Test that invalid environment values are rejected by Pydantic."""
    os.environ["ENVIRONMENT"] = "invalid_env"
    
    # Pydantic will raise ValidationError for invalid literal values
    with pytest.raises(Exception):  # Pydantic ValidationError
        Settings()


def test_secret_masking_short_values():
    """Test secret masking with short values."""
    os.environ["ENVIRONMENT"] = "development"
    settings = Settings()
    
    # Very short value
    short_value = "abc"
    masked = settings.mask_secret(short_value)
    assert masked == "********"
    
    # Empty value
    empty_value = ""
    masked = settings.mask_secret(empty_value)
    assert masked == "********"


def test_cached_settings():
    """Test that settings are cached properly."""
    os.environ["ENVIRONMENT"] = "development"
    settings1 = get_settings()
    settings2 = get_settings()
    
    # Should return the same cached instance
    assert settings1 is settings2


def test_log_level_validation():
    """Test that only valid log levels are accepted."""
    valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    
    for level in valid_levels:
        os.environ["LOG_LEVEL"] = level
        settings = Settings()
        assert settings.LOG_LEVEL == level


def test_cors_origins_parsing():
    """Test CORS origins parsing from comma-separated string."""
    os.environ["ENVIRONMENT"] = "development"
    os.environ["ALLOWED_ORIGINS"] = "http://example.com,https://example.com"
    settings = Settings()
    
    assert "http://example.com" in settings.ALLOWED_ORIGINS
    assert "https://example.com" in settings.ALLOWED_ORIGINS


def test_cors_origins_default():
    """Test CORS origins use default when not set."""
    os.environ["ENVIRONMENT"] = "development"
    # ALLOWED_ORIGINS not set, should use default
    settings = Settings()
    
    # Should use default list
    assert "http://localhost:3000" in settings.ALLOWED_ORIGINS
    assert "http://localhost:5173" in settings.ALLOWED_ORIGINS