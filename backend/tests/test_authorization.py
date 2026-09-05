import pytest
import uuid
from app.core.authorization import (
    Permission,
    get_role_permissions,
    has_permission,
    has_any_permission,
    has_all_permissions,
    require_permission,
    require_any_permission,
    require_all_permissions,
    require_role,
    require_admin,
    require_operator_or_admin,
)
from app.core.security import UserRole
from app.models.user import User


class TestPermissionEnum:
    """Test Permission enum values."""
    
    def test_permission_values(self):
        """Test that all expected permissions exist."""
        # Transaction permissions
        assert Permission.VIEW_TRANSACTIONS.value == "view_transactions"
        assert Permission.VIEW_TRANSACTION_DETAILS.value == "view_transaction_details"
        assert Permission.EXPORT_TRANSACTIONS.value == "export_transactions"
        
        # Recovery action permissions
        assert Permission.INITIATE_RECOVERY.value == "initiate_recovery"
        assert Permission.CANCEL_RECOVERY.value == "cancel_recovery"
        assert Permission.MANAGE_RECOVERY_RULES.value == "manage_recovery_rules"
        
        # AI decision permissions
        assert Permission.VIEW_AI_DECISIONS.value == "view_ai_decisions"
        assert Permission.OVERRIDE_AI_DECISIONS.value == "override_ai_decisions"
        assert Permission.CONFIGURE_AI_MODELS.value == "configure_ai_models"
        
        # Settings permissions
        assert Permission.VIEW_SETTINGS.value == "view_settings"
        assert Permission.MANAGE_SETTINGS.value == "manage_settings"
        assert Permission.MANAGE_WEBHOOKS.value == "manage_webhooks"
        
        # Audit log permissions
        assert Permission.VIEW_AUDIT_LOGS.value == "view_audit_logs"
        assert Permission.EXPORT_AUDIT_LOGS.value == "export_audit_logs"
        
        # User management permissions
        assert Permission.VIEW_USERS.value == "view_users"
        assert Permission.CREATE_USERS.value == "create_users"
        assert Permission.UPDATE_USERS.value == "update_users"
        assert Permission.DELETE_USERS.value == "delete_users"
        assert Permission.MANAGE_USER_ROLES.value == "manage_user_roles"


class TestRolePermissions:
    """Test role-permission mappings."""
    
    def test_admin_has_all_permissions(self):
        """Test that admin role has all permissions."""
        admin_permissions = get_role_permissions(UserRole.ADMIN)
        
        # Admin should have all permissions
        all_permissions = set(Permission)
        assert admin_permissions == all_permissions
    
    def test_operator_permissions(self):
        """Test that operator role has expected permissions."""
        operator_permissions = get_role_permissions(UserRole.OPERATOR)
        
        # Operator should have view and action permissions but not management
        assert Permission.VIEW_TRANSACTIONS in operator_permissions
        assert Permission.INITIATE_RECOVERY in operator_permissions
        assert Permission.OVERRIDE_AI_DECISIONS in operator_permissions
        assert Permission.VIEW_USERS in operator_permissions
        
        # Operator should NOT have user management permissions
        assert Permission.CREATE_USERS not in operator_permissions
        assert Permission.DELETE_USERS not in operator_permissions
        assert Permission.MANAGE_USER_ROLES not in operator_permissions
        
        # Operator should NOT have advanced settings management
        assert Permission.MANAGE_SETTINGS not in operator_permissions
        assert Permission.MANAGE_WEBHOOKS not in operator_permissions
    
    def test_viewer_permissions(self):
        """Test that viewer role has only view permissions."""
        viewer_permissions = get_role_permissions(UserRole.VIEWER)
        
        # Viewer should have view permissions
        assert Permission.VIEW_TRANSACTIONS in viewer_permissions
        assert Permission.VIEW_TRANSACTION_DETAILS in viewer_permissions
        assert Permission.VIEW_AI_DECISIONS in viewer_permissions
        assert Permission.VIEW_SETTINGS in viewer_permissions
        assert Permission.VIEW_AUDIT_LOGS in viewer_permissions
        assert Permission.VIEW_USERS in viewer_permissions
        
        # Viewer should NOT have any action permissions
        assert Permission.INITIATE_RECOVERY not in viewer_permissions
        assert Permission.CANCEL_RECOVERY not in viewer_permissions
        assert Permission.OVERRIDE_AI_DECISIONS not in viewer_permissions
        assert Permission.EXPORT_TRANSACTIONS not in viewer_permissions
        assert Permission.EXPORT_AUDIT_LOGS not in viewer_permissions
        
        # Viewer should NOT have management permissions
        assert Permission.MANAGE_RECOVERY_RULES not in viewer_permissions
        assert Permission.CONFIGURE_AI_MODELS not in viewer_permissions
        assert Permission.MANAGE_SETTINGS not in viewer_permissions
        assert Permission.CREATE_USERS not in viewer_permissions


