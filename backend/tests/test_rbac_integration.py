import pytest
import uuid
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import hash_password, create_access_token
from app.core.authorization import Permission
from app.models.user import User, UserRole
from app.models.merchant import Merchant
from app.schemas.auth import LoginRequest


class TestRBACIntegration:
    """Test role-based access control integration with API endpoints."""
    
    @pytest.mark.asyncio
    async def test_unauthenticated_access_denied(self, client: AsyncClient):
        """Test that unauthenticated access is denied."""
        # Try to access user list without authentication
        response = await client.get("/api/v1/users")
        
        # Should return 401 Unauthorized
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_current_user_endpoint_requires_auth(self, client: AsyncClient):
        """Test that /me endpoint requires authentication."""
        # Try to access /me without authentication
        response = await client.get("/api/v1/users/me")
        
        # Should return 401 Unauthorized
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_health_endpoint_no_auth_required(self, client: AsyncClient):
        """Test that health endpoints don't require authentication."""
        # Health endpoints should be accessible without auth
        response = await client.get("/api/v1/health/liveness")
        
        # Should return 200 OK
        assert response.status_code == 200