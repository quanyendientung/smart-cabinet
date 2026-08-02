"""
Authentication Session Entity

Represents an active user authentication session.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import uuid

from domain.enums.auth_mode import AuthMode
from domain.enums.auth_result import AuthResult
from domain.enums.system_state import SystemState


@dataclass
class SessionState:
    """Enum-like class for session states."""
    PENDING = "pending"
    AUTHENTICATING = "authenticating"
    RFID_VERIFIED = "rfid_verified"
    FACE_VERIFIED = "face_verified"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


@dataclass
class AuthenticationSession:
    """
    Represents an active user authentication session.
    
    Sessions track the authentication flow, including verification
    of credentials, liveness detection, and authorization.
    
    Attributes:
        session_id: Unique session identifier
        user_id: ID of the user being authenticated
        start_time: Session start timestamp
        end_time: Session end timestamp (if completed)
        state: Current session state
        auth_mode: Authentication mode being used
        rfid_verified: Whether RFID was verified
        face_verified: Whether face was verified
        password_verified: Whether password was verified
        similarity_score: Face similarity score (0-1)
        liveness_score: Liveness detection score (0-1)
        error_message: Error message if authentication failed
        result: Final authentication result
        ip_address: Client IP (for audit)
        device_id: Cabinet device ID
    """
    
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    state: str = SessionState.PENDING
    auth_mode: AuthMode = AuthMode.RFID_FACE
    
    # Verification flags
    rfid_verified: bool = False
    face_verified: bool = False
    password_verified: bool = False
    
    # Scores
    similarity_score: Optional[float] = None
    liveness_score: Optional[float] = None
    
    # Result
    error_message: Optional[str] = None
    result: AuthResult = AuthResult.FAILED
    
    # Context
    ip_address: Optional[str] = None
    device_id: str = "CABINET-001"
    
    # Timeout settings
    timeout_seconds: int = 30
    
    def is_active(self) -> bool:
        """Check if session is still active."""
        return self.state in {SessionState.PENDING, SessionState.AUTHENTICATING}
    
    def is_completed(self) -> bool:
        """Check if session has completed."""
        return self.state in {SessionState.COMPLETED, SessionState.FAILED}
    
    def is_successful(self) -> bool:
        """Check if authentication was successful."""
        return self.result == AuthResult.SUCCESS
    
    def is_expired(self) -> bool:
        """Check if session has timed out."""
        if self.state == SessionState.EXPIRED:
            return True
        elapsed = (datetime.now() - self.start_time).total_seconds()
        return elapsed > self.timeout_seconds
    
    def mark_rfid_verified(self) -> None:
        """Mark RFID as verified."""
        self.rfid_verified = True
        self.state = SessionState.RFID_VERIFIED
    
    def mark_face_verified(self, similarity: float, liveness: float) -> None:
        """Mark face as verified with scores."""
        self.similarity_score = similarity
        self.liveness_score = liveness
        self.face_verified = True
        self.state = SessionState.FACE_VERIFIED
    
    def mark_password_verified(self) -> None:
        """Mark password as verified."""
        self.password_verified = True
    
    def complete(self, result: AuthResult, error_message: Optional[str] = None) -> None:
        """Mark session as completed with result."""
        self.result = result
        self.error_message = error_message
        self.end_time = datetime.now()
        
        if result == AuthResult.SUCCESS:
            self.state = SessionState.COMPLETED
        else:
            self.state = SessionState.FAILED
    
    def expire(self) -> None:
        """Mark session as expired."""
        self.result = AuthResult.SESSION_EXPIRED
        self.end_time = datetime.now()
        self.state = SessionState.EXPIRED
    
    def cancel(self) -> None:
        """Cancel the session."""
        self.result = AuthResult.CANCELLED
        self.end_time = datetime.now()
        self.state = SessionState.CANCELLED
    
    def get_duration(self) -> float:
        """Get session duration in seconds."""
        if self.end_time is None:
            return (datetime.now() - self.start_time).total_seconds()
        return (self.end_time - self.start_time).total_seconds()
    
    def is_multi_factor_complete(self) -> bool:
        """Check if all required factors have been verified."""
        if self.auth_mode.requires_rfid() and not self.rfid_verified:
            return False
        if self.auth_mode.requires_face() and not self.face_verified:
            return False
        if self.auth_mode.requires_password() and not self.password_verified:
            return False
        return True
    
    def get_verification_summary(self) -> dict:
        """Get summary of verifications performed."""
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "auth_mode": self.auth_mode.name,
            "rfid_verified": self.rfid_verified,
            "face_verified": self.face_verified,
            "password_verified": self.password_verified,
            "similarity_score": self.similarity_score,
            "liveness_score": self.liveness_score,
            "result": self.result.name,
            "duration": self.get_duration(),
        }
