"""Auth & RBAC (Phase 3, owner: M2). Roles: admin, member."""
from enum import Enum


class Role(str, Enum):
    admin = "admin"
    member = "member"


# TODO(M2): password hashing (passlib), JWT issue/verify (pyjwt), get_current_user dependency, require_role()
