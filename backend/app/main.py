from contextlib import asynccontextmanager
from typing import AsyncGenerator
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api.v1.router import api_v1_router
from app.core.config import settings
from app.core.exceptions import AppException
from app.core.logging import get_logger, setup_logging
from app.core.middleware import CorrelationIDMiddleware, RequestLoggingMiddleware
from app.core.redis import redis_manager

setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION} ({settings.ENVIRONMENT})")
    logger.debug(f"Configuration: {settings.get_safe_config()}")
    await redis_manager.connect()
    yield
    logger.info("Shutting down RazorRecover AI Backend")
    await redis_manager.disconnect()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Autonomous, explainable, and risk-aware revenue recovery engine for merchants.",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
)

# Middleware
app.add_middleware(
    CorrelationIDMiddleware,
)
app.add_middleware(
    RequestLoggingMiddleware,
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_correlation_id(request: Request) -> str:
    """Extract correlation ID from request state."""
    return getattr(request.state, "correlation_id", "unknown")


# Global Exception Handlers
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    correlation_id = get_correlation_id(request)
    
    logger.warning(
        f"AppException: [{exc.error_code}] {exc.message}",
        extra={
            "request_id": correlation_id,
            "error_code": exc.error_code,
            "status_code": exc.status_code,
        }
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error_code": exc.error_code,
            "message": exc.message,
            "details": exc.details if settings.DEBUG else None,
            "correlation_id": correlation_id,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    correlation_id = get_correlation_id(request)
    
    logger.warning(
        f"Validation error on {request.url.path}",
        extra={
            "request_id": correlation_id,
            "path": request.url.path,
        }
    )
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "error_code": "VALIDATION_ERROR",
            "message": "Invalid request payload or query parameters",
            "details": {"errors": exc.errors()} if settings.DEBUG else None,
            "correlation_id": correlation_id,
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    correlation_id = get_correlation_id(request)
    
    # Log without exposing potentially sensitive exception details
    logger.error(
        f"Unhandled server error on {request.url.path}",
        extra={
            "request_id": correlation_id,
            "path": request.url.path,
        },
        exc_info=True
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error_code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected server error occurred",
            "correlation_id": correlation_id,
        },
    )


# Root Health & Meta
@app.get("/", tags=["Root"])
async def root() -> dict:
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "docs": "/docs" if settings.DEBUG else "Disabled in production",
        "api_v1": settings.API_V1_PREFIX,
    }


@app.get("/healthz", tags=["Root"])
async def healthz() -> dict:
    return {"status": "ok"}


# Include API v1 Router
app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)

# Also mount simulation router at root to support POST /simulate/batch directly
from app.api.v1.endpoints import simulation
app.include_router(simulation.router)
