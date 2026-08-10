"""MFA request / response schemas."""

from pydantic import BaseModel, Field


class MFASetupRequest(BaseModel):
    """Begin TOTP setup - returns secret + QR URI + backup codes."""

    password: str = Field(..., min_length=1)


class MFASetupResponse(BaseModel):
    secret: str
    provisioning_uri: str
    backup_codes: list[str]


class MFAConfirmRequest(BaseModel):
    """Confirm a TOTP code during setup to activate MFA for the user."""

    code: str = Field(..., min_length=6, max_length=10)


class MFAVerifyRequest(BaseModel):
    """Verify a TOTP code (or backup code) for an authenticated user."""

    code: str = Field(..., min_length=6, max_length=20)


class MFAVerifyResponse(BaseModel):
    verified: bool
    method: str  # "totp" | "backup_code" | "n/a"
    remaining_backup_codes: int


class MFADisableRequest(BaseModel):
    """Disable MFA - requires password + current code."""

    password: str
    code: str = Field(..., min_length=6, max_length=20)