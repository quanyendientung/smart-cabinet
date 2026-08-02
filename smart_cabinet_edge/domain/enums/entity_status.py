"""
Entity Status Enumeration

Defines the status values for domain entities.
"""

from enum import Enum, auto


class EntityStatus(Enum):
    """
    Represents the active/inactive status of an entity.
    """
    
    ACTIVE = auto()
    """Entity is active and can perform operations."""
    
    INACTIVE = auto()
    """Entity is inactive and cannot perform operations."""
    
    SUSPENDED = auto()
    """Entity is temporarily suspended."""
    
    PENDING = auto()
    """Entity is pending activation (e.g., new user not yet enrolled)."""
    
    DELETED = auto()
    """Entity has been deleted (soft delete)."""
    
    def can_operate(self) -> bool:
        """Check if the entity can perform operations."""
        return self == EntityStatus.ACTIVE
