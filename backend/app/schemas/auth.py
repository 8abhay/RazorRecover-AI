from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID


class LoginRequest(BaseModel):
    """Request schema for user login."""
    email: EmailStr
    password: str = Field(..., min_length=8, description="User password")


class LoginResponse(BaseModel):
    """Response schema for successful login."""
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: "UserResponse"


class UserResponse(BaseModel):
    """Response schema for user information."""
    id: UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    merchant_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TokenData(BaseModel):
    """Schema for JWT token payload."""
    user_id: str
    email: str
    role: str
    merchant_id: str
    exp: Optional[int] = None


class PasswordChangeRequest(BaseModel):
    """Request schema for password change."""
    current_password: str = Field(..., min_length=8)
    new_password: str = Field(..., min_length=8, max_length=100)