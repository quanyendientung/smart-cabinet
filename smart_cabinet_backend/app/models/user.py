"""User model."""

from datetime import datetime
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Enum as SQLEnum, ForeignKey, Table, JSON
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class UserRole(str, enum.Enum):
    NURSE = "nurse"
    DOCTOR = "doctor"
    PHARMACIST = "pharmacist"
    BIOMEDICAL_ENGINEER = "biomedical_engineer"
    ADMINISTRATOR = "administrator"
    MAINTENANCE = "maintenance"


class EntityStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING = "pending"
    DELETED = "deleted"


class User(Base):
    """User model for healthcare staff."""
    
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, index=True)
    employee_code = Column(String(50), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(200), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.NURSE)
    department = Column(String(100))
    phone = Column(String(50))
    status = Column(SQLEnum(EntityStatus), nullable=False, default=EntityStatus.ACTIVE)
    is_two_person_required = Column(Boolean, default=False)
    can_authorize_controlled = Column(Boolean, default=False)
    controlled_levels = Column(JSON, default=list)
    face_template_ids = Column(JSON, default=list)
    rfid_uid = Column(String(100), unique=True, index=True)

    # ---- MFA (TOTP) ----
    # ``mfa_secret`` is the base32 TOTP seed. It is only ever used
    # server-side to verify codes supplied by the user's authenticator
    # app; the seed itself is never returned to the client after setup.
    # ``mfa_backup_codes`` is a JSON map of ``{code_hash: True|False}``
    # where the value flips to ``True`` after the code has been
    # consumed. Backup codes are returned exactly once, during setup,
    # so the client is responsible for storing them.
    mfa_enabled = Column(Boolean, default=False)
    mfa_secret = Column(String(64), nullable=True)
    mfa_backup_codes = Column(JSON, default=dict)
    mfa_setup_pending_secret = Column(String(64), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime)

    # Relationships
    audit_logs = relationship("AuditLog", back_populates="user")
    dispense_events = relationship(
        "DispenseEvent",
        back_populates="user",
        foreign_keys="DispenseEvent.user_id"
    )

    def __repr__(self) -> str:
        return f"<User {self.username}>"
