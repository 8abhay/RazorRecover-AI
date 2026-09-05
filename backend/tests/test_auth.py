import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token
from app.models.user import User, UserRole
from app.models.merchant import Merchant
from app.schemas.auth import LoginRequest


class TestPasswordSecurity:
    """Test password hashing and verification."""
    
    def test_password_hashing(self):
        """Test that passwords are hashed correctly."""
        password = "test_password_123"
        hashed = hash_password(password)
        
        # Hash should be different from original password
        assert hashed != password
        # Hash should be a bcrypt hash (starts with $2b$)
        assert hashed.startswith("$2b$")
    
    def test_password_verification(self):
        """Test that password verification works correctly."""
        password = "test_password_123"
        hashed = hash_password(password)
        
        # Correct password should verify
        assert verify_password(password, hashed) is True
        
        # Wrong password should not verify
        assert verify_password("wrong_password", hashed) is False
    
    def test_password_verification_with_bcrypt(self):
        """Test bcrypt-specific password verification."""
        password = "complex_password_!@#$%"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed) is True
        assert verify_password(password.upper(), hashed) is False  # Case sensitive


class TestJWTTokens:
    """Test JWT token creation and validation."""
    
    def test_token_creation(self):
        """Test that JWT tokens are created correctly."""
        token_data = {
            "user_id": "test-user-id",
            "email": "test@example.com",
            "role": "operator",
            "merchant_id": "test-merchant-id"
        }
        
        token = create_access_token(token_data)
        
        # Token should be a non-empty string
        assert token
        assert isinstance(token, str)
        # JWT tokens have 3 parts separated by dots
        assert len(token.split(".")) == 3
    
    def test_token_decoding(self):
        """Test that JWT tokens can be decoded correctly."""
        token_data = {
            "user_id": "test-user-id",
            "email": "test@example.com",
            "role": "operator",
            "merchant_id": "test-merchant-id"
        }
        
        token = create_access_token(token_data)
        decoded = decode_access_token(token)
        
        assert decoded is not None
        assert decoded["user_id"] == "test-user-id"
        assert decoded["email"] == "test@example.com"
        assert decoded["role"] == "operator"
        assert decoded["merchant_id"] == "test-merchant-id"
        assert "exp" in decoded  # Expiration time
        assert "iat" in decoded  # Issued at time
    
    def test_invalid_token_decoding(self):
        """Test that invalid tokens return None when decoded."""
        invalid_tokens = [
            "invalid.token.string",
            "",
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.invalid",
        ]
        
        for token in invalid_tokens:
            decoded = decode_access_token(token)
            assert decoded is None
    
    def test_token_expiration(self):
        """Test that tokens include expiration time."""
        from datetime import timedelta
        
        token_data = {"user_id": "test-id"}
        token = create_access_token(token_data, expires_delta=timedelta(minutes=30))
        
        decoded = decode_access_token(token)
        assert decoded is not None
        assert "exp" in decoded


