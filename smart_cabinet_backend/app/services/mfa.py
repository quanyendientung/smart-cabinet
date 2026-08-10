"""TOTP-based multi-factor authentication helpers.

Phase A / Step 7 wires the real RFC 6238 algorithm into the backend,
replacing the previous ``/auth/verify-nurse`` stub that always returned
``{"verified": True}``.

The previous security middleware (``security/middleware/mfa.py``)
remains a standalone reference implementation; the canonical helpers
the API exposes live here so they share the same database connection
and configuration as the rest of the auth surface.
"""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from typing import Optional

import pyotp

# Issuer shown inside the user's authenticator app (Google Authenticator,
# Authy, 1Password, etc.). Keep in sync with the display label used by
# the admin dashboard's setup screen.
ISSUER = "SmartCabinet"
DIGITS = 6
INTERVAL = 30  # seconds (RFC 6238 default)
WINDOW = 1  # ±1 step (i.e. 90 s of clock drift tolerance)

BACKUP_CODE_COUNT = 10
BACKUP_CODE_LENGTH = 10  # hex chars (5 random bytes → 10 hex chars)


@dataclass(frozen=True)
class MFASetup:
    """Return value of :func:`begin_setup`."""

    secret: str  # base32, must be shown once and never again
    provisioning_uri: str  # otpauth:// URI for QR codes
    backup_codes: list[str]  # returned exactly once


def generate_secret() -> str:
    """Generate a fresh base32 TOTP secret."""
    return pyotp.random_base32()


def provisioning_uri(secret: str, account_name: str) -> str:
    """Build the ``otpauth://`` URI encoded by QR codes."""
    return pyotp.TOTP(secret, issuer=ISSUER, digits=DIGITS, interval=INTERVAL).provisioning_uri(
        name=account_name,
        issuer_name=ISSUER,
    )


def verify_totp(secret: str, code: str, *, valid_window: Optional[int] = None) -> bool:
    """Verify a 6-digit TOTP code against *secret*.

    Uses :func:`secrets.compare_digest` so the comparison runs in
    constant time regardless of where the first mismatching digit is.
    """
    if not secret or not code:
        return False

    cleaned = "".join(ch for ch in code if ch.isdigit())
    if len(cleaned) != DIGITS:
        return False

    window = WINDOW if valid_window is None else max(0, int(valid_window))
    totp = pyotp.TOTP(secret, digits=DIGITS, interval=INTERVAL)

    # pyotp.verify already accepts ``valid_window`` and iterates the
    # requested steps internally, but doing it ourselves lets us run a
    # constant-time compare on every candidate.
    import time as _time

    now = int(_time.time())
    for offset in range(-window, window + 1):
        expected = totp.at(now + offset * INTERVAL)
        if secrets.compare_digest(cleaned, expected):
            return True
    return False


def generate_backup_codes(count: int = BACKUP_CODE_COUNT) -> list[str]:
    """Generate single-use backup codes formatted as ``XXXX-XXXX``."""
    codes: list[str] = []
    for _ in range(count):
        raw = secrets.token_hex(BACKUP_CODE_LENGTH // 2).upper()
        codes.append(f"{raw[:4]}-{raw[4:]}")
    return codes


def hash_backup_code(code: str) -> str:
    """Hash a backup code with SHA-256 (no PII, codes are high-entropy)."""
    normalised = code.replace("-", "").replace(" ", "").upper()
    return hashlib.sha256(normalised.encode()).hexdigest()


def verify_backup_code(code: str, stored_map: Optional[dict]) -> Optional[str]:
    """Return the matching unused hash for *code*, or ``None``.

    The caller is responsible for marking the returned hash as used in
    persistent storage (this helper is intentionally stateless).
    """
    if not stored_map:
        return None
    target = hash_backup_code(code)
    for stored_hash, used in stored_map.items():
        if used:
            continue
        if secrets.compare_digest(stored_hash, target):
            return stored_hash
    return None