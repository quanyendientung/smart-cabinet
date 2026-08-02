"""
Dispense Use Case

Handles medication dispensing operations.
"""

import logging
from typing import Optional, Tuple
from datetime import datetime

from domain.entities.user import User
from domain.entities.medication_bin import MedicationBin
from domain.entities.audit_record import AuditRecord, AuditAction
from domain.enums.bin_state import BinState
from domain.enums.auth_result import AuthResult
from domain.repositories.bin_repository import IBinRepository
from domain.repositories.audit_repository import IAuditRepository
from domain.services.rbac_policy import RBACPolicy
from application.exceptions import AuthorizationError, ValidationError
from application.dispensing.two_person_rule import TwoPersonRule
from hardware.hal_manager import HALManager


logger = logging.getLogger(__name__)


@dataclass
class DispenseResult:
    """Result of a dispensing operation."""
    success: bool
    bin_id: Optional[str] = None
    quantity: int = 0
    error_message: Optional[str] = None


from dataclasses import dataclass


class DispenseUseCase:
    """
    Medication dispensing use case.
    
    Handles the complete dispensing workflow:
    1. Validate authorization
    2. Check bin availability
    3. Verify two-person rule if required
    4. Unlock bin
    5. Update inventory
    6. Audit transaction
    """
    
    def __init__(
        self,
        hal: HALManager,
        bin_repo: IBinRepository,
        audit_repo: IAuditRepository,
        two_person_rule: Optional[TwoPersonRule] = None
    ):
        """
        Initialize dispense use case.
        
        Args:
            hal: Hardware abstraction layer
            bin_repo: Medication bin repository
            audit_repo: Audit repository
            two_person_rule: Two-person rule service
        """
        self._hal = hal
        self._bin_repo = bin_repo
        self._audit_repo = audit_repo
        self._two_person = two_person_rule or TwoPersonRule(audit_repo)
        self._rbac = RBACPolicy()
    
    def dispense(
        self,
        user: User,
        bin_id: str,
        quantity: int = 1,
        second_user: Optional[User] = None
    ) -> DispenseResult:
        """
        Dispense medication from a bin.
        
        Args:
            user: User performing the dispense
            bin_id: Bin to dispense from
            quantity: Quantity to dispense
            second_user: Second user for controlled substances
            
        Returns:
            DispenseResult
        """
        logger.info(f"Dispense request: {user.full_name} -> bin {bin_id}, qty {quantity}")
        
        # Get bin
        bin_entity = self._bin_repo.find_by_id(bin_id)
        if not bin_entity:
            self._audit_deny(user, bin_id, "Bin not found")
            return DispenseResult(
                success=False,
                bin_id=bin_id,
                error_message="Bin not found"
            )
        
        # Check if user can dispense
        allowed, reason = self._rbac.can_dispense(user, bin_entity)
        if not allowed:
            self._audit_deny(user, bin_id, reason)
            return DispenseResult(
                success=False,
                bin_id=bin_id,
                error_message=reason
            )
        
        # Check bin availability
        if not bin_entity.can_dispense(quantity):
            reason = "Bin not available"
            if bin_entity.is_empty():
                reason = "Bin is empty"
            elif bin_entity.is_expired():
                reason = "Medication is expired"
            elif bin_entity.lock_state != BinState.UNLOCKED:
                reason = "Bin is locked"
            
            self._audit_deny(user, bin_id, reason)
            return DispenseResult(
                success=False,
                bin_id=bin_id,
                error_message=reason
            )
        
        # Check two-person rule for controlled substances
        if bin_entity.requires_two_person_rule():
            allowed, reason = self._two_person.verify_second_user(
                first_user=user,
                second_user=second_user,
                bin_id=bin_id
            )
            if not allowed:
                self._audit_deny(user, bin_id, f"Two-person rule: {reason}")
                return DispenseResult(
                    success=False,
                    bin_id=bin_id,
                    error_message=f"Two-person rule required: {reason}"
                )
        
        # Unlock bin
        unlock_success = self._hal.unlock_bin(bin_entity.relay_channel)
        if not unlock_success:
            self._audit_error(user, bin_id, "Failed to unlock bin")
            return DispenseResult(
                success=False,
                bin_id=bin_id,
                error_message="Failed to unlock bin"
            )
        
        # Update bin state
        bin_entity.update_state(BinState.OPEN)
        bin_entity.dispense(quantity)
        self._bin_repo.save(bin_entity)
        self._bin_repo.update_state(bin_id, BinState.UNLOCKED)
        
        # Audit success
        self._audit_dispense(user, bin_entity, quantity)
        
        logger.info(f"Dispense complete: {quantity} units from bin {bin_id}")
        
        return DispenseResult(
            success=True,
            bin_id=bin_id,
            quantity=quantity
        )
    
    def close_bin(self, bin_id: str) -> bool:
        """
        Close and lock a bin after dispensing.
        
        Args:
            bin_id: Bin to close
            
        Returns:
            True if successful
        """
        bin_entity = self._bin_repo.find_by_id(bin_id)
        if not bin_entity:
            return False
        
        # Lock relay
        success = self._hal.lock_bin(bin_entity.relay_channel)
        
        # Update state
        if success:
            bin_entity.update_state(BinState.LOCKED)
            self._bin_repo.save(bin_entity)
            
            # Audit
            record = AuditRecord(
                action=AuditAction.DRAWER_CLOSE,
                result="SUCCESS",
                details=f"Bin {bin_id} closed"
            )
            self._audit_repo.append(record)
        
        return success
    
    def _audit_deny(self, user: User, bin_id: str, reason: str) -> None:
        """Record denied dispensing attempt."""
        record = AuditRecord(
            operator_id=user.user_id,
            action=AuditAction.DISPENSE_DENIED,
            result="DENIED",
            details=f"Bin {bin_id}: {reason}"
        )
        self._audit_repo.append(record)
    
    def _audit_dispense(
        self,
        user: User,
        bin_entity: MedicationBin,
        quantity: int
    ) -> None:
        """Record successful dispensing."""
        record = AuditRecord(
            operator_id=user.user_id,
            action=AuditAction.DISPENSE_COMPLETED,
            result="SUCCESS",
            details=(
                f"Dispensed {quantity} of {bin_entity.drug_name} "
                f"from bin {bin_entity.bin_id}"
            )
        )
        self._audit_repo.append(record)
    
    def _audit_error(self, user: User, bin_id: str, error: str) -> None:
        """Record dispensing error."""
        record = AuditRecord(
            operator_id=user.user_id,
            action=AuditAction.SYSTEM_ERROR,
            result="ERROR",
            details=f"Dispense error - bin {bin_id}: {error}"
        )
        self._audit_repo.append(record)
