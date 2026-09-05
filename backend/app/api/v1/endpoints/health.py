from fastapi import APIRouter, HTTPException, status
from app.schemas.health import HealthResponse, ReadinessResponse
from app.services.health_service import HealthService

router = APIRouter(prefix="/health", tags=["Health & System Telemetry"])


@router.get(
    "",
    response_model=HealthResponse,
    summary="Comprehensive System Health Check",
    description="Returns detailed health metrics for application runtime, PostgreSQL, and Redis.",
)
async def check_full_health() -> HealthResponse:
    """
    GET /api/v1/health
    
    Returns comprehensive health status including:
    - Overall system health (healthy/degraded/unhealthy)
    - Individual component status (database, redis)
    - Latency measurements for each component
    - Application uptime
    - Version and environment information
    
    HTTP 200: Always returns (health check is for monitoring, not blocking)
    """
    return await HealthService.get_system_health()


@router.get(
    "/liveness",
    status_code=status.HTTP_200_OK,
    summary="Kubernetes / Docker Liveness Probe",
    description="Simple liveness check - returns 200 if the API process is running.",
)
async def liveness_probe() -> dict:
    """
    GET /api/v1/health/liveness
    
    Simple liveness probe for Kubernetes/Docker.
    Returns 200 if the API process is running and can respond.
    This endpoint should never block or fail if the process is alive.
    """
    return {"status": "live"}


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Kubernetes / Docker Readiness Probe",
    description="Checks if the application is ready to handle traffic by verifying critical dependencies.",
)
async def readiness_probe() -> ReadinessResponse:
    """
    GET /api/v1/health/ready
    
    Checks if the application is ready to handle traffic.
    Verifies critical dependencies:
    - Database connectivity (required)
    - Redis connectivity (required for idempotency)
    - API availability (implicit)
    
    HTTP 200: System is ready to handle traffic
    HTTP 503: System is not ready (dependencies unavailable)
    """
    readiness = await HealthService.get_readiness()
    
    if not readiness.ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="System not ready: one or more critical dependencies are unavailable"
        )
    
    return readiness
