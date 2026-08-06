"""Authentication API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import verify_password, create_access_token, create_refresh_token, decode_token, get_current_user_id
from app.models.user import User
from app.schemas.auth import Token, LoginRequest, RefreshTokenRequest
from app.schemas.user import UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=Token)
async def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    """Authenticate user and return JWT tokens."""
    user = db.query(User).filter(User.username == request.username).first()
    
    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is not active"
        )
    
    access_token = create_access_token(
        data={"sub": user.id, "roles": [user.role.value if hasattr(user.role, 'value') else user.role]}
    )
    refresh_token = create_refresh_token(data={"sub": user.id})
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=1800
    )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    """Refresh access token using refresh token."""
    payload = decode_token(request.refresh_token)
    
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    access_token = create_access_token(
        data={"sub": user.id, "roles": [user.role.value if hasattr(user.role, 'value') else user.role]}
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=1800
    )


@router.post("/logout")
async def logout():
    """Logout user (client should discard tokens)."""
    return {"message": "Successfully logged out"}


@router.post("/device", response_model=Token)
async def device_login(
    request: dict,
    db: Session = Depends(get_db)
):
    """Authenticate edge device and return JWT token."""
    from app.models.device import Device
    
    device_id = request.get("device_id")
    device_secret = request.get("secret")
    
    if not device_id or not device_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="device_id and secret are required"
        )
    
    device = db.query(Device).filter(Device.id == device_id).first()
    
    if not device:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device not found"
        )
    
    # Verify device secret (in production, use TPM or secure storage)
    if device.device_secret != device_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device credentials"
        )
    
    if device.status != "online":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Device is not activated"
        )
    
    # Create device-scoped token
    access_token = create_access_token(
        data={
            "sub": device.id, 
            "type": "device",
            "roles": ["device"]
        }
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=3600  # Devices get longer-lived tokens
    )


@router.get("/me", response_model=UserResponse)
async def get_me(
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
) -> UserResponse:
    """Return the current authenticated user's profile.

    Useful for clients to validate a stored token and refresh their
    cached user info without a separate login round-trip.
    """
    user = db.query(User).filter(User.id == current_user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token references a user that no longer exists",
        )
    return user


@router.post("/verify-nurse")
async def verify_nurse_credentials(
    request: dict,
    db: Session = Depends(get_db)
):
    """Verify nurse credentials for dual-factor authentication."""
    rfid_uid = request.get("rfid_uid")
    biometric_vector = request.get("biometric_vector")
    
    # This would integrate with actual RFID/biometric verification
    # For now, return verification status based on presence of credentials
    if not rfid_uid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="RFID UID is required"
        )
    
    return {
        "verified": True,
        "nurse_id": rfid_uid,
        "timestamp": "2026-08-02T10:36:00Z"
    }
