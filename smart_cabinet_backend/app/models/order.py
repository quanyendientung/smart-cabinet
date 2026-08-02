"""Order database models (updated with OrderItem)."""

from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Boolean, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class OrderStatus(str, enum.Enum):
    """Status of a medication order."""
    PENDING = "pending"
    APPROVED = "approved"
    IN_PROGRESS = "in_progress"
    PARTIALLY_DISPENSED = "partially_dispensed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class OrderPriority(str, enum.Enum):
    """Priority of a medication order."""
    ROUTINE = "routine"
    URGENT = "urgent"
    STAT = "stat"  # Immediately
    PRN = "prn"  # As needed


class MedicationOrder(Base):
    """Medication order model."""

    __tablename__ = "orders"

    id = Column(String(36), primary_key=True)
    
    # Order identification
    order_number = Column(String(50), unique=True, nullable=False, index=True)
    external_order_id = Column(String(100), nullable=True)  # From HIS
    
    # Patient reference
    patient_id = Column(String(36), ForeignKey("patients.id"), nullable=False)
    
    # Prescriber
    prescriber_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    prescriber_name = Column(String(200), nullable=True)  # Fallback if user not found
    prescriber_npi = Column(String(20), nullable=True)  # National Provider Identifier
    
    # Order details
    diagnosis = Column(Text)
    notes = Column(Text)
    
    # Status
    status = Column(SQLEnum(OrderStatus), default=OrderStatus.PENDING, nullable=False)
    priority = Column(SQLEnum(OrderPriority), default=OrderPriority.ROUTINE, nullable=False)
    
    # Two-person rule for controlled substances
    two_person_required = Column(Boolean, default=False)
    
    # Timing
    order_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    discontinue_date = Column(DateTime, nullable=True)
    
    # Maximum doses allowed
    max_doses = Column(Integer, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    patient = relationship("Patient", back_populates="orders")
    prescriber = relationship("User", foreign_keys=[prescriber_id])
    order_items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    dispense_events = relationship("DispenseEvent", back_populates="order")

    def __repr__(self):
        return f"<Order {self.order_number}: {self.status.value}>"


class OrderItem(Base):
    """Individual item within a medication order."""

    __tablename__ = "order_items"

    id = Column(String(36), primary_key=True)
    
    # Order reference
    order_id = Column(String(36), ForeignKey("orders.id"), nullable=False)
    
    # Medication reference
    medication_id = Column(String(36), ForeignKey("medications.id"), nullable=False)
    
    # Dosage information
    dosage = Column(String(100), nullable=False)  # e.g., "500mg"
    quantity = Column(Integer, nullable=False)
    quantity_dispensed = Column(Integer, default=0)
    
    # Frequency
    frequency = Column(String(100))  # e.g., "BID" (twice daily), "TID" (three times daily)
    route = Column(String(50))  # e.g., "oral", "IV"
    instructions = Column(Text)
    
    # Timing
    scheduled_time = Column(DateTime, nullable=True)  # When to dispense
    window_start = Column(DateTime, nullable=True)  # Start of administration window
    window_end = Column(DateTime, nullable=True)  # End of administration window
    
    # Status
    is_active = Column(Boolean, default=True)
    is_dispensed = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    order = relationship("MedicationOrder", back_populates="order_items")
    medication = relationship("Medication")

    def __repr__(self):
        return f"<OrderItem {self.medication_id}: {self.quantity}>"

    @property
    def quantity_remaining(self) -> int:
        """Return remaining quantity to dispense."""
        return self.quantity - self.quantity_dispensed

    @property
    def is_complete(self) -> bool:
        """Check if item has been fully dispensed."""
        return self.quantity_dispensed >= self.quantity
