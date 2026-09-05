from enum import Enum
from typing import Set, Dict, List
from fastapi import Depends, HTTPException, status
from app.core.security import UserRole
from app.models.user import User


class Permission(str, Enum):
    """All available permissions in the system."""
    
    # Transaction permissions
    VIEW_TRANSACTIONS = "view_transactions"
    VIEW_TRANSACTION_DETAILS = "view_transaction_details"
    EXPORT_TRANSACTIONS = "export_transactions"
    
    # Recovery action permissions
    INITIATE_RECOVERY = "initiate_recovery"
    CANCEL_RECOVERY = "cancel_recovery"
    MANAGE_RECOVERY_RULES = "manage_recovery_rules"
    
    # AI decision permissions
    VIEW_AI_DECISIONS = "view_ai_decisions"
    OVERRIDE_AI_DECISIONS = "override_ai_decisions"
    CONFIGURE_AI_MODELS = "configure_ai_models"
    
    # Settings permissions
    VIEW_SETTINGS = "view_settings"
    MANAGE_SETTINGS = "manage_settings"
    MANAGE_WEBHOOKS = "manage_webhooks"
    
    # Audit log permissions
    VIEW_AUDIT_LOGS = "view_audit_logs"
    EXPORT_AUDIT_LOGS = "export_audit_logs"
    
    # User management permissions
    VIEW_USERS = "view_users"
    CREATE_USERS = "create_users"
    UPDATE_USERS = "update_users"
    DELETE_USERS = "delete_users"
    MANAGE_USER_ROLES = "manage_user_roles"
    
    # Merchant management permissions
    VIEW_MERCHANTS = "view_merchants"
    MANAGE_MERCHANTS = "manage_merchants"
    
    # Health monitoring permissions
    VIEW_HEALTH_STATUS = "view_health_status"
    VIEW_SYSTEM_METRICS = "view_system_metrics"


# Role-permission mappings
ROLE_PERMISSIONS: Dict[UserRole, Set[Permission]] = {
    UserRole.ADMIN: {
        # Admin has all permissions
        Permission.VIEW_TRANSACTIONS,
        Permission.VIEW_TRANSACTION_DETAILS,
        Permission.EXPORT_TRANSACTIONS,
        Permission.INITIATE_RECOVERY,
        Permission.CANCEL_RECOVERY,
        Permission.MANAGE_RECOVERY_RULES,
        Permission.VIEW_AI_DECISIONS,
        Permission.OVERRIDE_AI_DECISIONS,
        Permission.CONFIGURE_AI_MODELS,
        Permission.VIEW_SETTINGS,
        Permission.MANAGE_SETTINGS,
        Permission.MANAGE_WEBHOOKS,
        Permission.VIEW_AUDIT_LOGS,
        Permission.EXPORT_AUDIT_LOGS,
        Permission.VIEW_USERS,
        Permission.CREATE_USERS,
        Permission.UPDATE_USERS,
        Permission.DELETE_USERS,
        Permission.MANAGE_USER_ROLES,
        Permission.VIEW_MERCHANTS,
        Permission.MANAGE_MERCHANTS,
        Permission.VIEW_HEALTH_STATUS,
        Permission.VIEW_SYSTEM_METRICS,
    },
    
    UserRole.OPERATOR: {
        # Operator can perform recovery actions and view most data
        Permission.VIEW_TRANSACTIONS,
        Permission.VIEW_TRANSACTION_DETAILS,
        Permission.EXPORT_TRANSACTIONS,
        Permission.INITIATE_RECOVERY,
        Permission.CANCEL_RECOVERY,
        Permission.VIEW_AI_DECISIONS,
        Permission.OVERRIDE_AI_DECISIONS,
        Permission.VIEW_SETTINGS,
        Permission.VIEW_AUDIT_LOGS,
        Permission.VIEW_USERS,
        Permission.VIEW_MERCHANTS,
        Permission.VIEW_HEALTH_STATUS,
    },
    
    UserRole.VIEWER: {
        # Viewer can only view data, no actions
        Permission.VIEW_TRANSACTIONS,
        Permission.VIEW_TRANSACTION_DETAILS,
        Permission.VIEW_AI_DECISIONS,
        Permission.VIEW_SETTINGS,
        Permission.VIEW_AUDIT_LOGS,
        Permission.VIEW_USERS,
        Permission.VIEW_MERCHANTS,
        Permission.VIEW_HEALTH_STATUS,
    },
}


def get_role_permissions(role: UserRole) -> Set[Permission]:
    """Get all permissions for a given role."""
    return ROLE_PERMISSIONS.get(role, set())


def has_permission(user: User, permission: Permission) -> bool:
    """Check if a user has a specific permission."""
    if not user.is_active:
        return False
    
    user_permissions = get_role_permissions(user.role)
    return permission in user_permissions


def has_any_permission(user: User, permissions: List[Permission]) -> bool:
    """Check if a user has any of the specified permissions."""
    if not user.is_active:
        return False
    
    user_permissions = get_role_permissions(user.role)
    return any(permission in user_permissions for permission in permissions)


def has_all_permissions(user: User, permissions: List[Permission]) -> bool:
    """Check if a user has all of the specified permissions."""
    if not user.is_active:
        return False
    
    user_permissions = get_role_permissions(user.role)
    return all(permission in user_permissions for permission in permissions)


def require_permission(permission: Permission):
    """
    Dependency factory that requires a specific permission.
    Raises HTTPException if user lacks the permission.
    """
    def permission_dependency(user: User) -> User:
        if not has_permission(user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{permission.value}' required",
            )
        return user
    
    return permission_dependency


def require_any_permission(*permissions: Permission):
    """
    Dependency factory that requires any of the specified permissions.
    Raises HTTPException if user lacks all permissions.
    """
    def permission_dependency(user: User) -> User:
        if not has_any_permission(user, list(permissions)):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"One of the following permissions required: {[p.value for p in permissions]}",
            )
        return user
    
    return permission_dependency


def require_all_permissions(*permissions: Permission):
    """
    Dependency factory that requires all of the specified permissions.
    Raises HTTPException if user lacks any permission.
    """
    def permission_dependency(user: User) -> User:
        if not has_all_permissions(user, list(permissions)):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"All of the following permissions required: {[p.value for p in permissions]}",
            )
        return user
    
    return permission_dependency


def require_role(*roles: UserRole):
    """
    Dependency factory that requires a specific role.
    Raises HTTPException if user's role is not in the allowed roles.
    """
    def role_dependency(user: User) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"One of the following roles required: {[r.value for r in roles]}",
            )
        return user
    
    return role_dependency


def require_admin(user: User) -> User:
    """Dependency that requires admin role."""
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required",
        )
    return user


def require_operator_or_admin(user: User) -> User:
    """Dependency that requires operator or admin role."""
    if user.role not in [UserRole.OPERATOR, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operator or admin role required",
        )
    return user