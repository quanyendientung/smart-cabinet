"""
Encryption Utilities Module

Provides encryption, hashing, and key management for sensitive data.
Implements AES-256-GCM for data encryption and bcrypt for passwords.
"""

import base64
import hashlib
import os
import secrets
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple, Union

import bcrypt
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


@dataclass
class EncryptedData:
    """Container for encrypted data with metadata."""

    ciphertext: bytes
    nonce: bytes
    tag: bytes
    version: int = 1

    def to_dict(self) -> Dict[str, str]:
        """Serialize to dictionary for storage."""
        return {
            "ciphertext": base64.b64encode(self.ciphertext).decode(),
            "nonce": base64.b64encode(self.nonce).decode(),
            "tag": base64.b64encode(self.tag).decode(),
            "v": str(self.version),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "EncryptedData":
        """Deserialize from dictionary."""
        return cls(
            ciphertext=base64.b64decode(data["ciphertext"]),
            nonce=base64.b64decode(data["nonce"]),
            tag=base64.b64decode(data["tag"]),
            version=int(data.get("v", 1)),
        )


class EncryptionManager:
    """
    Handles AES-256-GCM encryption for sensitive data.
    
    Usage:
        manager = EncryptionManager(master_key)
        
        # Encrypt sensitive data
        encrypted = manager.encrypt("patient SSN")
        
        # Decrypt data
        decrypted = manager.decrypt(encrypted)
        
        # Encrypt dict
        encrypted = manager.encrypt_dict({"ssn": "123-45-6789", "dob": "1990-01-01"})
        decrypted = manager.decrypt_dict(encrypted)
    """

    ALGORITHM = algorithms.AES
    KEY_SIZE = 32  # 256 bits
    NONCE_SIZE = 12  # 96 bits for GCM

    def __init__(self, master_key: Union[str, bytes]):
        """
        Initialize encryption manager.
        
        Args:
            master_key: Master encryption key (base64 string or bytes)
        """
        if isinstance(master_key, str):
            self.master_key = base64.b64decode(master_key)
        else:
            self.master_key = master_key

        if len(self.master_key) != self.KEY_SIZE:
            raise ValueError(f"Master key must be {self.KEY_SIZE} bytes")

    @classmethod
    def generate_key(cls) -> bytes:
        """Generate a new random encryption key."""
        return secrets.token_bytes(cls.KEY_SIZE)

    @classmethod
    def derive_key(
        cls,
        password: str,
        salt: Optional[bytes] = None,
        iterations: int = 100000,
    ) -> Tuple[bytes, bytes]:
        """
        Derive encryption key from password using PBKDF2.
        
        Args:
            password: User password
            salt: Random salt (generated if not provided)
            iterations: Number of PBKDF2 iterations
            
        Returns:
            Tuple of (derived_key, salt)
        """
        if salt is None:
            salt = secrets.token_bytes(32)

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=cls.KEY_SIZE,
            salt=salt,
            iterations=iterations,
            backend=default_backend(),
        )
        key = kdf.derive(password.encode())
        return key, salt

    def encrypt(self, plaintext: str) -> EncryptedData:
        """
        Encrypt plaintext using AES-256-GCM.
        
        Args:
            plaintext: String to encrypt
            
        Returns:
            EncryptedData containing ciphertext, nonce, and tag
        """
        nonce = secrets.token_bytes(self.NONCE_SIZE)
        
        cipher = Cipher(
            algorithms.AES(self.master_key),
            modes.GCM(nonce),
            backend=default_backend(),
        )
        encryptor = cipher.encryptor()
        
        ciphertext = encryptor.update(plaintext.encode("utf-8"))
        ciphertext += encryptor.finalize()
        
        return EncryptedData(
            ciphertext=ciphertext,
            nonce=nonce,
            tag=encryptor.tag,
        )

    def decrypt(self, encrypted: EncryptedData) -> str:
        """
        Decrypt data using AES-256-GCM.
        
        Args:
            encrypted: EncryptedData to decrypt
            
        Returns:
            Decrypted plaintext string
        """
        cipher = Cipher(
            algorithms.AES(self.master_key),
            modes.GCM(encrypted.nonce, encrypted.tag),
            backend=default_backend(),
        )
        decryptor = cipher.decryptor()
        
        plaintext = decryptor.update(encrypted.ciphertext)
        plaintext += decryptor.finalize()
        
        return plaintext.decode("utf-8")

    def encrypt_dict(
        self,
        data: Dict[str, Any],
        fields: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Encrypt specific fields in a dictionary.
        
        Args:
            data: Dictionary to encrypt
            fields: List of field names to encrypt (all if not specified)
            
        Returns:
            Dictionary with encrypted fields
        """
        result = data.copy()
        
        fields_to_encrypt = fields or list(data.keys())
        
        for field in fields_to_encrypt:
            if field in result and result[field] is not None:
                if isinstance(result[field], str):
                    encrypted = self.encrypt(result[field])
                    result[field] = base64.b64encode(
                        encrypted.ciphertext
                    ).decode()
                    result[f"{field}_nonce"] = base64.b64encode(
                        encrypted.nonce
                    ).decode()
                    result[f"{field}_tag"] = base64.b64encode(
                        encrypted.tag
                    ).decode()
                    
        return result

    def decrypt_dict(
        self,
        data: Dict[str, Any],
        fields: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Decrypt specific fields in a dictionary.
        
        Args:
            data: Dictionary with encrypted fields
            fields: List of field names to decrypt
            
        Returns:
            Dictionary with decrypted fields
        """
        result = data.copy()
        
        fields_to_decrypt = fields or [
            k for k in data.keys() 
            if k.endswith("_nonce") and k.replace("_nonce", "") in data
        ]
        
        for field in fields_to_decrypt:
            if f"{field}_nonce" in data and f"{field}_tag" in data:
                encrypted = EncryptedData(
                    ciphertext=base64.b64decode(data[field]),
                    nonce=base64.b64decode(data[f"{field}_nonce"]),
                    tag=base64.b64decode(data[f"{field}_tag"]),
                )
                result[field] = self.decrypt(encrypted)
                
        return result

    def encrypt_file(self, file_path: str, output_path: Optional[str] = None) -> str:
        """
        Encrypt a file.
        
        Args:
            file_path: Path to file to encrypt
            output_path: Output path (original + .enc if not specified)
            
        Returns:
            Path to encrypted file
        """
        if output_path is None:
            output_path = file_path + ".enc"

        with open(file_path, "rb") as f:
            plaintext = f.read()

        encrypted = self.encrypt(base64.b64encode(plaintext).decode())
        
        with open(output_path, "wb") as f:
            import json
            json.dump(encrypted.to_dict(), f)
            
        return output_path

    def decrypt_file(self, file_path: str, output_path: str) -> str:
        """
        Decrypt a file.
        
        Args:
            file_path: Path to encrypted file
            output_path: Path for decrypted output
            
        Returns:
            Path to decrypted file
        """
        with open(file_path, "r") as f:
            import json
            data = json.load(f)
            
        encrypted = EncryptedData.from_dict(data)
        plaintext = self.decrypt(encrypted)
        
        with open(output_path, "wb") as f:
            f.write(base64.b64decode(plaintext.encode()))
            
        return output_path


class PasswordManager:
    """
    Handles password hashing and verification using bcrypt.
    
    Usage:
        manager = PasswordManager()
        
        # Hash password
        hashed = manager.hash_password("SecurePass123!")
        
        # Verify password
        if manager.verify_password("SecurePass123!", hashed):
            print("Password correct!")
    """

    ROUNDS = 12  # bcrypt rounds (higher = slower but more secure)

    @classmethod
    def hash_password(cls, password: str) -> str:
        """
        Hash a password using bcrypt.
        
        Args:
            password: Plain text password
            
        Returns:
            Bcrypt hash string
        """
        salt = bcrypt.gensalt(rounds=cls.ROUNDS)
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")

    @classmethod
    def verify_password(cls, password: str, hashed: str) -> bool:
        """
        Verify a password against a hash.
        
        Args:
            password: Plain text password to verify
            hashed: Bcrypt hash to verify against
            
        Returns:
            True if password matches
        """
        try:
            return bcrypt.checkpw(
                password.encode("utf-8"),
                hashed.encode("utf-8"),
            )
        except Exception:
            return False

    @classmethod
    def needs_rehash(cls, hashed: str, rounds: int = None) -> bool:
        """
        Check if a hash needs to be rehashed (e.g., rounds changed).
        
        Args:
            hashed: Hash to check
            rounds: Current target rounds (uses class default if not specified)
            
        Returns:
            True if hash should be rehashed
        """
        if rounds is None:
            rounds = cls.ROUNDS
            
        try:
            salt = bcrypt.gensalt(rounds=rounds)
            return hashed.count("$") < 3  # Old format
        except Exception:
            return True


class TokenManager:
    """
    Manages secure token generation and validation.
    
    Usage:
        manager = TokenManager()
        
        # Generate secure token
        token = manager.generate_token(32)
        
        # Generate API key
        api_key = manager.generate_api_key()
        
        # Generate reset token
        reset_token = manager.generate_reset_token()
    """

    @staticmethod
    def generate_token(length: int = 32) -> str:
        """Generate a cryptographically secure random token."""
        return secrets.token_urlsafe(length)

    @staticmethod
    def generate_api_key(prefix: str = "sk") -> str:
        """Generate an API key with prefix."""
        token = secrets.token_urlsafe(32)
        return f"{prefix}_{token}"

    @staticmethod
    def generate_reset_token() -> Tuple[str, str]:
        """
        Generate a password reset token and its hash.
        
        Returns:
            Tuple of (token, token_hash)
        """
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        return token, token_hash

    @staticmethod
    def verify_reset_token(token: str, token_hash: str) -> bool:
        """Verify a reset token against its hash."""
        return secrets.compare_digest(
            hashlib.sha256(token.encode()).hexdigest(),
            token_hash,
        )

    @staticmethod
    def generate_session_id() -> str:
        """Generate a unique session ID."""
        return secrets.token_hex(16)

    @staticmethod
    def generate_csrf_token() -> str:
        """Generate a CSRF protection token."""
        return secrets.token_hex(32)


class KeyRotation:
    """
    Handles encryption key rotation.
    
    Usage:
        rotation = KeyRotation(old_key, new_key)
        
        # Rotate encrypted data
        new_encrypted = rotation.rotate(encrypted_data)
    """

    def __init__(
        self,
        old_key: Union[str, bytes],
        new_key: Union[str, bytes],
    ):
        self.old_manager = EncryptionManager(old_key)
        self.new_manager = EncryptionManager(new_key)

    def rotate(self, encrypted: EncryptedData) -> EncryptedData:
        """
        Re-encrypt data with new key.
        
        Args:
            encrypted: Data encrypted with old key
            
        Returns:
            Data encrypted with new key
        """
        plaintext = self.old_manager.decrypt(encrypted)
        return self.new_manager.encrypt(plaintext)

    def rotate_dict(
        self,
        data: Dict[str, Any],
        fields: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Re-encrypt dictionary fields with new key."""
        decrypted = self.old_manager.decrypt_dict(data, fields)
        return self.new_manager.encrypt_dict(decrypted, fields)


class SecureCompare:
    """Constant-time comparison to prevent timing attacks."""

    @staticmethod
    def compare(a: Union[str, bytes], b: Union[str, bytes]) -> bool:
        """
        Compare two values in constant time.
        
        Args:
            a: First value
            b: Second value
            
        Returns:
            True if values are equal
        """
        if isinstance(a, str):
            a = a.encode()
        if isinstance(b, str):
            b = b.encode()
            
        return secrets.compare_digest(a, b)

    @staticmethod
    def secure_hash(data: Union[str, bytes]) -> str:
        """
        Create a SHA-256 hash of data.
        
        Args:
            data: Data to hash
            
        Returns:
            Hex-encoded hash
        """
        if isinstance(data, str):
            data = data.encode()
        return hashlib.sha256(data).hexdigest()