class TestPermissionChecks:
    """Test permission checking functions."""
    
    def create_test_user(self, role: UserRole, is_active: bool = True) -> User:
        """Helper to create test user objects."""
        return User(
            id=uuid.uuid4(),
            merchant_id=uuid.uuid4(),
            email="test@example.com",
            hashed_password="hashed",
            full_name="Test User",
            role=role,
            is_active=is_active,
        )
    
    def test_has_permission_admin(self):
        """Test that admin has all permissions."""
        admin = self.create_test_user(UserRole.ADMIN)
        
        assert has_permission(admin, Permission.VIEW_TRANSACTIONS)
        assert has_permission(admin, Permission.INITIATE_RECOVERY)
        assert has_permission(admin, Permission.CREATE_USERS)
        assert has_permission(admin, Permission.CONFIGURE_AI_MODELS)
    
    def test_has_permission_operator(self):
        """Test that operator has expected permissions."""
        operator = self.create_test_user(UserRole.OPERATOR)
        
        assert has_permission(operator, Permission.VIEW_TRANSACTIONS)
        assert has_permission(operator, Permission.INITIATE_RECOVERY)
        assert has_permission(operator, Permission.OVERRIDE_AI_DECISIONS)
        
        assert not has_permission(operator, Permission.CREATE_USERS)
        assert not has_permission(operator, Permission.MANAGE_SETTINGS)
    
    def test_has_permission_viewer(self):
        """Test that viewer has only view permissions."""
        viewer = self.create_test_user(UserRole.VIEWER)
        
        assert has_permission(viewer, Permission.VIEW_TRANSACTIONS)
        assert has_permission(viewer, Permission.VIEW_AI_DECISIONS)
        
        assert not has_permission(viewer, Permission.INITIATE_RECOVERY)
        assert not has_permission(viewer, Permission.OVERRIDE_AI_DECISIONS)
        assert not has_permission(viewer, Permission.EXPORT_TRANSACTIONS)
    
    def test_has_permission_inactive_user(self):
        """Test that inactive users have no permissions."""
        inactive_admin = self.create_test_user(UserRole.ADMIN, is_active=False)
        
        assert not has_permission(inactive_admin, Permission.VIEW_TRANSACTIONS)
        assert not has_permission(inactive_admin, Permission.CREATE_USERS)
    
    def test_has_any_permission(self):
        """Test has_any_permission function."""
        operator = self.create_test_user(UserRole.OPERATOR)
        
        # Should have at least one of these
        assert has_any_permission(operator, [
            Permission.VIEW_TRANSACTIONS,
            Permission.CREATE_USERS
        ])
        
        # Should not have any of these
        assert not has_any_permission(operator, [
            Permission.CREATE_USERS,
            Permission.DELETE_USERS
        ])
    
    def test_has_all_permissions(self):
        """Test has_all_permissions function."""
        operator = self.create_test_user(UserRole.OPERATOR)
        
        # Should have all of these
        assert has_all_permissions(operator, [
            Permission.VIEW_TRANSACTIONS,
            Permission.VIEW_TRANSACTION_DETAILS
        ])
        
        # Should not have all of these
        assert not has_all_permissions(operator, [
            Permission.VIEW_TRANSACTIONS,
            Permission.CREATE_USERS
        ])


