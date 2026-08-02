"""
User Entity

Represents a system user with authentication credentials and roles.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from domain.enums.user_role import UserRole
from domain.enums.entity_status import EntityStatus


@dataclass
class User:
    """
    Represents a user in the Smart Cabinet system.
    
    Users are authenticated personnel who can access the cabinet
    to dispense medications based on their role and permissions.
    
    Attributes:
        user_id: Unique identifier for the user
        employee_code: Hospital employee code
        full_name: User's full name
        role: User's role in the system
        rfid_uid: RFID card UID (optional)
        embedding: Encrypted face recognition embedding (optional)
        password_hash: Hashed password (optional)
        status: Account status
        can_authorize_controlled: Whether user can authorize controlled substances
        created_at: Account creation timestamp
        updated_at: Last update timestamp
    """
    
    user_id: str
    employee_code: str
    full_name: str
    role: UserRole
    status: EntityStatus = EntityStatus.ACTIVE
    rfid_uid: Optional[str] = None
    embedding: Optional[bytes] = None
    password_hash: Optional[str] = None
    can_authorize_controlled: bool = False
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # Enrollment tracking
    is_enrolled_face: bool = False
    is_enrolled_rfid: bool = False
    
    def __post_init__(self):
        """Validate the user entity after initialization."""
        if not self.user_id:
            raise ValueError("user_id is required")
        if not self.employee_code:
            raise ValueError("employee_code is required")
        if not self.full_name:
            raise ValueError("full_name is required")
    
    def can_authenticate(self) -> bool:
        """Check if user can authenticate with current credentials."""
        if self.status != EntityStatus.ACTIVE:
            return False
        return bool(self.rfid_uid or self.embedding or self.password_hash)
    
    def is_fully_enrolled(self) -> bool:
        """Check if user has completed enrollment."""
        return self.is_enrolled_face or self.is_enrolled_rfid
    
    def can_authorize(self, required_level: int = 0) -> bool:
        """Check if user can authorize at the given level."""
        if not self.can_authorize_controlled:
            return required_level == 0
        return True
    
    def has_permission(self, permission: str) -> bool:
        """Check if user has a specific permission."""
        return permission in self.role.get_permissions()
    
    def requires_mfa(self) -> bool:
        """Check if user requires multi-factor authentication."""
        return self.role in {UserRole.PHARMACIST, UserRole.ADMINISTRATOR}
    
    def to_dict(self) -> dict:
        """Convert to dictionary representation (excluding sensitive data)."""
        return {
            "user_id": self.user_id,
            "employee_code": self.employee_code,
            "full_name": self.full_name,
            "role": self.role.name,
            "status": self.status.name,
            "can_authorize_controlled": self.can_authorize_controlled,
            "is_enrolled_face": self.is_enrolled_face,
            "is_enrolled_rfid": self.is_enrolled_rfid,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
