import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_root_endpoint(client: AsyncClient):
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["app"] == "RazorRecover AI"
    assert data["version"] == "0.1.0"
    assert data["api_v1"] == "/api/v1"


@pytest.mark.asyncio
async def test_healthz_endpoint(client: AsyncClient):
    response = await client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_liveness_endpoint(client: AsyncClient):
    response = await client.get("/api/v1/health/liveness")
    assert response.status_code == 200
    assert response.json() == {"status": "live"}


@pytest.mark.asyncio
async def test_full_health_endpoint(client: AsyncClient):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    
    # Check top-level fields
    assert "status" in data
    assert "version" in data
    assert "environment" in data
    assert "timestamp" in data
    assert "services" in data
    assert "uptime_seconds" in data
    
    # Check service components
    assert "database" in data["services"]
    assert "redis" in data["services"]
    
    # Check database component structure
    db = data["services"]["database"]
    assert "status" in db
    assert "latency_ms" in db
    assert "details" in db
    assert db["latency_ms"] >= 0
    
    # Check redis component structure
    redis = data["services"]["redis"]
    assert "status" in redis
    assert "latency_ms" in redis
    assert "details" in redis
    assert redis["latency_ms"] >= 0


@pytest.mark.asyncio
async def test_readiness_endpoint_when_ready(client: AsyncClient):
    """Test readiness endpoint when all dependencies are available."""
    response = await client.get("/api/v1/health/ready")
    
    # In test environment, dependencies might not be available
    # Check the response based on status code
    if response.status_code == 200:
        data = response.json()
        
        # Check response structure when healthy
        assert "ready" in data
        assert "status" in data
        assert "checks" in data
        assert "timestamp" in data
        
        # When dependencies are available, should be ready
        assert data["ready"] is True
        assert data["status"] == "ready"
        
        # Check individual checks
        assert "database" in data["checks"]
        assert "redis" in data["checks"]
        assert "api" in data["checks"]
        
        # All checks should pass when system is ready
        assert data["checks"]["database"] is True
        assert data["checks"]["redis"] is True
        assert data["checks"]["api"] is True
    elif response.status_code == 503:
        # When dependencies are not available, should return error detail
        data = response.json()
        assert "detail" in data
        assert "not ready" in data["detail"].lower()
    else:
        pytest.fail(f"Unexpected status code: {response.status_code}")


@pytest.mark.asyncio
async def test_health_endpoint_error_fields(client: AsyncClient):
    """Test that health endpoint includes error field when components are unhealthy."""
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    
    # Check that error field exists in component schema
    db = data["services"]["database"]
    assert "error" in db or db["status"] == "healthy"
    
    redis = data["services"]["redis"]
    assert "error" in redis or redis["status"] == "healthy"


@pytest.mark.asyncio
async def test_health_endpoint_status_values(client: AsyncClient):
    """Test that health endpoint returns valid status values."""
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    
    # Valid status values
    valid_statuses = ["healthy", "degraded", "unhealthy"]
    assert data["status"] in valid_statuses
    
    # Component statuses should also be valid
    for component_name, component_data in data["services"].items():
        assert component_data["status"] in valid_statuses
