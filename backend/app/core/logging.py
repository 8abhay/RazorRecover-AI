import logging
import sys
from contextvars import ContextVar
from typing import Any, Dict
from app.core.config import settings

# Context variable for correlation ID
correlation_id_context: ContextVar[str] = ContextVar("correlation_id", default="")


class SecretFilter(logging.Filter):
    """
    Filter to prevent secrets from appearing in log messages.
    Masks common secret patterns and environment variable references.
    """
    
    SECRET_PATTERNS = [
        'SECRET_KEY',
        'API_KEY',
        'PASSWORD',
        'TOKEN',
        'SECRET',
        'WEBHOOK_SECRET',
        'KEY_SECRET',
    ]
    
    def filter(self, record: logging.LogRecord) -> bool:
        if record.msg:
            msg_str = str(record.msg)
            for pattern in self.SECRET_PATTERNS:
                if pattern in msg_str.upper():
                    # Replace the entire message with a safe placeholder
                    record.msg = "[REDACTED: Contains potential secret]"
                    break
        
        # Also filter args
        if record.args:
            safe_args = []
            for arg in record.args:
                arg_str = str(arg)
                is_secret = any(pattern in arg_str.upper() for pattern in self.SECRET_PATTERNS)
                safe_args.append("[REDACTED]" if is_secret else arg)
            record.args = tuple(safe_args)
        
        return True


class StructuredFormatter(logging.Formatter):
    """
    Standard structured log formatter for development and production environments.
    Never includes sensitive configuration values.
    """

    def format(self, record: logging.LogRecord) -> str:
        log_data: Dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "name": record.name,
            "message": record.getMessage(),
            "environment": settings.ENVIRONMENT,
        }

        # Add correlation ID if available
        correlation_id = correlation_id_context.get()
        if correlation_id:
            log_data["correlation_id"] = correlation_id

        # Add request_id if set by older code
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id

        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add function name for better debugging
        if hasattr(record, "funcName"):
            log_data["function"] = record.funcName

        if settings.ENVIRONMENT == "production":
            import json
            return json.dumps(log_data)
        else:
            msg = f"[{log_data['timestamp']}] [{log_data['level']}] [{log_data['name']}]"
            if correlation_id:
                msg += f" [{correlation_id[:8]}]"
            msg += f" [{log_data['environment']}] {log_data['message']}"
            
            if "function" in log_data:
                msg += f" ({log_data['function']})"
            
            if "exception" in log_data:
                msg += f"\n{log_data['exception']}"
            return msg


def setup_logging() -> None:
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Clear existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Add secret filter to root logger
    secret_filter = SecretFilter()
    root_logger.addFilter(secret_filter)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(StructuredFormatter(datefmt="%Y-%m-%d %H:%M:%S"))
    root_logger.addHandler(console_handler)

    # Adjust external noisy loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(log_level)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def set_correlation_id(correlation_id: str) -> None:
    """Set correlation ID in context for the current request."""
    correlation_id_context.set(correlation_id)
