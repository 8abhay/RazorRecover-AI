import os
import secrets
from functools import lru_cache
from typing import List, Literal, Union
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    # Application Environment
    ENVIRONMENT: Literal["development", "testing", "staging", "production"] = "development"
    DEBUG: bool = True
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    APP_NAME: str = "RazorRecover AI"
    APP_VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"

    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    ALLOWED_ORIGINS: Union[str, List[str]] = Field(
        default=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000", "http://127.0.0.1:5173"],
        description="CORS allowed origins for frontend access",
    )

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, (list, str)):
            return v  # type: ignore
        raise ValueError(v)

    # Database (PostgreSQL)
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://razorrecover:razorrecover_secure_dev_password@localhost:5432/razorrecover_db",
        description="Async PostgreSQL Connection URI",
    )
    SYNC_DATABASE_URL: str = Field(
        default="postgresql://razorrecover:razorrecover_secure_dev_password@localhost:5432/razorrecover_db",
        description="Sync PostgreSQL Connection URI for Alembic",
    )
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_ECHO: bool = False

    # Cache & Event Store (Redis)
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis Connection URI",
    )
    REDIS_MAX_CONNECTIONS: int = 20
    REDIS_PASSWORD: str = Field(default="", description="Redis password (optional)")

    # Security & Authentication
    SECRET_KEY: str = Field(
        default="dev_secret_key_change_in_production_minimum_32_characters",
        description="Secret key for signing and hashing (min 32 chars in production)",
        min_length=32,
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    ALGORITHM: str = "HS256"

    # Razorpay Gateway Configuration
    RAZORPAY_KEY_ID: str = Field(
        default="rzp_test_dev_placeholder",
        description="Razorpay API Key ID",
    )
    RAZORPAY_KEY_SECRET: str = Field(
        default="dev_placeholder_secret",
        description="Razorpay API Key Secret",
    )
    RAZORPAY_WEBHOOK_SECRET: str = Field(
        default="dev_webhook_secret",
        description="Razorpay Webhook Secret for signature verification",
    )

    # Agentic AI & Model Provider Configuration
    LLM_PROVIDER: Literal["gemini", "openai", "anthropic"] = "gemini"
    LLM_API_KEY: str = Field(
        default="dev_llm_api_key",
        description="API key for LLM provider",
    )
    LLM_MODEL_NAME: str = "gemini-2.5-pro"

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        """Validate that production secrets are properly set."""
        if self.ENVIRONMENT == "production":
            # In production, reject placeholder/dev values
            placeholder_values = [
                "dev_secret_key_change_in_production_minimum_32_characters",
                "rzp_test_dev_placeholder",
                "dev_placeholder_secret",
                "dev_webhook_secret",
                "dev_llm_api_key",
                "change_this_to_a_secure_64_character_hex_string_in_production",
                "placeholder_key_secret_do_not_hardcode",
                "placeholder_webhook_secret_do_not_hardcode",
                "placeholder_llm_api_key_do_not_hardcode",
            ]
            
            errors = []
            if self.SECRET_KEY in placeholder_values or len(self.SECRET_KEY) < 32:
                errors.append("SECRET_KEY must be set to a secure value (min 32 characters)")
            if self.RAZORPAY_KEY_ID in placeholder_values:
                errors.append("RAZORPAY_KEY_ID must be set to a real Razorpay key")
            if self.RAZORPAY_KEY_SECRET in placeholder_values:
                errors.append("RAZORPAY_KEY_SECRET must be set to a real Razorpay secret")
            if self.RAZORPAY_WEBHOOK_SECRET in placeholder_values:
                errors.append("RAZORPAY_WEBHOOK_SECRET must be set to a real webhook secret")
            if self.LLM_API_KEY in placeholder_values:
                errors.append("LLM_API_KEY must be set to a real API key")
            
            if errors:
                raise ValueError(
                    f"Production configuration validation failed:\n" + 
                    "\n".join(f"  - {error}" for error in errors) +
                    "\n\nPlease set proper production values in your environment variables or .env file."
                )
        
        return self

    def mask_secret(self, value: str, mask_char: str = "*", visible_chars: int = 4) -> str:
        """Mask a secret value for logging, showing only first few characters."""
        if not value or len(value) <= visible_chars:
            return mask_char * 8
        return value[:visible_chars] + mask_char * (len(value) - visible_chars)

    def get_safe_config(self) -> dict:
        """Return configuration with secrets masked for logging."""
        return {
            "environment": self.ENVIRONMENT,
            "debug": self.DEBUG,
            "log_level": self.LOG_LEVEL,
            "app_name": self.APP_NAME,
            "app_version": self.APP_VERSION,
            "host": self.HOST,
            "port": self.PORT,
            "database_url": self.mask_secret(self.DATABASE_URL),
            "redis_url": self.mask_secret(self.REDIS_URL),
            "secret_key": self.mask_secret(self.SECRET_KEY),
            "razorpay_key_id": self.mask_secret(self.RAZORPAY_KEY_ID),
            "razorpay_key_secret": self.mask_secret(self.RAZORPAY_KEY_SECRET),
            "razorpay_webhook_secret": self.mask_secret(self.RAZORPAY_WEBHOOK_SECRET),
            "llm_provider": self.LLM_PROVIDER,
            "llm_api_key": self.mask_secret(self.LLM_API_KEY),
            "llm_model_name": self.LLM_MODEL_NAME,
        }


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
