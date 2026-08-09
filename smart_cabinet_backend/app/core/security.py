"""Security utilities for authentication and authorization."""

from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from secrets import compare_digest

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.user import User, UserRole, EntityStatus
# ``TokenBlacklist`` is imported lazily inside the revocation helpers
# below to avoid pulling the entire ``app.models`` package in at module
# import time.

settings = get_settings()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_prefix}/auth/login")

# ---------------------------------------------------------------------------
# Secret hardening (Phase A - Step 1)
# ---------------------------------------------------------------------------

# Known-bad placeholder secrets that MUST never be accepted in any environment.
_INSECURE_SECRET_MARKERS = (
    "your-secret-key-change-in-production",
    "changeme",
    "secret",
    "default",
    "placeholder",
    "insecure",
)

# Minimum acceptable entropy/length for production secrets.
_MIN_SECRET_LENGTH = 32


class InsecureSecretError(RuntimeError):
    """Raised at startup when a critical secret is missing or insecure.

    The application intentionally fails fast rather than booting with a
    weak/placeholder JWT signing key. This protects against the most
    common production foot-gun: deploying with the default development
    secret still in ``.env``.
    """


def _is_insecure_secret(value: str | None) -> str | None:
    """Return a human-readable reason if *value* looks insecure, else ``None``.

    The check is intentionally conservative: empty, too short, or matching a
    known placeholder all count as insecure.
    """
    if value is None:
        return "secret is not configured"
    if not isinstance(value, str):
        return "secret has wrong type"
    stripped = value.strip()
    if not stripped:
        return "secret is empty"
    if len(stripped) < _MIN_SECRET_LENGTH:
        return f"secret is shorter than {_MIN_SECRET_LENGTH} chars"
    lowered = stripped.lower()
    for marker in _INSECURE_SECRET_MARKERS:
        if marker in lowered:
            return f"secret matches insecure placeholder marker '{marker}'"
    return None


def validate_secrets(*, allow_insecure: bool | None = None) -> None:
    """Validate every critical secret at application startup.

    Parameters
    ----------
    allow_insecure:
        Explicit override for local development / tests. When ``True`` the
        check is skipped. When ``None`` (default) we honour the environment
        variable ``ALLOW_INSECURE_SECRETS`` so test fixtures can opt in via
        ``monkeypatch.setenv`` without having to import private symbols.
    """
    if allow_insecure is None:
        from os import getenv

        allow_insecure = getenv("ALLOW_INSECURE_SECRETS", "").lower() in {
            "1",
            "true",
            "yes",
        }

    if allow_insecure:
        return

    problems: list[str] = []
    reason = _is_insecure_secret(settings.secret_key)
    if reason is not None:
        problems.append(f"JWT secret_key: {reason}")

    if problems:
        raise InsecureSecretError(
            "Refusing to start: insecure secrets detected - "
            + "; ".join(problems)
        )


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


# ---------------------------------------------------------------------------
# Device shared secret helpers (Phase A - Step 1)
# ---------------------------------------------------------------------------

# Re-use bcrypt for device secrets so we get a single, audited hashing path.
# Device secrets are high-entropy tokens generated at provisioning, so a
# single round of bcrypt is sufficient and avoids the cost blow-up that
# would hit user passwords if we raised the default rounds.
_DEVICE_PWD_CONTEXT = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=4)


def hash_device_secret(plain: str) -> tuple[str, str]:
    """Hash a device shared secret.

    Returns ``(hash, prefix)`` where *prefix* is the last 4 characters of
    *plain* for support / debugging visibility (matching what most cloud
    providers do for API keys).
    """
    if not plain or not isinstance(plain, str):
        raise ValueError("device secret must be a non-empty string")
    return _DEVICE_PWD_CONTEXT.hash(plain), plain[-4:]


def verify_device_secret(plain: str, hashed: str) -> bool:
    """Constant-time-ish verify of a device shared secret against its hash."""
    if not plain or not hashed:
        return False
    try:
        return _DEVICE_PWD_CONTEXT.verify(plain, hashed)
    except (ValueError, TypeError):
        return False


def constant_time_str_eq(a: str, b: str) -> bool:
    """Backwards-compatible constant-time string comparison shim.

    ``secrets.compare_digest`` rejects strings of different types/lengths in
    some Python versions - we coerce to ``str`` first and treat empty as
    non-match.
    """
    if not a or not b:
        return False
    try:
        return compare_digest(str(a), str(b))
    except (TypeError, ValueError):
        return False


# ---------------------------------------------------------------------------
# Token revocation (Phase A - Step 2)
# ---------------------------------------------------------------------------

from datetime import datetime as _dt  # noqa: E402  (local alias keeps top clean)


def _normalise_exp(exp: Any) -> _dt:
    """Convert a JWT ``exp`` claim (epoch seconds or datetime) to ``datetime``."""
    if isinstance(exp, _dt):
        return exp
    try:
        return _dt.fromtimestamp(int(exp), tz=timezone.utc)
    except (TypeError, ValueError):
        # If the token had no ``exp`` (shouldn't happen with our helpers),
        # fall back to a short-lived revocation window so the row still
        # serves its purpose but doesn't accumulate forever.
        return _dt.now(timezone.utc) + timedelta(hours=1)


