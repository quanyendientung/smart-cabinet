"""
MFA Module

Provides TOTP (Time-based One-Time Password) and backup code management.
"""

import base64
import secrets
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pyotp


@dataclass
class MFAChallenge:
    """MFA challenge data."""

    challenge_id: str
    user_id: str
    created_at: int
    expires_at: int
    method: str  # "totp", "backup_code"
    status: str  # "pending", "verified", "expired", "used"


class TOTPValidator:
    """
    TOTP (Time-based One-Time Password) validator.
    
    Usage:
        validator = TOTPValidator()
        
        # Generate secret for user
        secret, provisioning_uri = validator.generate_secret("nurse001")
        
        # Verify TOTP code
        if validator.verify("nurse001", "123456"):
            print("Code valid!")
    """

    ISSUER = "SmartCabinet"
    DIGITS = 6
    INTERVAL = 30  # seconds
    WINDOW = 1  # Allow 1 step before/after for clock drift

    def __init__(self, issuer: Optional[str] = None):
        self.issuer = issuer or self.ISSUER

    def generate_secret(self, account_name: str) -> Tuple[str, str]:
        """
        Generate a new TOTP secret.
        
        Args:
            account_name: User identifier (e.g., email)
            
        Returns:
            Tuple of (base32_secret, provisioning_uri)
        """
        secret = pyotp.random_base32()
        provisioning_uri = pyotp.TOTP(
            secret,
            issuer_name=self.issuer,
        ).provisioning_uri(account_name)
        
        return secret, provisioning_uri

    def verify(
        self,
        secret: str,
        code: str,
        valid_window: int = None,
    ) -> bool:
        """
        Verify a TOTP code.
        
        Args:
            secret: Base32-encoded secret
            code: 6-digit code to verify
            valid_window: Allow codes from N intervals before/after
            
        Returns:
            True if code is valid
        """
        if valid_window is None:
            valid_window = self.WINDOW
            
        totp = pyotp.TOTP(secret)
        
        # Check current and adjacent windows
        current_time = int(time.time())
        
        for offset in range(-valid_window, valid_window + 1):
            expected_time = current_time + (offset * self.INTERVAL)
            expected_code = totp.at(expected_time)
            if secrets.compare_digest(code, expected_code):
                return True
                
        return False

    def get_current_code(self, secret: str) -> str:
        """Get the current TOTP code for a secret."""
        totp = pyotp.TOTP(secret)
        return totp.now()

    def get_remaining_seconds(self) -> int:
        """Get seconds remaining until next code."""
        return self.INTERVAL - (int(time.time()) % self.INTERVAL)


