from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.exceptions import UnauthorizedException, NotFoundException
from app.core.security import verify_password, hash_password, create_access_token, decode_access_token
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import LoginRequest, LoginResponse, UserResponse, TokenData


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)

    async def authenticate_user(self, email: str, password: str) -> User:
        """
        Authenticate a user with email and password.
        Returns the user if authentication is successful.
        """
        user = await self.user_repo.get_by_email(email)
        
        if not user:
            raise UnauthorizedException(
                message="Invalid email or password",
                error_code="INVALID_CREDENTIALS"
            )
        
        if not user.is_active:
            raise UnauthorizedException(
                message="User account is inactive",
                error_code="INACTIVE_USER"
            )
        
        if not verify_password(password, user.hashed_password):
            raise UnauthorizedException(
                message="Invalid email or password",
                error_code="INVALID_CREDENTIALS"
            )
        
        return user

    async def login(self, login_data: LoginRequest) -> LoginResponse:
        """
        Authenticate user and return access token.
        """
        user = await self.authenticate_user(login_data.email, login_data.password)
        
        # Create JWT token
        token_data = {
            "user_id": str(user.id),
            "email": user.email,
            "role": user.role.value,
            "merchant_id": str(user.merchant_id)
        }
        
        access_token = create_access_token(token_data)
        
        # Calculate expiration time
        from app.core.config import settings
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        
        return LoginResponse(
            access_token=access_token,
            token_type="bearer",
            expires_at=expires_at,
            user=UserResponse.model_validate(user)
        )

    async def get_user_by_token(self, token: str) -> User:
        """
        Validate JWT token and return the associated user.
        """
        payload = decode_access_token(token)
        
        if not payload:
            raise UnauthorizedException(
                message="Invalid or expired token",
                error_code="INVALID_TOKEN"
            )
        
        user_id = payload.get("user_id")
        if not user_id:
            raise UnauthorizedException(
                message="Invalid token payload",
                error_code="INVALID_TOKEN"
            )
        
        user = await self.user_repo.get_by_id(user_id)
        
        if not user:
            raise UnauthorizedException(
                message="User not found",
                error_code="USER_NOT_FOUND"
            )
        
        if not user.is_active:
            raise UnauthorizedException(
                message="User account is inactive",
                error_code="INACTIVE_USER"
            )
        
        return user

    async def change_password(self, user: User, current_password: str, new_password: str) -> None:
        """
        Change user password after verifying current password.
        """
        if not verify_password(current_password, user.hashed_password):
            raise UnauthorizedException(
                message="Current password is incorrect",
                error_code="INVALID_PASSWORD"
            )
        
        user.hashed_password = hash_password(new_password)
        user.updated_at = datetime.now(timezone.utc)
        
        await self.user_repo.update(user, {"hashed_password": user.hashed_password, "updated_at": user.updated_at})