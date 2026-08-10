"""Device model for Smart Cabinet registration."""

from datetime import datetime
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Float
from sqlalchemy.orm import relationship

from app.core.database import Base


class Device(Base):
    """Device model for Smart Cabinet edge controllers."""
    
    __tablename__ = "devices"

    id = Column(String(36), primary_key=True, index=True)
    device_name = Column(String(200), nullable=False)
    device_type = Column(String(50), default="smart_cabinet")
    firmware_version = Column(String(50))
    hardware_version = Column(String(50))
    location = Column(String(200))
    department = Column(String(100))
    capabilities = Column(String(500))
    is_registered = Column(Boolean, default=False)
    is_online = Column(Boolean, default=False)
    last_heartbeat = Column(DateTime)
    status = Column(String(50), default="pending")

    # Per-device shared secret for cabinet->backend authentication.
    # Stored as a bcrypt hash; the plaintext is never persisted. The
    # ``device_secret_prefix`` holds the last 4 chars of the plaintext
    # purely for support/debug visibility (matching the convention used
    # by most cloud API-key providers). See ``app.core.security`` for
    # the hashing helpers.
    device_secret_hash = Column(String(255), nullable=True)
    device_secret_prefix = Column(String(4), nullable=True)
    
    # System metrics
    uptime_seconds = Column(Integer, default=0)
    cpu_usage = Column(Float, default=0.0)
    memory_usage = Column(Float, default=0.0)
    disk_usage = Column(Float, default=0.0)
    temperature = Column(Float, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    dispense_events = relationship("DispenseEvent", back_populates="device")
    audit_logs = relationship("AuditLog", back_populates="device")
    inventory_items = relationship("Inventory", back_populates="device")

    def __repr__(self) -> str:
        return f"<Device {self.device_name}>"
