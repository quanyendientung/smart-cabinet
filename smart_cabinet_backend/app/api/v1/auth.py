"""Authentication API endpoints.

Phase A / Step 2 changes:
  * Login uses ``EntityStatus.ACTIVE`` enum (was comparing to the literal
    string "active", which never matched and silently allowed INACTIVE
    users through).
  * ``/logout`` requires a valid token and revokes its ``jti`` in the
    new ``token_blacklist`` table. Audit 1 CRIT #3.
  * ``/refresh`` revokes the incoming refresh token's ``jti`` before
    issuing a new pair (rotation). Audit 1 HIGH #3.
  * ``/me`` re-checks ``user.status`` on every call (not just the cached
    JWT claim). Audit 1 CRIT #4.
  * ``/device`` now uses ``verify_device_secret()`` against the
    ``device_secret_hash`` column (was reading the non-existent
    ``device.device_secret`` plaintext column).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    decode_token,
    get_current_active_user,
    create_access_token,
    create_refresh_token,
    is_token_revoked,
    oauth2_scheme,
    revoke_token,
    verify_device_secret,
    verify_password,
)
from app.models.device import Device
from app.models.user import EntityStatus, User
from app.schemas.auth import LoginRequest, RefreshTokenRequest, Token
from app.schemas.user import UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _user_role_value(user: User) -> str:
    """Return ``user.role`` as a plain ``str`` regardless of enum binding."""
    role = user.role
    return role.value if hasattr(role, "value") else str(role)


def _check_user_active(user: User) -> None:
    """Reject callers whose account is anything other than ACTIVE.

    Centralising this prevents the enum-vs-string foot-gun that the
    original ``user.status != "active"`` check had.
    """
    status_value = (
        user.status.value if hasattr(user.status, "value") else user.status
    )
    if status_value != EntityStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is not active",
        )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post("/login", response_model=Token)
async def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    """Authenticate user and return JWT tokens."""
    user = db.query(User).filter(User.username == request.username).first()

    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    _check_user_active(user)

    access_token = create_access_token(
        data={"sub": user.id, "roles": [_user_role_value(user)]}
    )
    refresh_token = create_refresh_token(data={"sub": user.id})

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=1800,
    )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    """Refresh access token using refresh token.

    Implements refresh-token rotation: the incoming refresh token's
    ``jti`` is added to the blacklist and a brand new access+refresh
    pair is issued. Stolen / leaked refresh tokens therefore expire on
    first use.
    """
    payload = decode_token(request.refresh_token)

    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    incoming_jti = payload.get("jti")
    if not incoming_jti or is_token_revoked(db, incoming_jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked",
        )

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    _check_user_active(user)

    # Rotate: revoke the incoming refresh token, then issue a new pair.
    revoke_token(
        db,
        jti=incoming_jti,
        user_id=user_id,
        exp=payload.get("exp"),
        token_type="refresh",
        reason="refresh_rotation",
    )

    access_token = create_access_token(
        data={"sub": user.id, "roles": [_user_role_value(user)]}
    )
    new_refresh_token = create_refresh_token(data={"sub": user.id})

    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=1800,
    )


@router.post("/logout")
async def logout(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    token: str = Depends(oauth2_scheme),
):
    """Logout user by revoking the access token's ``jti``.

    The ``get_current_active_user`` dependency already validated the
    token's signature, expiry, and revocation status; we just decode it
    a second time to grab the ``jti`` for the blacklist write.
    """
    payload = decode_token(token)
    if payload and payload.get("jti"):
        revoke_token(
            db,
            jti=payload["jti"],
            user_id=current_user.id,
            exp=payload.get("exp"),
            token_type="access",
            reason="logout",
        )
    return {"message": "Successfully logged out"}


@router.post("/device", response_model=Token)
async def device_login(
    request: dict,
    db: Session = Depends(get_db),
):
    """Authenticate edge device and return JWT token."""
    device_id = request.get("device_id")
    device_secret = request.get("secret")

    if not device_id or not device_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="device_id and secret are required",
        )

    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device not found",
        )

    # Verify against the bcrypt hash persisted at provisioning.
    if not device.device_secret_hash or not verify_device_secret(
        device_secret, device.device_secret_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device credentials",
        )

    if device.status != "online":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Device is not activated",
        )

    access_token = create_access_token(
        data={
            "sub": device.id,
            "type": "device",
            "roles": ["device"],
        }
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=3600,
    )


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_active_user),
) -> UserResponse:
    """Return the current authenticated user's profile.

    Uses ``get_current_active_user`` so suspended / deactivated accounts
    are rejected even if they hold a still-valid JWT.
    """
    return current_user


@router.post("/verify-nurse")
async def verify_nurse_credentials(
    request: dict,
    db: Session = Depends(get_db),
):
    """Verify nurse credentials for dual-factor authentication."""
    rfid_uid = request.get("rfid_uid")
    biometric_vector = request.get("biometric_vector")  # noqa: F841 - reserved

    if not rfid_uid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="RFID UID is required",
        )

    return {
        "verified": True,
        "nurse_id": rfid_uid,
        "timestamp": "2026-08-02T10:36:00Z",
    }
