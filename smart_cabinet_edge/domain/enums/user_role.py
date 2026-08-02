"""
User Role Enumeration

Defines the roles and permissions for system users.
"""

from enum import Enum, auto
from typing import Set


class UserRole(Enum):
    """
    Represents user roles with associated permissions.
    
    Roles follow the principle of least privilege, where users
    only have access to the functions necessary for their job.
    """
    
    NURSE = auto()
    """Can dispense medications and view patient orders."""
    
    DOCTOR = auto()
    """Can authorize controlled substances and view all orders."""
    
    PHARMACIST = auto()
    """Can restock medications and manage inventory."""
    
    BIOMEDICAL_ENGINEER = auto()
    """Can perform maintenance and calibration."""
    
    ADMINISTRATOR = auto()
    """Can manage users, roles, and system configuration."""
    
    MAINTENANCE = auto()
    """Can perform hardware diagnostics (limited)."""
    
    def get_permissions(self) -> Set[str]:
        """Get the set of permissions for this role."""
        permissions = {
            "view_orders",
            "dispense",
        }
        
        match self:
            case UserRole.NURSE:
                permissions.update({
                    "view_patients",
                })
            case UserRole.DOCTOR:
                permissions.update({
                    "view_patients",
                    "authorize_controlled",
                    "override_restrictions",
                })
            case UserRole.PHARMACIST:
                permissions.update({
                    "restock",
                    "adjust_inventory",
                    "view_reports",
                    "authorize_controlled",
                })
            case UserRole.BIOMEDICAL_ENGINEER:
                permissions.update({
                    "maintenance",
                    "calibrate",
                    "view_logs",
                    "update_firmware",
                })
            case UserRole.ADMINISTRATOR:
                permissions.update({
                    "manage_users",
                    "manage_roles",
                    "view_logs",
                    "configure_system",
                    "restock",
                })
            case UserRole.MAINTENANCE:
                permissions.update({
                    "view_logs",
                })
        
        return permissions
    
    def can_authorize_controlled(self) -> bool:
        """Check if this role can authorize controlled substance dispensing."""
        return self in {UserRole.DOCTOR, UserRole.PHARMACIST, UserRole.ADMINISTRATOR}
    
    def can_restock(self) -> bool:
        """Check if this role can perform restocking operations."""
        return self in {UserRole.PHARMACIST, UserRole.ADMINISTRATOR}
    
    def can_maintain(self) -> bool:
        """Check if this role can perform maintenance operations."""
        return self in {UserRole.BIOMEDICAL_ENGINEER}
    
    def can_manage_users(self) -> bool:
        """Check if this role can manage users."""
        return self == UserRole.ADMINISTRATOR
