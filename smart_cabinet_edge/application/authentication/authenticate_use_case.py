"""
Authentication Use Case

Handles user authentication with face recognition and RFID.
"""

import time
import logging
from typing import Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

from domain.entities.user import User
from domain.entities.authentication_session import AuthenticationSession
from domain.entities.audit_record import AuditRecord, AuditAction
from domain.enums.auth_mode import AuthMode
from domain.enums.auth_result import AuthResult
from domain.enums.user_role import UserRole
from domain.repositories.user_repository import IUserRepository
from domain.repositories.audit_repository import IAuditRepository
from domain.services.rbac_policy import RBACPolicy
from application.exceptions import AuthenticationError, RateLimitError

from hardware.hal_manager import HALManager

logger = logging.getLogger(__name__)


@dataclass
class AuthenticationResult:
    """Result of an authentication attempt."""
    success: bool
    user: Optional[User] = None
    session: Optional[AuthenticationSession] = None
    error_message: Optional[str] = None
    error_code: Optional[str] = None


class AuthenticateUseCase:
    """
    Authentication use case handling face + RFID verification.
    
    Coordinates the authentication workflow:
    1. Read RFID card
    2. Verify face with liveness detection
    3. Evaluate RBAC authorization
    4. Create session and audit log
    """
    
    MAX_FAILED_ATTEMPTS = 5
    RATE_LIMIT_WINDOW = 300  # 5 minutes
    
    def __init__(
        self,
        hal: HALManager,
        user_repo: IUserRepository,
        audit_repo: IAuditRepository,
        similarity_threshold: float = 0.58,
        liveness_threshold: float = 0.85,
        session_timeout: int = 30
    ):
        """
        Initialize authentication use case.
        
        Args:
            hal: Hardware abstraction layer
            user_repo: User repository
            audit_repo: Audit repository
            similarity_threshold: Face similarity threshold (0-1)
            liveness_threshold: Liveness score threshold (0-1)
            session_timeout: Session timeout in seconds
        """
        self._hal = hal
        self._user_repo = user_repo
        self._audit_repo = audit_repo
        self._rbac = RBACPolicy()
        self._similarity_threshold = similarity_threshold
        self._liveness_threshold = liveness_threshold
        self._session_timeout = session_timeout
    
    def authenticate_rfid_only(self, rfid_uid: str) -> AuthenticationResult:
        """
        Authenticate user with RFID only.
        
        Args:
            rfid_uid: RFID card UID
            
        Returns:
            AuthenticationResult
        """
        logger.info(f"RFID authentication attempt for UID: {rfid_uid[:8]}...")
        
        # Check rate limiting
        if self._check_rate_limit(rfid_uid):
            return AuthenticationResult(
                success=False,
                error_message="Too many failed attempts",
                error_code="RATE_LIMITED"
            )
        
        # Create session
        session = AuthenticationSession(
            auth_mode=AuthMode.RFID_ONLY,
            timeout_seconds=self._session_timeout
        )
        
        try:
            # Find user by RFID
            user = self._user_repo.find_by_rfid(rfid_uid)
            
            if not user:
                self._record_failure(session, "User not found")
                return AuthenticationResult(
                    success=False,
                    session=session,
                    error_message="User not found",
                    error_code="USER_NOT_FOUND"
                )
            
            # Check if user can authenticate
            if not user.can_authenticate():
                self._record_failure(session, "User cannot authenticate", user)
                return AuthenticationResult(
                    success=False,
                    user=user,
                    session=session,
                    error_message="User account not active",
                    error_code="USER_INACTIVE"
                )
            
            # Verify face (required for full authentication)
            face_result = self._verify_face()
            if not face_result[0]:
                self._record_failure(session, "Face verification failed", user)
                return AuthenticationResult(
                    success=False,
                    user=user,
                    session=session,
                    error_message=face_result[1],
                    error_code="FACE_FAILED"
                )
            
            similarity, liveness = face_result[0] if face_result else (0.0, 0.0)
            
            # Check thresholds
            if similarity < self._similarity_threshold:
                self._record_failure(session, "Similarity too low", user)
                return AuthenticationResult(
                    success=False,
                    user=user,
                    session=session,
                    error_message="Face similarity too low",
                    error_code="SIMILARITY_LOW"
                )
            
            if liveness < self._liveness_threshold:
                self._record_failure(session, "Liveness failed", user)
                return AuthenticationResult(
                    success=False,
                    user=user,
                    session=session,
                    error_message="Liveness check failed",
                    error_code="LIVENESS_FAILED"
                )
            
            # All verification passed
            session.user_id = user.user_id
            session.mark_face_verified(similarity, liveness)
            session.mark_rfid_verified()
            session.complete(AuthResult.SUCCESS)
            
            # Record success
            self._record_success(session, user)
            
            logger.info(f"Authentication successful for user: {user.full_name}")
            
            return AuthenticationResult(
                success=True,
                user=user,
                session=session
            )
            
        except Exception as e:
            logger.exception(f"Authentication error: {e}")
            session.complete(AuthResult.FAILED, str(e))
            return AuthenticationResult(
                success=False,
                session=session,
                error_message=str(e),
                error_code="AUTH_ERROR"
            )
    
    def authenticate_rfid_face(
        self,
        rfid_uid: str,
        face_embedding: Optional[bytes] = None
    ) -> AuthenticationResult:
        """
        Authenticate with both RFID and face recognition.
        
        Args:
            rfid_uid: RFID card UID
            face_embedding: Face embedding if pre-captured
            
        Returns:
            AuthenticationResult
        """
        # This would be called from the UI with pre-captured face
        # For now, delegate to RFID-only with face verification
        return self.authenticate_rfid_only(rfid_uid)
    
    def _verify_face(self) -> Tuple[Tuple[float, float] | bool, str]:
        """
        Verify face using camera and AI.
        
        Returns:
            Tuple of (success, error_message) or ((similarity, liveness), None)
        """
        camera = self._hal.camera
        if not camera or not camera.is_open():
            return (False, "Camera not available")
        
        # Read frame
        frame = camera.read_frame()
        if frame is None:
            return (False, "Failed to read frame")
        
        # In a real implementation, this would:
        # 1. Detect face using SCRFD
        # 2. Check liveness using MiniFASNet
        # 3. Extract embedding using ArcFace
        # 4. Compare with stored embedding
        
        # For mock mode, return successful verification
        import numpy as np
        
        # Simulated scores (in real impl, these come from AI pipeline)
        similarity = 0.75
        liveness = 0.90
        
        return ((similarity, liveness), None)
    
    def _check_rate_limit(self, identifier: str) -> bool:
        """
        Check if identifier is rate limited.
        
        Args:
            identifier: User RFID or ID
            
        Returns:
            True if rate limited
        """
        # Get recent failed attempts
        recent_failures = self._audit_repo.get_recent(self.MAX_FAILED_ATTEMPTS)
        
        # Count failures for this identifier
        cutoff = time.time() - self.RATE_LIMIT_WINDOW
        failures = [
            r for r in recent_failures
            if r.operator_id == identifier
            and r.action == AuditAction.AUTH_FAILED
            and r.timestamp.timestamp() > cutoff
        ]
        
        return len(failures) >= self.MAX_FAILED_ATTEMPTS
    
    def _record_success(self, session: AuthenticationSession, user: User) -> None:
        """Record successful authentication in audit log."""
        record = AuditRecord(
            operator_id=user.user_id,
            action=AuditAction.AUTH_SUCCESS,
            result="SUCCESS",
            details=f"User {user.full_name} authenticated successfully"
        )
        self._audit_repo.append(record)
    
    def _record_failure(
        self,
        session: AuthenticationSession,
        reason: str,
        user: Optional[User] = None
    ) -> None:
        """Record failed authentication in audit log."""
        operator_id = user.user_id if user else "UNKNOWN"
        
        record = AuditRecord(
            operator_id=operator_id,
            action=AuditAction.AUTH_FAILED,
            result="FAILED",
            details=reason
        )
        self._audit_repo.append(record)
        
        session.complete(AuthResult.FAILED, reason)
    
    def authorize_action(
        self,
        user: User,
        action: str
    ) -> Tuple[bool, str]:
        """
        Authorize an action for a user.
        
        Args:
            user: The user
            action: Action to authorize
            
        Returns:
            Tuple of (allowed, reason)
        """
        if not user.status.can_operate():
            return (False, "User account not active")
        
        permissions = user.role.get_permissions()
        if action in permissions:
            return (True, "Authorized")
        
        return (False, f"Permission denied: {action}")
