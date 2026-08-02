"""
Authentication Result Enumeration

Defines the possible outcomes of authentication attempts.
"""

from enum import Enum, auto


class AuthResult(Enum):
    """
    Represents the result of an authentication attempt.
    """
    
    SUCCESS = auto()
    """Authentication successful."""
    
    FAILED = auto()
    """Authentication failed."""
    
    USER_NOT_FOUND = auto()
    """User credentials not found in system."""
    
    INVALID_CREDENTIALS = auto()
    """Credentials provided are invalid."""
    
    SIMILARITY_TOO_LOW = auto()
    """Face similarity below threshold."""
    
    LIVENESS_FAILED = auto()
    """Liveness detection failed - possible spoofing attack."""
    
    UNAUTHORIZED_ROLE = auto()
    """User role not authorized for this operation."""
    
    SESSION_EXPIRED = auto()
    """Authentication session has expired."""
    
    RATE_LIMITED = auto()
    """Too many failed attempts - temporarily locked."""
    
    SYSTEM_DEGRADED = auto()
    """Authentication not available due to system state."""
    
    CANCELLED = auto()
    """Authentication was cancelled by user."""
    
    TIMEOUT = auto()
    """Authentication timed out waiting for input."""
    
    def is_success(self) -> bool:
        """Check if authentication was successful."""
        return self == AuthResult.SUCCESS
    
    def is_failure(self) -> bool:
        """Check if authentication permanently failed."""
        return self in {
            AuthResult.FAILED,
            AuthResult.USER_NOT_FOUND,
            AuthResult.INVALID_CREDENTIALS,
            AuthResult.UNAUTHORIZED_ROLE,
        }
    
    def is_retryable(self) -> bool:
        """Check if user can retry authentication."""
        return self in {
            AuthResult.FAILED,
            AuthResult.SIMILARITY_TOO_LOW,
            AuthResult.TIMEOUT,
            AuthResult.CANCELLED,
        }
    
    def is_security_concern(self) -> bool:
        """Check if this result indicates a potential security issue."""
        return self in {
            AuthResult.LIVENESS_FAILED,
            AuthResult.RATE_LIMITED,
        }
