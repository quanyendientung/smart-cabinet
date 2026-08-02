"""Dispense Event model."""

from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.core.database import Base


class DispenseEvent(Base):
    """Dispense Event model for tracking medication dispensing."""
    
    __tablename__ = "dispense_events"

    id = Column(String(36), primary_key=True, index=True)
    event_id = Column(String(36), unique=True, index=True)
    
    device_id = Column(String(36), ForeignKey("devices.id"), index=True)
    user_id = Column(String(36), ForeignKey("users.id"), index=True)
    secondary_user_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    verified_by_id = Column(String(36), ForeignKey("users.id"), nullable=True)  # For two-person rule
    
    # Patient and medication references (denormalized for reporting)
    patient_id = Column(String(36), ForeignKey("patients.id"), index=True, nullable=True)
    medication_id = Column(String(36), ForeignKey("medications.id"), index=True, nullable=True)
    inventory_id = Column(String(36), ForeignKey("inventory.id"), index=True, nullable=True)
    
    order_id = Column(String(36), ForeignKey("orders.id"), index=True)
    order_item_id = Column(String(36), ForeignKey("order_items.id"), index=True, nullable=True)
    bin_id = Column(String(50), index=True)
    medication_code = Column(String(50))
    
    quantity = Column(Integer, nullable=False)
    lot_number = Column(String(100), nullable=True)
    success = Column(Boolean, default=True)
    failure_reason = Column(String(500))
    
    # Verification flags
    face_verified = Column(Boolean, default=False)
    rfid_verified = Column(Boolean, default=False)
    two_person_verified = Column(Boolean, default=False)
    two_person_timeout = Column(Boolean, default=False)
    
    rfid_tags = Column(JSON, default=list)
    
    # Timestamp for dispensing (different from created_at)
    dispensed_at = Column(DateTime, default=datetime.utcnow, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    synced_at = Column(DateTime)

    # Relationships
    device = relationship("Device", back_populates="dispense_events")
    user = relationship("User", back_populates="dispense_events", foreign_keys=[user_id])
    verified_by_user = relationship("User", foreign_keys=[verified_by_id])
    secondary_user = relationship("User", foreign_keys=[secondary_user_id])
    order = relationship("MedicationOrder", back_populates="dispense_events")
    patient = relationship("Patient", back_populates="dispense_events")
    medication = relationship("Medication", foreign_keys=[medication_id])
    inventory = relationship("Inventory", back_populates="dispense_events")

    def __repr__(self) -> str:
        return f"<DispenseEvent {self.event_id}>"
