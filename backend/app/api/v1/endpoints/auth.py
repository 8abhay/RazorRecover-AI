from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db
from app.schemas.auth import LoginRequest, LoginResponse
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/login", response_model=LoginResponse, status_code=status.HTTP_200_OK)
async def login(
    login_data: LoginRequest,
    session: AsyncSession = Depends(get_db),
) -> LoginResponse:
    """
    Authenticate user with email and password.
    Returns JWT access token and user information.
    """
    auth_service = AuthService(session)
    return await auth_service.login(login_data)