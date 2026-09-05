import time
from datetime import datetime, timezone
from typing import Callable, Optional
from app.core.config import settings
from app.core.database import check_db_health
from app.core.redis import redis_manager
from app.schemas.health import ComponentStatus, HealthResponse, ReadinessResponse


# Track application start time for uptime calculation
_app_start_time = time.time()


class HealthService:
    @staticmethod
    def get_uptime() -> float:
        """Return application uptime in seconds."""
        return time.time() - _app_start_time

    @staticmethod
    async def get_system_health(
        db_check: Optional[Callable[[], bool]] = None,
        redis_check: Optional[Callable[[], bool]] = None,
    ) -> HealthResponse:
        overall_healthy = True
        services = {}

        # 1. Check PostgreSQL Database
        t0 = time.perf_counter()
        db_healthy = await (db_check() if db_check else check_db_health())
        db_latency = (time.perf_counter() - t0) * 1000.0

        if db_healthy:
            services["database"] = ComponentStatus(
                status="healthy",
                latency_ms=round(db_latency, 2),
                details="PostgreSQL connection pool operational",
            )
        else:
            services["database"] = ComponentStatus(
                status="unhealthy",
                latency_ms=round(db_latency, 2),
                details="PostgreSQL ping query failed",
                error="Database connection failed",
            )
            overall_healthy = False

        # 2. Check Redis Cache
        t0 = time.perf_counter()
        redis_healthy = await (redis_check() if redis_check else redis_manager.check_health())
        redis_latency = (time.perf_counter() - t0) * 1000.0

        if redis_healthy:
            services["redis"] = ComponentStatus(
                status="healthy",
                latency_ms=round(redis_latency, 2),
                details="Redis client ping successful",
            )
        else:
            services["redis"] = ComponentStatus(
                status="degraded",
                latency_ms=round(redis_latency, 2),
                details="Redis ping failed or offline (degraded caching/locking)",
                error="Redis connection failed",
            )
            # Redis is degraded but not critical for basic operations
            # overall_healthy remains True if database is healthy

        return HealthResponse(
            status="healthy" if overall_healthy else "unhealthy",
            version=settings.APP_VERSION,
            environment=settings.ENVIRONMENT,
            timestamp=datetime.now(timezone.utc),
            services=services,
            uptime_seconds=round(HealthService.get_uptime(), 2),
        )

    @staticmethod
    async def get_readiness(
        db_check: Optional[Callable[[], bool]] = None,
        redis_check: Optional[Callable[[], bool]] = None,
    ) -> ReadinessResponse:
        """
        Check if the application is ready to handle traffic.
        readiness requires both database and Redis to be available.
        """
        checks = {}

        # Database is critical for readiness
        db_healthy = await (db_check() if db_check else check_db_health())
        checks["database"] = db_healthy

        # Redis is critical for idempotency and caching
        redis_healthy = await (redis_check() if redis_check else redis_manager.check_health())
        checks["redis"] = redis_healthy

        # API itself is always available if this endpoint is reachable
        checks["api"] = True

        # System is ready only if all critical checks pass
        is_ready = all(checks.values())

        return ReadinessResponse(
            ready=is_ready,
            status="ready" if is_ready else "not_ready",
            checks=checks,
            timestamp=datetime.now(timezone.utc),
        )
