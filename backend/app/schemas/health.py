from datetime import datetime
from typing import Dict, Literal, Optional
from pydantic import BaseModel, Field


class ComponentStatus(BaseModel):
    status: Literal["healthy", "degraded", "unhealthy"] = "healthy"
    latency_ms: float = Field(default=0.0, description="Ping latency in milliseconds", ge=0.0)
    details: str = Field(default="", description="Additional diagnostic context")
    error: Optional[str] = Field(default=None, description="Error message if component is unhealthy")


class HealthResponse(BaseModel):
    status: Literal["healthy", "degraded", "unhealthy"] = "healthy"
    version: str
    environment: str
    timestamp: datetime
    services: Dict[str, ComponentStatus]
    uptime_seconds: Optional[float] = Field(default=None, description="Application uptime in seconds")


class ReadinessResponse(BaseModel):
    ready: bool
    status: Literal["ready", "not_ready"] = "ready"
    checks: Dict[str, bool]
    timestamp: datetime
