"""
Medication Bin Entity

Represents a medication storage bin/drawer in the cabinet.
"""

from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Optional

from domain.enums.controlled_level import ControlledLevel
from domain.enums.bin_state import BinState


@dataclass
class MedicationBin:
    """
    Represents a medication storage bin/drawer in the Smart Cabinet.
    
    Each bin contains medications and tracks inventory, expiration,
    and access state.
    
    Attributes:
        bin_id: Unique identifier for the bin
        cabinet_id: ID of the cabinet this bin belongs to
        drug_code: Medication code (e.g., NDC, RxNorm)
        drug_name: Human-readable medication name
        quantity: Current quantity in bin
        max_quantity: Maximum capacity
        controlled_level: Control level for this medication
        expiration_date: Medication expiration date
        lock_state: Current state of the bin lock
        relay_channel: GPIO relay channel for this bin
        lot_number: Current lot/batch number
        min_quantity: Minimum threshold for low-stock alert
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """
    
    bin_id: str
    cabinet_id: str
    drug_code: str
    drug_name: str
    quantity: int
    max_quantity: int
    relay_channel: int
    controlled_level: ControlledLevel = ControlledLevel.NONE
    expiration_date: Optional[date] = None
    lot_number: Optional[str] = None
    lock_state: BinState = BinState.LOCKED
    min_quantity: int = 5
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # Additional metadata
    manufacturer: Optional[str] = None
    storage_requirements: Optional[str] = None
    
    def __post_init__(self):
        """Validate the bin entity after initialization."""
        if not self.bin_id:
            raise ValueError("bin_id is required")
        if not self.cabinet_id:
            raise ValueError("cabinet_id is required")
        if self.quantity < 0:
            raise ValueError("quantity cannot be negative")
        if self.quantity > self.max_quantity:
            raise ValueError("quantity cannot exceed max_quantity")
    
    def is_empty(self) -> bool:
        """Check if bin is empty."""
        return self.quantity <= 0
    
    def is_low_stock(self) -> bool:
        """Check if bin is below minimum quantity threshold."""
        return self.quantity <= self.min_quantity
    
    def is_expired(self) -> bool:
        """Check if medication is expired."""
        if self.expiration_date is None:
            return False
        return date.today() > self.expiration_date
    
    def is_expiring_soon(self, days: int = 30) -> bool:
        """Check if medication is expiring within the given days."""
        if self.expiration_date is None:
            return False
        from datetime import timedelta
        return date.today() + timedelta(days=days) > self.expiration_date
    
    def can_dispense(self, requested_quantity: int = 1) -> bool:
        """Check if the requested quantity can be dispensed."""
        if self.quantity < requested_quantity:
            return False
        if self.is_expired():
            return False
        if self.lock_state not in {BinState.UNLOCKED, BinState.OPEN}:
            return False
        return True
    
    def dispense(self, quantity: int) -> None:
        """Remove quantity from bin (caller should validate can_dispense first)."""
        if quantity > self.quantity:
            raise ValueError(f"Cannot dispense {quantity}, only {self.quantity} available")
        self.quantity -= quantity
        self.updated_at = datetime.now()
        
        if self.quantity == 0:
            self.lock_state = BinState.EMPTY
    
    def restock(self, quantity: int) -> None:
        """Add quantity to bin."""
        new_quantity = self.quantity + quantity
        if new_quantity > self.max_quantity:
            raise ValueError(f"Cannot exceed max_quantity of {self.max_quantity}")
        self.quantity = new_quantity
        self.updated_at = datetime.now()
    
    def update_state(self, new_state: BinState) -> None:
        """Update the bin lock state."""
        self.lock_state = new_state
        self.updated_at = datetime.now()
    
    def requires_two_person_rule(self) -> bool:
        """Check if dispensing requires two-person rule."""
        return self.controlled_level.requires_two_person_rule()
    
    def get_stock_percentage(self) -> float:
        """Get stock level as a percentage of max."""
        if self.max_quantity == 0:
            return 0.0
        return (self.quantity / self.max_quantity) * 100
    
    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "bin_id": self.bin_id,
            "cabinet_id": self.cabinet_id,
            "drug_code": self.drug_code,
            "drug_name": self.drug_name,
            "quantity": self.quantity,
            "max_quantity": self.max_quantity,
            "stock_percentage": self.get_stock_percentage(),
            "controlled_level": self.controlled_level.name,
            "expiration_date": self.expiration_date.isoformat() if self.expiration_date else None,
            "lot_number": self.lot_number,
            "lock_state": self.lock_state.name,
            "relay_channel": self.relay_channel,
            "is_expired": self.is_expired(),
            "is_low_stock": self.is_low_stock(),
        }