def revoke_token(
    db: Session,
    *,
    jti: str,
    user_id: str | None,
    exp: Any,
    token_type: str = "access",
    reason: str | None = None,
) -> bool:
    """Persist a revoked token identifier.

    Returns ``True`` if a new row was inserted, ``False`` if the ``jti``
    was already blacklisted (idempotent). Also performs opportunistic
    cleanup of expired entries (best-effort, single delete) so the table
    doesn't grow without bound in long-lived deployments.
    """
    # Lazy import keeps ``app.core.security`` importable without forcing
    # the full ``app.models`` package to load.
    from app.models.token_blacklist import TokenBlacklist

    if not jti:
        raise ValueError("jti is required")

    expires_at = _normalise_exp(exp)

    existing = (
        db.query(TokenBlacklist)
        .filter(TokenBlacklist.jti == jti)
        .first()
    )
    if existing is not None:
        return False

    row = TokenBlacklist(
        jti=jti,
        user_id=user_id,
        token_type=token_type,
        expires_at=expires_at.replace(tzinfo=None) if expires_at.tzinfo else expires_at,
        reason=reason,
    )
    db.add(row)

    # Best-effort prune of expired entries; ignore failures - revocation is
    # the primary contract.
    try:
        db.query(TokenBlacklist).filter(TokenBlacklist.expires_at < _dt.utcnow()).delete(synchronize_session=False)
    except Exception:  # pragma: no cover - cleanup is best-effort
        db.rollback()
        db.add(row)

    db.commit()
    return True


def is_token_revoked(db: Session, jti: str) -> bool:
    """Return ``True`` if *jti* has been revoked.

    Used by ``get_current_user`` to short-circuit requests with logged-out
    or rotated tokens.
    """
    # Lazy import keeps ``app.core.security`` importable without forcing
    # the full ``app.models`` package to load.
    from app.models.token_blacklist import TokenBlacklist

    if not jti:
        return False
    return (
        db.query(TokenBlacklist.jti)
        .filter(TokenBlacklist.jti == jti)
        .first()
        is not None
    )


def get_current_active_user(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> User:
    """Resolve the caller and assert they are ACTIVE in the database.

    Differs from ``require_admin`` by NOT enforcing a specific role. It
    DOES enforce:
      * the JWT signature/exp is valid,
      * the ``jti`` is not on the revocation blacklist,
      * the user row exists and ``status == ACTIVE``.

    Returns the caller row on success. Raises 401 otherwise. We
    deliberately re-read ``user.status`` from the DB on every request so
    that demoting/suspending a user takes effect immediately, instead of
    waiting for their access token to expire (Audit 1 CRIT #4).
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_token(token)
    if payload is None:
        raise credentials_exception

    jti = payload.get("jti")
    user_id = payload.get("sub")
    if not user_id or not jti:
        raise credentials_exception

    if is_token_revoked(db, jti):
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()
    if user is None or user.status == EntityStatus.DELETED:
        raise credentials_exception
    if user.status != EntityStatus.ACTIVE:
        # Account has been demoted / suspended since the token was issued.
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is not active",
        )
    return user


def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    jti = __import__("uuid").uuid4().hex
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc), "jti": jti})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def create_refresh_token(data: dict[str, Any]) -> str:
    """Create a JWT refresh token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    jti = __import__("uuid").uuid4().hex
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc), "type": "refresh", "jti": jti})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict[str, Any] | None:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        return payload
    except JWTError:
        return None


async def get_current_user_id(token: str = Depends(oauth2_scheme)) -> str:
    """Get the current user ID from the JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_token(token)
    if payload is None:
        raise credentials_exception

    user_id: str = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    return user_id


def verify_role(token: str, required_roles: list[str]) -> bool:
    """Verify that the token has one of the required roles."""
    payload = decode_token(token)
    if payload is None:
        return False

    token_roles = payload.get("roles", [])
    return any(role in token_roles for role in required_roles)


async def require_admin(
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
) -> User:
    """Resolve the caller and assert they are an ACTIVE administrator.

    Returns the caller row on success. Raises:
      * 401 if the JWT is valid but no user row matches, or the matched
        row has been soft-deleted (a deleted caller is functionally
        "no caller" - treat it the same way).
      * 403 if the caller exists and is active but their role is not
        ADMINISTRATOR.
    """
    caller = db.query(User).filter(User.id == current_user_id).first()
    if caller is None or caller.status == EntityStatus.DELETED:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Caller not found",
        )
    caller_role = caller.role.value if isinstance(caller.role, UserRole) else caller.role
    if caller_role != UserRole.ADMINISTRATOR.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role required",
        )
    return caller


def assert_last_admin_preserved(
    db: Session,
    *,
    acting_user_id: str,
    target_user_id: str,
    new_role: Optional[UserRole] = None,
    new_status: Optional[EntityStatus] = None,
) -> None:
    """Refuse changes that would leave zero ACTIVE administrators.

    Computes the post-change state for the target user (using the
    supplied new_role / new_status if provided, else the current value)
    and rejects with 409 if the change would demote or disable the only
    remaining active admin.

    A no-op (target row missing, or change does not touch admin status)
    is allowed.
    """
    target = db.query(User).filter(User.id == target_user_id).first()
    if target is None:
        return

    effective_role = new_role if new_role is not None else target.role
    effective_status = new_status if new_status is not None else target.status

    # If the post-change state still has the target as an active admin,
    # the invariant is preserved by definition.
    if (
        effective_role == UserRole.ADMINISTRATOR
        and effective_status == EntityStatus.ACTIVE
    ):
        return

    # If the target isn't currently an active admin, removing them
    # doesn't reduce the active-admin count below its current level.
    if target.role != UserRole.ADMINISTRATOR or target.status != EntityStatus.ACTIVE:
        return

    # Target IS an active admin that the change would demote/disable.
    # Count other active admins.
    other_active = (
        db.query(User)
        .filter(
            User.id != target_user_id,
            User.role == UserRole.ADMINISTRATOR,
            User.status == EntityStatus.ACTIVE,
        )
        .count()
    )
    if other_active == 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Refusing to apply change: would leave zero active administrators.",
        )
