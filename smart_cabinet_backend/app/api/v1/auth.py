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

Phase A / Step 7 changes:
  * Replaces the placeholder ``/verify-nurse`` endpoint (which always
    returned ``verified=True``) with a real TOTP-based MFA flow:
      - ``POST /auth/mfa/setup``         start setup (returns QR + codes)
      - ``POST /auth/mfa/confirm``       confirm code, activate MFA
      - ``POST /auth/mfa/verify``        verify code on protected routes
      - ``POST /auth/mfa/disable``       turn off MFA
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
from app.schemas.mfa import (
    MFAConfirmRequest,
    MFADisableRequest,
    MFASetupRequest,
    MFASetupResponse,
    MFAVerifyRequest,
    MFAVerifyResponse,
)
from app.schemas.user import UserResponse
from app.services import mfa as mfa_service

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


@router.post("/verify-nurse", deprecated=True)
async def verify_nurse_credentials(
    request: dict,
    db: Session = Depends(get_db),
):
    """DEPRECATED - retained only for backward compatibility.

    Replaced by the proper TOTP endpoints below (``/mfa/setup``,
    ``/mfa/confirm``, ``/mfa/verify``). New callers MUST use those
    instead. The legacy endpoint still resolves an RFID UID to a user
    row so existing dispense flows that only need "is this card
    recognised?" keep working without forcing an MFA code on every
    dispense, but it no longer auto-attests any biometric/face data.
    """
    rfid_uid = request.get("rfid_uid")
    if not rfid_uid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="RFID UID is required",
        )

    user = db.query(User).filter(User.rfid_uid == rfid_uid).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFID badge is not registered",
        )

    status_value = (
        user.status.value if hasattr(user.status, "value") else user.status
    )
    if status_value != EntityStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is not active",
        )

    return {
        "verified": True,
        "user_id": user.id,
        "full_name": user.full_name,
        "role": user.role.value if hasattr(user.role, "value") else user.role,
        "mfa_enabled": bool(user.mfa_enabled),
    }


# ---------------------------------------------------------------------------
# MFA endpoints (Phase A / Step 7)
# ---------------------------------------------------------------------------


def _remaining_backup_codes(stored_map) -> int:
    if not stored_map:
        return 0
    return sum(1 for used in stored_map.values() if not used)


@router.post("/mfa/setup", response_model=MFASetupResponse)
async def mfa_setup(
    request: MFASetupRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Begin TOTP MFA enrolment for the current user.

    The user must re-confirm their password (re-auth) before we hand
    out a fresh secret. The secret and one-shot backup codes are
    returned to the client exactly once and never again.
    """
    if not verify_password(request.password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Password verification failed",
        )

    secret = mfa_service.generate_secret()
    backup_codes = mfa_service.generate_backup_codes()
    backup_hashes = {mfa_service.hash_backup_code(code): False for code in backup_codes}

    # Hold the seed in the ``pending`` slot until the user proves they
    # captured it correctly by submitting a valid TOTP code.
    current_user.mfa_setup_pending_secret = secret
    current_user.mfa_backup_codes = backup_hashes
    db.commit()

    return MFASetupResponse(
        secret=secret,
        provisioning_uri=mfa_service.provisioning_uri(
            secret,
            account_name=current_user.username,
        ),
        backup_codes=backup_codes,
    )


@router.post("/mfa/confirm", response_model=MFAVerifyResponse)
async def mfa_confirm(
    request: MFAConfirmRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Confirm a TOTP code and promote the pending secret to active."""
    pending = current_user.mfa_setup_pending_secret
    if not pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No pending MFA setup - call /mfa/setup first",
        )

    if not mfa_service.verify_totp(pending, request.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid TOTP code",
        )

    current_user.mfa_secret = pending
    current_user.mfa_setup_pending_secret = None
    current_user.mfa_enabled = True
    db.commit()

    return MFAVerifyResponse(
        verified=True,
        method="totp",
        remaining_backup_codes=_remaining_backup_codes(current_user.mfa_backup_codes),
    )


@router.post("/mfa/verify", response_model=MFAVerifyResponse)
async def mfa_verify(
    request: MFAVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Verify a TOTP / backup code for the current user.

    Used to gate sensitive operations (controlled-substance dispense,
    user-management changes, etc.). If MFA is not enabled for the user
    we short-circuit to ``verified=True`` so existing flows don't have
    to special-case "MFA off" everywhere.
    """
    if not current_user.mfa_enabled:
        return MFAVerifyResponse(
            verified=True,
            method="n/a",
            remaining_backup_codes=0,
        )

    code = request.code.strip()
    method = "totp"
    used_hash: str | None = None

    if mfa_service.verify_totp(current_user.mfa_secret or "", code):
        used_hash = None
        method = "totp"
    else:
        method = "backup_code"
        used_hash = mfa_service.verify_backup_code(code, current_user.mfa_backup_codes)

    if used_hash is None and method == "backup_code":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid MFA code",
        )

    if used_hash is not None:
        # Mark the consumed backup code as used (single-use).
        current_user.mfa_backup_codes[used_hash] = True
        db.commit()

    return MFAVerifyResponse(
        verified=True,
        method=method,
        remaining_backup_codes=_remaining_backup_codes(current_user.mfa_backup_codes),
    )


@router.post("/mfa/disable", response_model=MFAVerifyResponse)
async def mfa_disable(
    request: MFADisableRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Disable MFA for the current user.

    Requires both the current password AND a valid TOTP/backup code so
    a stolen access token alone cannot turn MFA off.
    """
    if not current_user.mfa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MFA is not enabled for this user",
        )

    if not verify_password(request.password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Password verification failed",
        )

    code = request.code.strip()
    valid = mfa_service.verify_totp(current_user.mfa_secret or "", code)
    if not valid:
        used = mfa_service.verify_backup_code(code, current_user.mfa_backup_codes)
        if not used:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid MFA code",
            )

    current_user.mfa_enabled = False
    current_user.mfa_secret = None
    current_user.mfa_setup_pending_secret = None
    current_user.mfa_backup_codes = {}
    db.commit()

    return MFAVerifyResponse(
        verified=True,
        method="totp",
        remaining_backup_codes=0,
    )
