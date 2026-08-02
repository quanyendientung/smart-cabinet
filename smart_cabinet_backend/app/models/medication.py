"""Medication model."""

from datetime import datetime
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Float, Enum as SQLEnum, Text
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class ControlledLevel(str, enum.Enum):
    NONE = "none"
    SCHEDULE_V = "schedule_5"
    SCHEDULE_IV = "schedule_4"
    SCHEDULE_III = "schedule_3"
    SCHEDULE_II = "schedule_2"
    SCHEDULE_I = "schedule_1"


class Medication(Base):
    """Medication model for drug database."""
    
    __tablename__ = "medications"

    id = Column(String(36), primary_key=True, index=True)
    drug_code = Column(String(50), unique=True, index=True, nullable=False)
    drug_name = Column(String(200), nullable=False)
    generic_name = Column(String(200))
    manufacturer = Column(String(200))
    dosage_form = Column(String(100))
    strength = Column(String(100))
    controlled_level = Column(SQLEnum(ControlledLevel), default=ControlledLevel.NONE)
    controlled_substance = Column(Boolean, default=False)  # For quick lookup
    drug_class = Column(String(100))  # e.g., "antibiotic", "analgesic"
    requires_refrigeration = Column(Boolean, default=False)
    stock_quantity = Column(Integer, default=0)
    min_quantity = Column(Integer, default=0)
    unit_of_measure = Column(String(50), default="unit")
    unit_cost = Column(Float, default=0.0)  # Cost per unit
    barcode = Column(String(100), unique=True)
    ndc_code = Column(String(50))  # National Drug Code
    description = Column(Text)
    warnings = Column(Text)
    side_effects = Column(Text)
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships - Medication has many-to-many through OrderItem
    inventory_items = relationship("Inventory", back_populates="medication")

    def __repr__(self) -> str:
        return f"<Medication {self.drug_name}>"