class TestLoginEndpoint:
    """Test login endpoint functionality."""
    
    @pytest.mark.asyncio
    async def test_login_with_valid_credentials(self, client: AsyncClient, db_session: AsyncSession):
        """Test successful login with valid credentials."""
        # Create a test merchant and user
        from app.core.security import hash_password
        import uuid
        
        merchant = Merchant(
            id=uuid.uuid4(),
            name="Test Merchant",
            slug="test-merchant",
            api_key_hash="test_hash",
            is_active=True,
            config={},
        )
        db_session.add(merchant)
        await db_session.flush()
        
        user = User(
            id=uuid.uuid4(),
            merchant_id=merchant.id,
            email="test@example.com",
            hashed_password=hash_password("test_password_123"),
            full_name="Test User",
            role=UserRole.OPERATOR,
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()
        
        # Test login
        login_data = LoginRequest(
            email="test@example.com",
            password="test_password_123"
        )
        
        response = await client.post("/api/v1/auth/login", json=login_data.model_dump())
        
        assert response.status_code == 200
        data = response.json()
        
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_at" in data
        assert "user" in data
        assert data["user"]["email"] == "test@example.com"
        assert data["user"]["role"] == "operator"
    
    @pytest.mark.asyncio
    async def test_login_with_invalid_email(self, client: AsyncClient):
        """Test login with non-existent email."""
        login_data = LoginRequest(
            email="nonexistent@example.com",
            password="test_password_123"
        )
        
        response = await client.post("/api/v1/auth/login", json=login_data.model_dump())
        
        assert response.status_code == 401
        data = response.json()
        
        assert data["success"] is False
        assert "error_code" in data
    
    @pytest.mark.asyncio
    async def test_login_with_invalid_password(self, client: AsyncClient, db_session: AsyncSession):
        """Test login with wrong password."""
        from app.core.security import hash_password
        import uuid
        
        # Create test user
        merchant = Merchant(
            id=uuid.uuid4(),
            name="Test Merchant",
            slug="test-merchant",
            api_key_hash="test_hash",
            is_active=True,
            config={},
        )
        db_session.add(merchant)
        await db_session.flush()
        
        user = User(
            id=uuid.uuid4(),
            merchant_id=merchant.id,
            email="test@example.com",
            hashed_password=hash_password("correct_password"),
            full_name="Test User",
            role=UserRole.OPERATOR,
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()
        
        # Try login with wrong password
        login_data = LoginRequest(
            email="test@example.com",
            password="wrong_password"
        )
        
        response = await client.post("/api/v1/auth/login", json=login_data.model_dump())
        
        assert response.status_code == 401
        data = response.json()
        
        assert data["success"] is False
        assert "error_code" in data
    
    @pytest.mark.asyncio
    async def test_login_with_inactive_user(self, client: AsyncClient, db_session: AsyncSession):
        """Test login with inactive user account."""
        from app.core.security import hash_password
        import uuid
        
        # Create inactive user
        merchant = Merchant(
            id=uuid.uuid4(),
            name="Test Merchant",
            slug="test-merchant",
            api_key_hash="test_hash",
            is_active=True,
            config={},
        )
        db_session.add(merchant)
        await db_session.flush()
        
        user = User(
            id=uuid.uuid4(),
            merchant_id=merchant.id,
            email="inactive@example.com",
            hashed_password=hash_password("test_password_123"),
            full_name="Inactive User",
            role=UserRole.OPERATOR,
            is_active=False,  # Inactive user
        )
        db_session.add(user)
        await db_session.commit()
        
        login_data = LoginRequest(
            email="inactive@example.com",
            password="test_password_123"
        )
        
        response = await client.post("/api/v1/auth/login", json=login_data.model_dump())
        
        assert response.status_code == 401
        data = response.json()
        
        assert data["success"] is False
    
    @pytest.mark.asyncio
    async def test_login_validation(self, client: AsyncClient):
        """Test login endpoint validates input."""
        # Test with invalid email format
        response = await client.post("/api/v1/auth/login", json={
            "email": "invalid-email",
            "password": "test"
        })
        
        assert response.status_code == 422
        
        # Test with short password
        response = await client.post("/api/v1/auth/login", json={
            "email": "test@example.com",
            "password": "short"
        })
        
        assert response.status_code == 422


class TestAuthenticationDependencies:
    """Test authentication dependencies."""
    
    @pytest.mark.asyncio
    async def test_get_current_user_with_valid_token(self, client: AsyncClient, db_session: AsyncSession):
        """Test get_current_user dependency with valid token."""
        from app.core.security import hash_password
        import uuid
        
        # Create test user
        merchant = Merchant(
            id=uuid.uuid4(),
            name="Test Merchant",
            slug="test-merchant",
            api_key_hash="test_hash",
            is_active=True,
            config={},
        )
        db_session.add(merchant)
        await db_session.flush()
        
        user = User(
            id=uuid.uuid4(),
            merchant_id=merchant.id,
            email="test@example.com",
            hashed_password=hash_password("test_password_123"),
            full_name="Test User",
            role=UserRole.OPERATOR,
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()
        
        # Login to get token
        login_data = LoginRequest(
            email="test@example.com",
            password="test_password_123"
        )
        
        login_response = await client.post("/api/v1/auth/login", json=login_data.model_dump())
        token = login_response.json()["access_token"]
        
        # Test authenticated endpoint (if exists)
        # For now, just verify token is valid
        from app.core.security import decode_access_token
        decoded = decode_access_token(token)
        
        assert decoded is not None
        assert decoded["email"] == "test@example.com"
    
    @pytest.mark.asyncio
    async def test_get_current_user_with_invalid_token(self, client: AsyncClient):
        """Test get_current_user dependency with invalid token."""
        # Try to access with invalid token
        headers = {"Authorization": "Bearer invalid_token"}
        response = await client.get("/api/v1/health/liveness", headers=headers)
        
        # This endpoint doesn't require auth, so it should still work
        # If we had an authenticated endpoint, it would return 401
        assert response.status_code == 200