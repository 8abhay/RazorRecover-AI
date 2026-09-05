from fastapi import APIRouter, Depends, status
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, get_current_user
from app.core.authorization import (
    Permission,
    require_permission,
    require_admin,
    require_operator_or_admin,
)
from app.models.user import User
from app.schemas.auth import UserResponse

router = APIRouter()


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """
    Get current user information.
    All authenticated users can access this endpoint.
    """
    return UserResponse.model_validate(current_user)


@router.get("", response_model=List[UserResponse], status_code=status.HTTP_200_OK)
async def list_users(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[UserResponse]:
    """
    List all users for the current merchant.
    Requires VIEW_USERS permission.
    """
    from app.core.authorization import has_permission
    
    if not has_permission(current_user, Permission.VIEW_USERS):
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="VIEW_USERS permission required"
        )
    
    from app.repositories.user_repo import UserRepository
    user_repo = UserRepository(db)
    
    users = await user_repo.get_by_merchant_id(str(current_user.merchant_id))
    return [UserResponse.model_validate(user) for user in users]


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """
    Create a new user.
    Requires CREATE_USERS permission (Admin only).
    """
    from app.core.authorization import has_permission
    
    if not has_permission(current_user, Permission.CREATE_USERS):
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CREATE_USERS permission required"
        )
    
    # This would be implemented with actual user creation logic
    raise NotImplementedError("User creation not yet implemented")


@router.put("/{user_id}", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def update_user(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """
    Update user information.
    Requires UPDATE_USERS permission (Admin only).
    """
    from app.core.authorization import has_permission
    
    if not has_permission(current_user, Permission.UPDATE_USERS):
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="UPDATE_USERS permission required"
        )
    
    # This would be implemented with actual user update logic
    raise NotImplementedError("User update not yet implemented")


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a user.
    Requires DELETE_USERS permission (Admin only).
    """
    from app.core.authorization import has_permission
    
    if not has_permission(current_user, Permission.DELETE_USERS):
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="DELETE_USERS permission required"
        )
    
    # This would be implemented with actual user deletion logic
    raise NotImplementedError("User deletion not yet implemented")