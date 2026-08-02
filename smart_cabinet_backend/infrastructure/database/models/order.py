"""Infrastructure database models - Order."""

from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class OrderItem(Base):
    """Individual item within a medication order (infrastructure layer)."""

    __tablename__ = "infrastructure_order_items"

    id = Column(String(36), primary_key=True)

    # Order reference
    order_id = Column(String(36), ForeignKey("orders.id"), nullable=False)

    # Medication reference
    medication_id = Column(String(36), ForeignKey("medications.id"), nullable=False)

    # Dosage information
    dosage = Column(String(100), nullable=False)
    quantity = Column(Integer, nullable=False)
    quantity_dispensed = Column(Integer, default=0)

    # Frequency
    frequency = Column(String(100))
    route = Column(String(50))
    instructions = Column(Text)

    # Timing
    scheduled_time = Column(DateTime, nullable=True)
    window_start = Column(DateTime, nullable=True)
    window_end = Column(DateTime, nullable=True)

    # Status
    is_active = Column(Boolean, default=True)
    is_dispensed = Column(Boolean, default=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<InfrastructureOrderItem {self.medication_id}: {self.quantity}>"

    @property
    def quantity_remaining(self) -> int:
        """Return remaining quantity to dispense."""
        return self.quantity - self.quantity_dispensed
