"""Infrastructure database models - Inventory."""

from datetime import date, datetime
from sqlalchemy import Column, String, Integer, Date, DateTime, Boolean, ForeignKey, Numeric
from sqlalchemy.orm import relationship

from app.core.database import Base


class Inventory(Base):
    """Inventory model for medication stock management (infrastructure layer)."""

    __tablename__ = "infrastructure_inventory"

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
    bin_location = Column(String(50))

    # Status
    is_active = Column(Boolean, default=True)
    is_reserved = Column(Boolean, default=False)

    # Cost tracking
    unit_cost = Column(Numeric(10, 2), default=0)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    last_restocked_at = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<InfrastructureInventory {self.medication_id}: {self.quantity} units in {self.bin_location}>"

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
