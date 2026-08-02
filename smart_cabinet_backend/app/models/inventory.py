"""Inventory database model."""

from datetime import date, datetime
from sqlalchemy import Column, String, Integer, Date, DateTime, Boolean, ForeignKey, Numeric
from sqlalchemy.orm import relationship

from app.core.database import Base


class Inventory(Base):
    """Inventory model for medication stock management."""

    __tablename__ = "inventory"

    id = Column(String(36), primary_key=True)
    
    # Medication reference
    medication_id = Column(String(36), ForeignKey("medications.id"), nullable=False)
    
    # Device location
    device_id = Column(String(36), ForeignKey("devices.id"), nullable=True)
    
    # Stock information
    quantity = Column(Integer, default=0, nullable=False)
    minimum_quantity = Column(Integer, default=10, nullable=False)
    maximum_quantity = Column(Integer, nullable=True)
    
    # Lot tracking
    lot_number = Column(String(100))
    expiration_date = Column(Date)
    
    # Bin location (physical location in cabinet)
    bin_location = Column(String(50))  # e.g., "A1", "B2", etc.
    
    # Status
    is_active = Column(Boolean, default=True)
    is_reserved = Column(Boolean, default=False)  # Reserved for pending orders
    
    # Cost tracking
    unit_cost = Column(Numeric(10, 2), default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    last_restocked_at = Column(DateTime, nullable=True)

    # Relationships
    medication = relationship("Medication", back_populates="inventory_items")
    device = relationship("Device", back_populates="inventory_items")
    dispense_events = relationship("DispenseEvent", back_populates="inventory")

    def __repr__(self):
        return f"<Inventory {self.medication_id}: {self.quantity} units in {self.bin_location}>"

    @property
    def stock_status(self):
        """Return stock status based on quantity."""
        if self.quantity <= 0:
            return "out_of_stock"
        elif self.quantity <= self.minimum_quantity * 0.5:
            return "critical"
        elif self.quantity <= self.minimum_quantity:
            return "low"
        return "normal"

    def is_expiring_soon(self, days: int = 90) -> bool:
        """Check if medication is expiring within specified days."""
        if not self.expiration_date:
            return False
        return (self.expiration_date - date.today()).days <= days

    @property
    def days_until_expiry(self) -> int | None:
        """Return days until expiration."""
        if not self.expiration_date:
            return None
        return (self.expiration_date - date.today()).days