class BackupCodeManager:
    """
    Manages backup codes for MFA recovery.
    
    Usage:
        manager = BackupCodeManager()
        
        # Generate backup codes
        codes = manager.generate_codes(10)
        
        # Verify a backup code
        if manager.verify(code, stored_hash):
            print("Code valid!")
    """

    CODE_LENGTH = 10
    CODE_COUNT = 10

    @classmethod
    def generate_codes(cls, count: int = None) -> List[str]:
        """
        Generate backup codes.
        
        Args:
            count: Number of codes to generate
            
        Returns:
            List of backup codes
        """
        count = count or cls.CODE_COUNT
        codes = []
        
        for _ in range(count):
            code = secrets.token_hex(cls.CODE_LENGTH // 2).upper()
            # Format: XXXX-XXXX
            formatted = f"{code[:4]}-{code[4:]}"
            codes.append(formatted)
            
        return codes

    @classmethod
    def hash_code(cls, code: str) -> str:
        """Hash a backup code for storage."""
        import hashlib
        normalized = code.replace("-", "").upper()
        return hashlib.sha256(normalized.encode()).hexdigest()

    @classmethod
    def verify(cls, code: str, stored_hash: str) -> bool:
        """Verify a backup code against stored hash."""
        computed_hash = cls.hash_code(code)
        return secrets.compare_digest(computed_hash, stored_hash)


class MFAManager:
    """
    Complete MFA management including TOTP and backup codes.
    
    Usage:
        manager = MFAManager(user_service, redis_client)
        
        # Setup MFA for user
        result = await manager.setup_mfa(user_id)
        # result = {secret, qr_uri, backup_codes}
        
        # Verify MFA
        verified = await manager.verify_mfa(user_id, "123456")
        
        # Enable MFA after setup
        await manager.enable_mfa(user_id)
    """

    CHALLENGE_EXPIRY = 300  # 5 minutes
    CHALLENGE_PREFIX = "mfa:challenge:"

    def __init__(
        self,
        user_service,
        cache_client,
        totp_validator: Optional[TOTPValidator] = None,
    ):
        self.user_service = user_service
        self.cache = cache_client
        self.totp = totp_validator or TOTPValidator()

    async def setup_mfa(
        self,
        user_id: str,
        password: str,
    ) -> Dict:
        """
        Start MFA setup process.
        
        Args:
            user_id: User ID
            password: Current password for verification
            
        Returns:
            Setup data including secret, QR URI, and backup codes
        """
        # Verify user and password
        user = await self.user_service.get(user_id)
        if not user:
            raise ValueError("User not found")
            
        # Verify password
        from .encryption import PasswordManager
        if not PasswordManager.verify_password(password, user.password_hash):
            raise ValueError("Invalid password")

        # Generate TOTP secret
        secret, provisioning_uri = self.totp.generate_secret(
            f"{user.username}@{self.totp.issuer}"
        )
        
        # Generate backup codes
        backup_codes = BackupCodeManager.generate_codes()
        backup_code_hashes = {
            BackupCodeManager.hash_code(code): False  # False = unused
            for code in backup_codes
        }
        
        # Store pending MFA data (not yet enabled)
        pending_key = f"{self.CHALLENGE_PREFIX}pending:{user_id}"
        pending_data = {
            "secret": secret,
            "backup_codes": backup_code_hashes,
            "created_at": int(time.time()),
        }
        
        await self.cache.hset(pending_key, mapping=pending_data)
        await self.cache.expire(pending_key, 3600)  # 1 hour to complete setup
        
        return {
            "secret": secret,
            "qr_uri": provisioning_uri,
            "backup_codes": backup_codes,
        }

    async def verify_setup(
        self,
        user_id: str,
        code: str,
    ) -> bool:
        """
        Verify TOTP code during setup.
        
        Args:
            user_id: User ID
            code: TOTP code to verify
            
        Returns:
            True if code is valid
        """
        pending_key = f"{self.CHALLENGE_PREFIX}pending:{user_id}"
        pending_data = await self.cache.hgetall(pending_key)
        
        if not pending_data:
            return False
            
        secret = pending_data.get("secret", "").decode()
        
        if self.totp.verify(secret, code):
            # Mark as verified
            await self.cache.hset(pending_key, "verified", "true")
            return True
            
        return False

    async def enable_mfa(
        self,
        user_id: str,
        code: str,
    ) -> bool:
        """
        Enable MFA for user after verification.
        
        Args:
            user_id: User ID
            code: TOTP code to confirm
            
        Returns:
            True if MFA enabled successfully
        """
        pending_key = f"{self.CHALLENGE_PREFIX}pending:{user_id}"
        pending_data = await self.cache.hgetall(pending_key)
        
        if not pending_data:
            raise ValueError("No pending MFA setup")
            
        verified = pending_data.get(b"verified", b"").decode()
        if verified != "true":
            raise ValueError("MFA not verified")

        secret = pending_data.get("secret", b"").decode()
        if not self.totp.verify(secret, code):
            raise ValueError("Invalid TOTP code")

        # Get backup codes
        backup_codes_raw = pending_data.get("backup_codes", b"{}").decode()
        import json
        backup_codes = json.loads(backup_codes_raw)
        
        # Enable MFA for user
        await self.user_service.enable_mfa(
            user_id,
            secret=secret,
            backup_codes=backup_codes,
        )
        
        # Clean up pending data
        await self.cache.delete(pending_key)
        
        return True

    async def disable_mfa(
        self,
        user_id: str,
        password: str,
        code: str,
    ) -> bool:
        """
        Disable MFA for user.
        
        Args:
            user_id: User ID
            password: Current password
            code: TOTP or backup code
            
        Returns:
            True if MFA disabled
        """
        user = await self.user_service.get(user_id)
        if not user or not user.mfa_enabled:
            raise ValueError("MFA not enabled")
            
        # Verify password
        from .encryption import PasswordManager
        if not PasswordManager.verify_password(password, user.password_hash):
            raise ValueError("Invalid password")
            
        # Verify MFA
        if not await self._verify_mfa_code(user, code):
            raise ValueError("Invalid MFA code")
            
        # Disable MFA
        await self.user_service.disable_mfa(user_id)
        
        return True

    async def verify_mfa(
        self,
        user_id: str,
        code: str,
    ) -> bool:
        """
        Verify MFA code during login.
        
        Args:
            user_id: User ID
            code: TOTP or backup code
            
        Returns:
            True if verification successful
        """
        user = await self.user_service.get(user_id)
        if not user or not user.mfa_enabled:
            return True  # MFA not enabled, skip verification
            
        return await self._verify_mfa_code(user, code)

    async def _verify_mfa_code(self, user, code: str) -> bool:
        """Internal method to verify MFA code."""
        # Try TOTP first
        if self.totp.verify(user.mfa_secret, code):
            return True
            
        # Try backup codes
        if user.mfa_backup_codes:
            normalized = code.replace("-", "").upper()
            code_hash = BackupCodeManager.hash_code(normalized)
            
            if code_hash in user.mfa_backup_codes:
                if not user.mfa_backup_codes[code_hash]:
                    # Mark as used
                    await self.user_service.mark_backup_code_used(
                        user.id,
                        code_hash,
                    )
                    return True
                    
        return False

    async def create_challenge(
        self,
        user_id: str,
        method: str = "totp",
    ) -> MFAChallenge:
        """
        Create an MFA challenge for sensitive operations.
        
        Args:
            user_id: User ID
            method: Verification method ("totp" or "backup_code")
            
        Returns:
            MFAChallenge object
        """
        challenge_id = secrets.token_urlsafe(24)
        now = int(time.time())
        
        challenge = MFAChallenge(
            challenge_id=challenge_id,
            user_id=user_id,
            created_at=now,
            expires_at=now + self.CHALLENGE_EXPIRY,
            method=method,
            status="pending",
        )
        
        # Store challenge
        challenge_key = f"{self.CHALLENGE_PREFIX}{challenge_id}"
        await self.cache.hset(challenge_key, mapping={
            "challenge_id": challenge_id,
            "user_id": user_id,
            "created_at": str(now),
            "expires_at": str(challenge.expires_at),
            "method": method,
            "status": "pending",
        })
        await self.cache.expire(challenge_key, self.CHALLENGE_EXPIRY + 60)
        
        return challenge

    async def verify_challenge(
        self,
        challenge_id: str,
        code: str,
    ) -> bool:
        """
        Verify a challenge with MFA code.
        
        Args:
            challenge_id: Challenge ID
            code: MFA code
            
        Returns:
            True if challenge verified
        """
        challenge_key = f"{self.CHALLENGE_PREFIX}{challenge_id}"
        data = await self.cache.hgetall(challenge_key)
        
        if not data:
            return False
            
        status = data.get(b"status", b"").decode()
        if status != "pending":
            return False
            
        expires_at = int(data.get(b"expires_at", b"0").decode())
        if time.time() > expires_at:
            await self.cache.hset(challenge_key, "status", "expired")
            return False
            
        user_id = data.get(b"user_id", b"").decode()
        user = await self.user_service.get(user_id)
        
        if not user or not user.mfa_enabled:
            return True
            
        if await self._verify_mfa_code(user, code):
            await self.cache.hset(challenge_key, "status", "verified")
            return True
            
        return False
