"""Permission / role-based access control dependencies.

Phase A / Step 3.

This module owns the *only* RBAC implementations in the codebase. Every
endpoint that needs more than "any authenticated user" should depend on
one of the helpers here rather than re-implementing role checks inline.

Design principles
-----------------
* Every check re-reads the caller's role from the database on each
  request (via ``get_current_active_user``). JWT claims are NEVER
  trusted for role decisions, because a stale token could carry a
  role that has since been revoked. (Audit 1 HIGH #4.)
* Failures map to HTTP the same way the rest of the app does:
  missing/invalid token -> 401, present but wrong role -> 403.
* The factory ``require_role(*roles)`` is the source of truth; the
  named conveniences below are just thin wrappers around it. Adding a
  new named role is a one-line change.
"""

from typing import Callable, Iterable

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User, UserRole


def _role_value(user: User) -> str:
    """Return the caller's role as a stable string regardless of enum binding."""
    role = user.role
    if hasattr(role, "value"):
        return role.value
    return str(role)


def require_role(*allowed_roles: str | UserRole) -> Callable[..., User]:
    """Build a FastAPI dependency that allows only the listed roles.

    Example::

        @router.post("/foo")
        async def foo(_user: User = Depends(require_role(UserRole.PHARMACIST))):
            ...

    The returned dependency:
      * resolves the caller via ``get_current_active_user`` (so the JWT
        is signature-checked, not revoked, and the user is ACTIVE on
        the DB - Audit 1 CRIT #4 + new Step 2 blacklist),
      * raises 403 if the caller's role is not in *allowed_roles*.

    ``allowed_roles`` accepts both ``UserRole`` enum members and their
    ``.value`` strings; the comparison normalises both to strings.
    """
    if not allowed_roles:
        raise ValueError("require_role needs at least one role")

    allowed = {
        r.value if isinstance(r, UserRole) else str(r) for r in allowed_roles
    }

    def _dep(current_user: User = Depends(get_current_active_user)) -> User:
        if _role_value(current_user) not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Operation requires one of roles: "
                    + ", ".join(sorted(allowed))
                ),
            )
        return current_user

    return _dep


# ---------------------------------------------------------------------------
# Named convenience dependencies
# ---------------------------------------------------------------------------
#
# These are the dependencies routers should reach for. They are kept
# deliberately small so the RBAC surface area stays auditable: search
# the codebase for ``require_role`` / ``require_admin`` and you get
# every authorization decision in one place.

require_admin = require_role(UserRole.ADMINISTRATOR)
"""Caller must be an active administrator."""

require_pharmacist = require_role(UserRole.PHARMACIST)
"""Caller must be an active pharmacist."""

require_pharmacist_or_admin = require_role(
    UserRole.PHARMACIST, UserRole.ADMINISTRATOR
)
"""Caller must be an active pharmacist or administrator.

Used for controlled medication dispenses and audit-event uploads.
"""

require_nurse_or_admin = require_role(
    UserRole.NURSE, UserRole.ADMINISTRATOR
)
"""Caller must be an active nurse or administrator."""

require_clinical_or_admin = require_role(
    UserRole.NURSE,
    UserRole.DOCTOR,
    UserRole.PHARMACIST,
    UserRole.ADMINISTRATOR,
)
"""Caller must hold any clinical role (or admin).

Used for read-only endpoints that should still be gated from
maintenance/biomedical accounts.
"""


def user_has_any_role(user: User, roles: Iterable[str | UserRole]) -> bool:
    """Pure helper: does *user* have any of *roles*?

    Useful for inline checks that can't easily use a dependency (e.g.
    inside a service layer). Prefer the dependency form where possible.
    """
    allowed = {
        r.value if isinstance(r, UserRole) else str(r) for r in roles
    }
    return _role_value(user) in allowed
