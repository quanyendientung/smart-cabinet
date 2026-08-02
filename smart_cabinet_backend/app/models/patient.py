"""Patient database model."""

from datetime import date, datetime
from sqlalchemy import Column, String, Date, DateTime, Boolean, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Patient(Base):
    """Patient model for medication dispensing."""

    __tablename__ = "patients"

    id = Column(String(36), primary_key=True)
    mrn = Column(String(50), unique=True, nullable=False, index=True)  # Medical Record Number
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    date_of_birth = Column(Date, nullable=False)
    gender = Column(String(20))
    address = Column(Text)
    phone = Column(String(20))
    email = Column(String(100))
    
    # Medical info
    allergies = Column(Text)  # JSON string of allergies
    medical_conditions = Column(Text)  # JSON string of conditions
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    orders = relationship("MedicationOrder", back_populates="patient")
    dispense_events = relationship("DispenseEvent", back_populates="patient")

    def __repr__(self):
        return f"<Patient {self.mrn}: {self.first_name} {self.last_name}>"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
