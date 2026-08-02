"""
Inventory Use Case

Handles medication inventory operations.
"""

import logging
from typing import List, Optional
from datetime import datetime

from domain.entities.medication_bin import MedicationBin
from domain.entities.user import User
from domain.entities.audit_record import AuditRecord, AuditAction
from domain.enums.bin_state import BinState
from domain.repositories.bin_repository import IBinRepository
from domain.repositories.audit_repository import IAuditRepository
from domain.services.rbac_policy import RBACPolicy
from application.exceptions import AuthorizationError


logger = logging.getLogger(__name__)


class InventoryUseCase:
    """
    Inventory management use case.
    
    Handles:
    - Stock level queries
    - Restocking operations
    - Inventory alerts
    - Expiration tracking
    """
    
    def __init__(
        self,
        bin_repo: IBinRepository,
        audit_repo: IAuditRepository
    ):
        """
        Initialize inventory use case.
        
        Args:
            bin_repo: Medication bin repository
            audit_repo: Audit repository
        """
        self._bin_repo = bin_repo
        self._audit_repo = audit_repo
        self._rbac = RBACPolicy()
    
    def get_bin(self, bin_id: str) -> Optional[MedicationBin]:
        """
        Get a medication bin by ID.
        
        Args:
            bin_id: Bin ID
            
        Returns:
            MedicationBin or None
        """
        return self._bin_repo.find_by_id(bin_id)
    
    def get_cabinet_inventory(self, cabinet_id: str) -> List[MedicationBin]:
        """
        Get all bins in a cabinet.
        
        Args:
            cabinet_id: Cabinet ID
            
        Returns:
            List of MedicationBin entities
        """
        return self._bin_repo.find_by_cabinet(cabinet_id)
    
    def get_low_stock_bins(self) -> List[MedicationBin]:
        """Get all bins with low stock."""
        return self._bin_repo.find_low_stock()
    
    def get_expiring_medications(self, within_days: int = 30) -> List[MedicationBin]:
        """
        Get medications expiring within specified days.
        
        Args:
            within_days: Days to look ahead
            
        Returns:
            List of expiring bins
        """
        return self._bin_repo.find_expiring(within_days)
    
    def get_expired_medications(self) -> List[MedicationBin]:
        """Get all expired medications."""
        return self._bin_repo.find_expired()
    
    def get_controlled_substances(self) -> List[MedicationBin]:
        """Get all controlled substance bins."""
        return self._bin_repo.find_controlled()
    
    def restock(
        self,
        user: User,
        bin_id: str,
        quantity: int,
        lot_number: Optional[str] = None,
        expiration_date: Optional[str] = None
    ) -> bool:
        """
        Restock a medication bin.
        
        Args:
            user: User performing restock
            bin_id: Bin to restock
            quantity: Quantity to add
            lot_number: Lot/batch number
            expiration_date: New expiration date (ISO format)
            
        Returns:
            True if successful
            
        Raises:
            AuthorizationError: If user cannot restock
        """
        # Check authorization
        allowed, reason = self._rbac.can_restock(user)
        if not allowed:
            raise AuthorizationError(reason)
        
        # Get bin
        bin_entity = self._bin_repo.find_by_id(bin_id)
        if not bin_entity:
            return False
        
        # Restock
        bin_entity.restock(quantity)
        
        # Update metadata if provided
        if lot_number:
            bin_entity.lot_number = lot_number
        if expiration_date:
            from datetime import date
            bin_entity.expiration_date = date.fromisoformat(expiration_date)
        
        # Clear expired/low stock states if applicable
        if bin_entity.quantity > bin_entity.min_quantity:
            if bin_entity.lock_state == BinState.LOW_STOCK:
                bin_entity.update_state(BinState.LOCKED)
        
        # Save
        self._bin_repo.save(bin_entity)
        
        # Audit
        record = AuditRecord(
            operator_id=user.user_id,
            action=AuditAction.DISPENSE_RESTOCK,
            result="SUCCESS",
            details=(
                f"Restocked {quantity} of {bin_entity.drug_name} "
                f"to bin {bin_id}. New quantity: {bin_entity.quantity}"
            )
        )
        self._audit_repo.append(record)
        
        logger.info(f"Restock: {quantity} units to bin {bin_id} by {user.full_name}")
        
        return True
    
    def adjust_inventory(
        self,
        user: User,
        bin_id: str,
        new_quantity: int,
        reason: str
    ) -> bool:
        """
        Adjust inventory to a specific quantity.
        
        Args:
            user: User making adjustment
            bin_id: Bin to adjust
            new_quantity: New quantity
            reason: Reason for adjustment
            
        Returns:
            True if successful
        """
        # Check authorization
        allowed, reason_check = self._rbac.can_restock(user)
        if not allowed:
            raise AuthorizationError(reason_check)
        
        bin_entity = self._bin_repo.find_by_id(bin_id)
        if not bin_entity:
            return False
        
        old_quantity = bin_entity.quantity
        difference = new_quantity - old_quantity
        
        if difference > 0:
            bin_entity.restock(difference)
        elif difference < 0:
            bin_entity.dispense(abs(difference))
        
        self._bin_repo.save(bin_entity)
        
        # Audit
        record = AuditRecord(
            operator_id=user.user_id,
            action=AuditAction.CONFIG_CHANGED,
            result="INVENTORY_ADJUSTED",
            details=(
                f"Inventory adjusted for bin {bin_id}: "
                f"{old_quantity} -> {new_quantity}. Reason: {reason}"
            )
        )
        self._audit_repo.append(record)
        
        return True
    
    def get_inventory_summary(self, cabinet_id: str) -> dict:
        """
        Get inventory summary for a cabinet.
        
        Args:
            cabinet_id: Cabinet ID
            
        Returns:
            Summary dictionary
        """
        bins = self._bin_repo.find_by_cabinet(cabinet_id)
        
        total_items = sum(b.quantity for b in bins)
        low_stock = sum(1 for b in bins if b.is_low_stock())
        expiring_soon = sum(1 for b in bins if b.is_expiring_soon())
        expired = sum(1 for b in bins if b.is_expired())
        
        return {
            "cabinet_id": cabinet_id,
            "total_bins": len(bins),
            "total_items": total_items,
            "low_stock_count": low_stock,
            "expiring_soon_count": expiring_soon,
            "expired_count": expired,
            "requires_attention": low_stock > 0 or expiring_soon > 0 or expired > 0,
        }
