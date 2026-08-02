"""
Authentication Mode Enumeration

Defines the available authentication methods.
"""

from enum import Enum, auto
from typing import Set


class AuthMode(Enum):
    """
    Represents the authentication method(s) being used.
    """
    
    RFID_ONLY = auto()
    """Authentication via RFID card only."""
    
    FACE_ONLY = auto()
    """Authentication via face recognition only."""
    
    PASSWORD_ONLY = auto()
    """Authentication via password only."""
    
    RFID_FACE = auto()
    """Multi-factor: RFID + Face recognition."""
    
    RFID_PASSWORD = auto()
    """Multi-factor: RFID + Password."""
    
    FACE_PASSWORD = auto()
    """Multi-factor: Face + Password."""
    
    FULL = auto()
    """Full multi-factor: RFID + Face + Password."""
    
    EMERGENCY = auto()
    """Emergency override - no authentication."""
    
    def is_multi_factor(self) -> bool:
        """Check if this requires multiple authentication factors."""
        return self not in {
            AuthMode.RFID_ONLY,
            AuthMode.FACE_ONLY,
            AuthMode.PASSWORD_ONLY,
            AuthMode.EMERGENCY,
        }
    
    def requires_face(self) -> bool:
        """Check if face recognition is required."""
        return self in {AuthMode.FACE_ONLY, AuthMode.RFID_FACE, AuthMode.FACE_PASSWORD, AuthMode.FULL}
    
    def requires_rfid(self) -> bool:
        """Check if RFID is required."""
        return self in {AuthMode.RFID_ONLY, AuthMode.RFID_FACE, AuthMode.RFID_PASSWORD, AuthMode.FULL}
    
    def requires_password(self) -> bool:
        """Check if password is required."""
        return self in {AuthMode.PASSWORD_ONLY, AuthMode.RFID_PASSWORD, AuthMode.FACE_PASSWORD, AuthMode.FULL}
    
    def is_emergency(self) -> bool:
        """Check if this is emergency authentication."""
        return self == AuthMode.EMERGENCY
    
    @staticmethod
    def get_default_for_role(role: str) -> "AuthMode":
        """Get the default authentication mode for a user role."""
        # Pharmacists and admins require multi-factor
        if role in {"PHARMACIST", "ADMINISTRATOR"}:
            return AuthMode.RFID_FACE
        # Doctors require face + rfid
        if role == "DOCTOR":
            return AuthMode.RFID_FACE
        # Nurses can use rfid only in normal mode
        return AuthMode.RFID_FACE