class TestAuthorizationDependencies:
    """Test authorization dependency functions."""
    
    def create_test_user(self, role: UserRole, is_active: bool = True) -> User:
        """Helper to create test user objects."""
        return User(
            id=uuid.uuid4(),
            merchant_id=uuid.uuid4(),
            email="test@example.com",
            hashed_password="hashed",
            full_name="Test User",
            role=role,
            is_active=is_active,
        )
    
    def test_require_permission_granted(self):
        """Test that require_permission grants access when user has permission."""
        operator = self.create_test_user(UserRole.OPERATOR)
        
        # This should not raise an exception
        dependency = require_permission(Permission.VIEW_TRANSACTIONS)
        result = dependency(operator)
        assert result == operator
    
    def test_require_permission_denied(self):
        """Test that require_permission denies access when user lacks permission."""
        viewer = self.create_test_user(UserRole.VIEWER)
        
        # This should raise HTTPException
        dependency = require_permission(Permission.INITIATE_RECOVERY)
        with pytest.raises(Exception) as exc_info:
            dependency(viewer)
        
        assert exc_info.value.status_code == 403
    
    def test_require_any_permission_granted(self):
        """Test that require_any_permission grants access when user has any permission."""
        operator = self.create_test_user(UserRole.OPERATOR)
        
        # Operator has VIEW_TRANSACTIONS but not CREATE_USERS
        dependency = require_any_permission(
            Permission.VIEW_TRANSACTIONS,
            Permission.CREATE_USERS
        )
        result = dependency(operator)
        assert result == operator
    
    def test_require_any_permission_denied(self):
        """Test that require_any_permission denies access when user lacks all permissions."""
        viewer = self.create_test_user(UserRole.VIEWER)
        
        # Viewer has neither of these
        dependency = require_any_permission(
            Permission.INITIATE_RECOVERY,
            Permission.CREATE_USERS
        )
        with pytest.raises(Exception) as exc_info:
            dependency(viewer)
        
        assert exc_info.value.status_code == 403
    
    def test_require_all_permissions_granted(self):
        """Test that require_all_permissions grants access when user has all permissions."""
        operator = self.create_test_user(UserRole.OPERATOR)
        
        # Operator has both of these
        dependency = require_all_permissions(
            Permission.VIEW_TRANSACTIONS,
            Permission.VIEW_TRANSACTION_DETAILS
        )
        result = dependency(operator)
        assert result == operator
    
    def test_require_all_permissions_denied(self):
        """Test that require_all_permissions denies access when user lacks any permission."""
        operator = self.create_test_user(UserRole.OPERATOR)
        
        # Operator lacks CREATE_USERS
        dependency = require_all_permissions(
            Permission.VIEW_TRANSACTIONS,
            Permission.CREATE_USERS
        )
        with pytest.raises(Exception) as exc_info:
            dependency(operator)
        
        assert exc_info.value.status_code == 403
    
    def test_require_role_granted(self):
        """Test that require_role grants access when user has required role."""
        operator = self.create_test_user(UserRole.OPERATOR)
        
        dependency = require_role(UserRole.OPERATOR, UserRole.ADMIN)
        result = dependency(operator)
        assert result == operator
    
    def test_require_role_denied(self):
        """Test that require_role denies access when user lacks required role."""
        viewer = self.create_test_user(UserRole.VIEWER)
        
        dependency = require_role(UserRole.OPERATOR, UserRole.ADMIN)
        with pytest.raises(Exception) as exc_info:
            dependency(viewer)
        
        assert exc_info.value.status_code == 403
    
    def test_require_admin_granted(self):
        """Test that require_admin grants access for admin."""
        admin = self.create_test_user(UserRole.ADMIN)
        
        result = require_admin(admin)
        assert result == admin
    
    def test_require_admin_denied(self):
        """Test that require_admin denies access for non-admin."""
        operator = self.create_test_user(UserRole.OPERATOR)
        
        with pytest.raises(Exception) as exc_info:
            require_admin(operator)
        
        assert exc_info.value.status_code == 403
    
    def test_require_operator_or_admin_granted(self):
        """Test that require_operator_or_admin grants access for both roles."""
        operator = self.create_test_user(UserRole.OPERATOR)
        admin = self.create_test_user(UserRole.ADMIN)
        
        assert require_operator_or_admin(operator) == operator
        assert require_operator_or_admin(admin) == admin
    
    def test_require_operator_or_admin_denied(self):
        """Test that require_operator_or_admin denies access for viewer."""
        viewer = self.create_test_user(UserRole.VIEWER)
        
        with pytest.raises(Exception) as exc_info:
            require_operator_or_admin(viewer)
        
        assert exc_info.value.status_code == 403


class TestPermissionHierarchy:
    """Test permission hierarchy and inheritance."""
    
    def test_admin_inherits_all_permissions(self):
        """Test that admin effectively inherits all permissions."""
        from app.core.authorization import get_role_permissions, Permission
        
        admin_perms = get_role_permissions(UserRole.ADMIN)
        operator_perms = get_role_permissions(UserRole.OPERATOR)
        viewer_perms = get_role_permissions(UserRole.VIEWER)
        
        # Admin should have all operator and viewer permissions
        assert operator_perms.issubset(admin_perms)
        assert viewer_perms.issubset(admin_perms)
    
    def test_viewer_is_subset_of_operator(self):
        """Test that viewer permissions are a subset of operator permissions."""
        from app.core.authorization import get_role_permissions
        
        operator_perms = get_role_permissions(UserRole.OPERATOR)
        viewer_perms = get_role_permissions(UserRole.VIEWER)
        
        # Viewer should have only view permissions that operator also has
        assert viewer_perms.issubset(operator_perms)
    
    def test_action_permissions_separation(self):
        """Test that action permissions are properly separated."""
        from app.core.authorization import get_role_permissions
        
        viewer_perms = get_role_permissions(UserRole.VIEWER)
        
        # Viewer should have no action permissions
        action_permissions = [
            Permission.INITIATE_RECOVERY,
            Permission.CANCEL_RECOVERY,
            Permission.OVERRIDE_AI_DECISIONS,
            Permission.CREATE_USERS,
            Permission.DELETE_USERS,
            Permission.MANAGE_SETTINGS,
        ]
        
        for perm in action_permissions:
            assert perm not in viewer_perms