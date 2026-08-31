from enum import Enum
from typing import Set, Dict, Union, Optional
from dataclasses import dataclass
from fastapi import Request, Header, HTTPException, status


class Role(str, Enum):
    READ_ONLY = "READ_ONLY"
    SUPPORT_AGENT = "SUPPORT_AGENT"
    ADMIN = "ADMIN"


class Permission(str, Enum):
    READ_PAYMENT = "READ_PAYMENT"
    READ_REFUND = "READ_REFUND"
    CREATE_REFUND = "CREATE_REFUND"
    CREATE_ORDER = "CREATE_ORDER"


# Deterministic Role -> Permissions Mapping
ROLE_PERMISSIONS: Dict[Role, Set[Permission]] = {
    Role.READ_ONLY: {
        Permission.READ_PAYMENT,
        Permission.READ_REFUND,
    },
    Role.SUPPORT_AGENT: {
        Permission.READ_PAYMENT,
        Permission.READ_REFUND,
        Permission.CREATE_REFUND,
    },
    Role.ADMIN: {
        Permission.READ_PAYMENT,
        Permission.READ_REFUND,
        Permission.CREATE_REFUND,
        Permission.CREATE_ORDER,
    },
}


def is_authorized(role: Union[Role, str], permission: Union[Permission, str]) -> bool:
    """
    Deterministic evaluation of whether a given role possesses a required permission.
    Returns False for unknown roles or unknown permissions.
    """
    try:
        role_enum = Role(role) if isinstance(role, str) else role
        perm_enum = Permission(permission) if isinstance(permission, str) else permission
    except ValueError:
        # Unknown role or unknown permission string
        return False

    allowed_permissions = ROLE_PERMISSIONS.get(role_enum, set())
    return perm_enum in allowed_permissions


@dataclass
class AgentIdentity:
    """Agent identity abstraction representing the calling entity."""
    agent_id: str
    role: Role


def get_current_agent(
    x_agent_id: Optional[str] = Header(default=None, alias="X-Agent-ID"),
    x_agent_role: Optional[str] = Header(default=None, alias="X-Agent-Role")
) -> AgentIdentity:
    """
    Simple request authentication dependency using internal agent identity headers.
    Validates agent role and provides identity for authorization checks.
    """
    if not x_agent_id or not x_agent_role or not str(x_agent_id).strip() or not str(x_agent_role).strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials (X-Agent-ID and X-Agent-Role headers required)."
        )

    try:
        role = Role(x_agent_role)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid agent role specified: '{x_agent_role}'"
        )

    return AgentIdentity(
        agent_id=x_agent_id,
        role=role
    )
