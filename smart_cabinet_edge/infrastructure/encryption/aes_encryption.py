"""
AES Encryption Service

Provides AES-256-GCM encryption for sensitive data.
"""

import os
import base64
import hashlib
import logging
from typing import Optional, Tuple

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.backends import default_backend
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False


logger = logging.getLogger(__name__)


class AESEncryption:
    """
    AES-256-GCM encryption service.
    
    Provides authenticated encryption for storing sensitive data
    like face embeddings in the database.
    """
    
    KEY_SIZE = 32  # 256 bits
    IV_SIZE = 12   # 96 bits for GCM
    TAG_SIZE = 16  # 128 bits
    
    def __init__(self, master_key: Optional[str] = None):
        """
        Initialize encryption service.
        
        Args:
            master_key: Master encryption key (base64 encoded or hex string)
        """
        if not CRYPTO_AVAILABLE:
            raise RuntimeError("cryptography library not available")
        
        self._master_key = self._derive_key(master_key) if master_key else self._generate_key()
        self._aesgcm = AESGCM(self._master_key)
    
    @staticmethod
    def _generate_key() -> bytes:
        """Generate a new random key."""
        return os.urandom(AESEncryption.KEY_SIZE)
    
    @staticmethod
    def _derive_key(password: str, salt: Optional[bytes] = None) -> bytes:
        """
        Derive key from password using PBKDF2.
        
        Args:
            password: Password to derive from
            salt: Salt for key derivation (generated if not provided)
            
        Returns:
            Derived key bytes
        """
        if salt is None:
            salt = os.urandom(16)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=AESEncryption.KEY_SIZE,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        
        return kdf.derive(password.encode())
    
    @staticmethod
    def generate_key() -> str:
        """
        Generate a new encryption key.
        
        Returns:
            Base64 encoded key string
        """
        key = os.urandom(AESEncryption.KEY_SIZE)
        return base64.b64encode(key).decode()
    
    def encrypt(self, plaintext: bytes) -> Tuple[bytes, bytes]:
        """
        Encrypt data using AES-256-GCM.
        
        Args:
            plaintext: Data to encrypt
            
        Returns:
            Tuple of (ciphertext with tag, IV)
        """
        iv = os.urandom(self.IV_SIZE)
        ciphertext = self._aesgcm.encrypt(iv, plaintext, None)
        return ciphertext, iv
    
    def decrypt(self, ciphertext: bytes, iv: bytes) -> bytes:
        """
        Decrypt data using AES-256-GCM.
        
        Args:
            ciphertext: Encrypted data with authentication tag
            iv: Initialization vector used for encryption
            
        Returns:
            Decrypted plaintext
        """
        return self._aesgcm.decrypt(iv, ciphertext, None)
    
    def encrypt_string(self, data: str) -> Tuple[str, str]:
        """
        Encrypt a string.
        
        Args:
            data: String to encrypt
            
        Returns:
            Tuple of (base64 ciphertext, base64 IV)
        """
        ciphertext, iv = self.encrypt(data.encode("utf-8"))
        return (
            base64.b64encode(ciphertext).decode(),
            base64.b64encode(iv).decode()
        )
    
    def decrypt_string(self, ciphertext_b64: str, iv_b64: str) -> str:
        """
        Decrypt a string.
        
        Args:
            ciphertext_b64: Base64 encoded ciphertext
            iv_b64: Base64 encoded IV
            
        Returns:
            Decrypted string
        """
        ciphertext = base64.b64decode(ciphertext_b64)
        iv = base64.b64decode(iv_b64)
        plaintext = self.decrypt(ciphertext, iv)
        return plaintext.decode("utf-8")
    
    def hash_sha256(self, data: bytes) -> str:
        """
        Create SHA-256 hash of data.
        
        Args:
            data: Data to hash
            
        Returns:
            Hex-encoded hash
        """
        return hashlib.sha256(data).hexdigest()
    
    def hash_password(self, password: str) -> str:
        """
        Hash a password using PBKDF2-SHA256.
        
        Args:
            password: Password to hash
            
        Returns:
            Salt:hash format string
        """
        salt = os.urandom(16)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        key = kdf.derive(password.encode())
        
        return f"{base64.b64encode(salt).decode()}:{base64.b64encode(key).decode()}"
    
    def verify_password(self, password: str, stored_hash: str) -> bool:
        """
        Verify a password against stored hash.
        
        Args:
            password: Password to verify
            stored_hash: Stored salt:hash string
            
        Returns:
            True if password matches
        """
        try:
            salt_b64, key_b64 = stored_hash.split(":")
            salt = base64.b64decode(salt_b64)
            expected_key = base64.b64decode(key_b64)
            
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
                backend=default_backend()
            )
            actual_key = kdf.derive(password.encode())
            
            return actual_key == expected_key
            
        except Exception as e:
            logger.warning(f"Password verification error: {e}")
            return False
    
    @staticmethod
    def get_version() -> str:
        """Get encryption library version info."""
        if CRYPTO_AVAILABLE:
            return "cryptography available"
        return "cryptography NOT available"
