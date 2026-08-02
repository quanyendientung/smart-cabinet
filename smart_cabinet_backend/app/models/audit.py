"""Audit Log model."""

from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.core.database import Base


class AuditLog(Base):
    """Audit Log model for compliance tracking."""
    
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, index=True)
    event_id = Column(String(36), unique=True, index=True)
    
    user_id = Column(String(36), ForeignKey("users.id"), index=True)
    device_id = Column(String(36), ForeignKey("devices.id"), index=True)
    
    event_type = Column(String(100), nullable=False, index=True)
    severity = Column(String(50), default="INFO")
    details = Column(JSON, default=dict)
    
    ip_address = Column(String(50))
    session_id = Column(String(100), index=True)
    
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    device = relationship("Device", back_populates="audit_logs")

    def __repr__(self) -> str:
        return f"<AuditLog {self.event_type} at {self.timestamp}>"
