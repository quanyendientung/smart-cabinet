"""
Two-Person Rule Service

Enforces dual authorization for controlled substance dispensing.
"""

import logging
from typing import Optional, Tuple
from datetime import datetime, timedelta

from domain.entities.user import User
from domain.entities.audit_record import AuditRecord, AuditAction
from domain.enums.auth_result import AuthResult
from domain.repositories.audit_repository import IAuditRepository
from application.exceptions import TwoPersonRuleError


logger = logging.getLogger(__name__)


class TwoPersonRule:
    """
    Two-Person Rule service.
    
    Requires two authorized users to approve controlled substance dispensing.
    """
    
    # Time window for second person to authenticate
    WINDOW_SECONDS = 60
    
    def __init__(self, audit_repo: IAuditRepository):
        """
        Initialize two-person rule service.
        
        Args:
            audit_repo: Audit repository for tracking
        """
        self._audit_repo = audit_repo
        self._pending_authorizations: dict = {}
    
    def initiate_second_person_flow(
        self,
        first_user: User,
        bin_id: str,
        cabinet_id: str = "CABINET-001"
    ) -> str:
        """
        Start the two-person authorization flow.
        
        Args:
            first_user: First authorized user
            bin_id: Bin requiring authorization
            cabinet_id: Cabinet ID
            
        Returns:
            Authorization token for second user
            
        Raises:
            TwoPersonRuleError: If flow cannot be initiated
        """
        # Verify first user can authorize controlled
        if not first_user.can_authorize_controlled:
            raise TwoPersonRuleError("User not authorized for controlled substances")
        
        # Create authorization token
        token = self._generate_token(first_user.user_id, bin_id)
        
        # Store pending authorization
        self._pending_authorizations[token] = {
            "first_user": first_user,
            "bin_id": bin_id,
            "cabinet_id": cabinet_id,
            "timestamp": datetime.now(),
        }
        
        # Audit
        record = AuditRecord(
            operator_id=first_user.user_id,
            action=AuditAction.TWO_PERSON_START,
            result="INITIATED",
            details=f"Two-person rule initiated for bin {bin_id}"
        )
        self._audit_repo.append(record)
        
        logger.info(f"Two-person flow initiated: {first_user.full_name} -> bin {bin_id}")
        
        return token
    
    def verify_second_user(
        self,
        first_user: User,
        second_user: Optional[User],
        bin_id: str
    ) -> Tuple[bool, str]:
        """
        Verify second user for two-person rule.
        
        Args:
            first_user: First authorized user
            second_user: Second user attempting authorization
            bin_id: Bin ID
            
        Returns:
            Tuple of (authorized, reason)
        """
        # Check if second user provided
        if not second_user:
            return (False, "Second user required")
        
        # Verify different users
        if first_user.user_id == second_user.user_id:
            self._audit_two_person_fail(
                first_user,
                second_user,
                bin_id,
                "Same user attempted twice"
            )
            return (False, "Must be a different person")
        
        # Verify second user can authorize controlled
        if not second_user.can_authorize_controlled:
            self._audit_two_person_fail(
                first_user,
                second_user,
                bin_id,
                "Second user not authorized"
            )
            return (False, "Second user not authorized for controlled substances")
        
        # Verify both users have different roles or both are valid
        # (Some policies require different roles)
        if first_user.role == second_user.role:
            logger.warning(
                f"Two-person with same role: {first_user.role.name}"
            )
            # This is allowed by default, but some hospitals may require different roles
        
        # Audit success
        record = AuditRecord(
            operator_id=second_user.user_id,
            action=AuditAction.TWO_PERSON_SECOND_USER,
            result="APPROVED",
            details=f"Second authorization for bin {bin_id}"
        )
        self._audit_repo.append(record)
        
        record = AuditRecord(
            action=AuditAction.TWO_PERSON_COMPLETED,
            result="SUCCESS",
            details=f"Two-person rule satisfied for bin {bin_id}"
        )
        self._audit_repo.append(record)
        
        logger.info(
            f"Two-person rule satisfied: {first_user.full_name} + {second_user.full_name}"
        )
        
        return (True, "Authorized")
    
    def is_authorization_valid(self, token: str) -> bool:
        """
        Check if an authorization token is still valid.
        
        Args:
            token: Authorization token
            
        Returns:
            True if token is valid and within time window
        """
        if token not in self._pending_authorizations:
            return False
        
        auth = self._pending_authorizations[token]
        elapsed = (datetime.now() - auth["timestamp"]).total_seconds()
        
        if elapsed > self.WINDOW_SECONDS:
            # Clean up expired
            del self._pending_authorizations[token]
            return False
        
        return True
    
    def get_pending_authorization(self, token: str) -> Optional[dict]:
        """Get pending authorization details."""
        return self._pending_authorizations.get(token)
    
    def cancel_authorization(self, token: str, cancelled_by: str) -> bool:
        """
        Cancel a pending authorization.
        
        Args:
            token: Authorization token
            cancelled_by: User canceling
            
        Returns:
            True if canceled
        """
        if token in self._pending_authorizations:
            auth = self._pending_authorizations[token]
            
            record = AuditRecord(
                operator_id=cancelled_by,
                action=AuditAction.TWO_PERSON_FAILED,
                result="CANCELLED",
                details=f"Two-person rule cancelled for bin {auth['bin_id']}"
            )
            self._audit_repo.append(record)
            
            del self._pending_authorizations[token]
            return True
        
        return False
    
    def cleanup_expired(self) -> int:
        """
        Clean up expired pending authorizations.
        
        Returns:
            Number of authorizations cleaned up
        """
        now = datetime.now()
        expired = []
        
        for token, auth in self._pending_authorizations.items():
            elapsed = (now - auth["timestamp"]).total_seconds()
            if elapsed > self.WINDOW_SECONDS:
                expired.append(token)
        
        for token in expired:
            del self._pending_authorizations[token]
        
        return len(expired)
    
    def _generate_token(self, user_id: str, bin_id: str) -> str:
        """Generate authorization token."""
        import hashlib
        data = f"{user_id}:{bin_id}:{datetime.now().isoformat()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def _audit_two_person_fail(
        self,
        first_user: User,
        second_user: User,
        bin_id: str,
        reason: str
    ) -> None:
        """Audit failed two-person attempt."""
        record = AuditRecord(
            operator_id=second_user.user_id if second_user else "UNKNOWN",
            action=AuditAction.TWO_PERSON_FAILED,
            result="FAILED",
            details=f"Two-person rule failed for bin {bin_id}: {reason}"
        )
        self._audit_repo.append(record)
