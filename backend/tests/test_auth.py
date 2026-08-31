import pytest
from app.core.auth import (
    Role,
    Permission,
    is_authorized,
    AgentIdentity,
    get_current_agent
)
from fastapi import HTTPException


def test_read_only_can_read_payments():
    """Verify READ_ONLY role can read payments."""
    assert is_authorized(Role.READ_ONLY, Permission.READ_PAYMENT) is True
    assert is_authorized("READ_ONLY", "READ_PAYMENT") is True


def test_read_only_cannot_create_refunds():
    """Verify READ_ONLY role cannot create refunds."""
    assert is_authorized(Role.READ_ONLY, Permission.CREATE_REFUND) is False
    assert is_authorized("READ_ONLY", "CREATE_REFUND") is False


def test_support_agent_can_create_refunds():
    """Verify SUPPORT_AGENT role can create refunds and read payments/refunds."""
    assert is_authorized(Role.SUPPORT_AGENT, Permission.CREATE_REFUND) is True
    assert is_authorized(Role.SUPPORT_AGENT, Permission.READ_PAYMENT) is True
    assert is_authorized(Role.SUPPORT_AGENT, Permission.READ_REFUND) is True
    # SUPPORT_AGENT cannot create orders
    assert is_authorized(Role.SUPPORT_AGENT, Permission.CREATE_ORDER) is False


def test_admin_can_perform_all_permissions():
    """Verify ADMIN role can perform all currently defined permissions."""
    all_permissions = [
        Permission.READ_PAYMENT,
        Permission.READ_REFUND,
        Permission.CREATE_REFUND,
        Permission.CREATE_ORDER,
    ]
    for perm in all_permissions:
        assert is_authorized(Role.ADMIN, perm) is True
        assert is_authorized("ADMIN", perm.value) is True


def test_unknown_role_is_denied():
    """Verify unknown role is denied authorization."""
    assert is_authorized("UNKNOWN_ROLE", Permission.READ_PAYMENT) is False
    assert is_authorized("GUEST", Permission.CREATE_REFUND) is False


def test_unknown_permission_is_denied():
    """Verify unknown permission is denied authorization."""
    assert is_authorized(Role.ADMIN, "UNKNOWN_PERMISSION") is False
    assert is_authorized(Role.READ_ONLY, "EXECUTE_SYSTEM_COMMAND") is False


def test_agent_identity_dependency_valid():
    """Verify get_current_agent correctly extracts identity from headers."""
    identity = get_current_agent(
        x_agent_id="agent_007",
        x_agent_role="SUPPORT_AGENT"
    )
    assert isinstance(identity, AgentIdentity)
    assert identity.agent_id == "agent_007"
    assert identity.role == Role.SUPPORT_AGENT


def test_agent_identity_dependency_invalid_role():
    """Verify get_current_agent raises HTTP 401 when invalid role provided."""
    with pytest.raises(HTTPException) as exc_info:
        get_current_agent(
            x_agent_id="agent_bad",
            x_agent_role="INVALID_ROLE"
        )
    assert exc_info.value.status_code == 401
