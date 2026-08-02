"""
RBAC Policy Service

Implements Role-Based Access Control policies.
"""

from typing import Set

from domain.enums.user_role import UserRole
from domain.enums.controlled_level import ControlledLevel
from domain.entities.user import User
from domain.entities.medication_bin import MedicationBin


class RBACPolicy:
    """
    Role-Based Access Control policy implementation.
    
    This service evaluates whether a user has permission to perform
    specific actions based on their role and the cabinet's state.
    """
    
    @staticmethod
    def can_dispense(user: User, bin_entity: MedicationBin) -> tuple[bool, str]:
        """
        Check if user can dispense from a bin.
        
        Args:
            user: The user attempting to dispense
            bin_entity: The bin to dispense from
            
        Returns:
            Tuple of (allowed, reason)
        """
        # Check if user is active
        if not user.status.can_operate():
            return False, "User account is not active"
        
        # Check if medication is available
        if bin_entity.is_empty():
            return False, "Bin is empty"
        
        if bin_entity.is_expired():
            return False, "Medication is expired"
        
        # Check controlled substance rules
        if bin_entity.controlled_level.is_controlled():
            if not user.can_authorize_controlled:
                return False, "User not authorized for controlled substances"
        
        # Check two-person rule for high-controlled items
        if bin_entity.requires_two_person_rule():
            # Two-person rule is enforced at the dispensing service level
            pass
        
        return True, "Authorized"
    
    @staticmethod
    def can_restock(user: User) -> tuple[bool, str]:
        """
        Check if user can perform restocking operations.
        
        Args:
            user: The user attempting to restock
            
        Returns:
            Tuple of (allowed, reason)
        """
        if not user.status.can_operate():
            return False, "User account is not active"
        
        if not user.role.can_restock():
            return False, f"Role {user.role.name} cannot perform restocking"
        
        return True, "Authorized"
    
    @staticmethod
    def can_maintain(user: User) -> tuple[bool, str]:
        """
        Check if user can perform maintenance.
        
        Args:
            user: The user attempting maintenance
            
        Returns:
            Tuple of (allowed, reason)
        """
        if not user.status.can_operate():
            return False, "User account is not active"
        
        if not user.role.can_maintain():
            return False, f"Role {user.role.name} cannot perform maintenance"
        
        return True, "Authorized"
    
    @staticmethod
    def can_manage_users(user: User) -> tuple[bool, str]:
        """
        Check if user can manage other users.
        
        Args:
            user: The user attempting management
            
        Returns:
            Tuple of (allowed, reason)
        """
        if not user.status.can_operate():
            return False, "User account is not active"
        
        if not user.role.can_manage_users():
            return False, f"Role {user.role.name} cannot manage users"
        
        return True, "Authorized"
    
    @staticmethod
    def can_view_logs(user: User) -> tuple[bool, str]:
        """
        Check if user can view audit logs.
        
        Args:
            user: The user attempting to view logs
            
        Returns:
            Tuple of (allowed, reason)
        """
        if not user.status.can_operate():
            return False, "User account is not active"
        
        if "view_logs" not in user.role.get_permissions():
            return False, f"Role {user.role.name} cannot view logs"
        
        return True, "Authorized"
    
    @staticmethod
    def get_allowed_actions(user: User) -> Set[str]:
        """
        Get all actions allowed for a user.
        
        Args:
            user: The user
            
        Returns:
            Set of allowed action names
        """
        return user.role.get_permissions()
    
    @staticmethod
    def requires_two_person_for_bin(bin_entity: MedicationBin) -> bool:
        """
        Check if a bin requires two-person rule.
        
        Args:
            bin_entity: The bin to check
            
        Returns:
            True if two-person rule is required
        """
        return bin_entity.requires_two_person_rule()
    
    @staticmethod
    def get_minimum_role_for_level(level: ControlledLevel) -> UserRole:
        """
        Get the minimum role required for a control level.
        
        Args:
            level: The controlled substance level
            
        Returns:
            The minimum required role
        """
        if level == ControlledLevel.NONE:
            return UserRole.NURSE
        
        # Schedule V and IV can be authorized by Nurse with additional training
        if level in {ControlledLevel.SCHEDULE_V, ControlledLevel.SCHEDULE_IV}:
            return UserRole.NURSE
        
        # Schedule III and above require Doctor or Pharmacist
        if level in {ControlledLevel.SCHEDULE_III, ControlledLevel.SCHEDULE_II}:
            return UserRole.DOCTOR
        
        # Schedule I requires Pharmacist or Admin
        return UserRole.PHARMACIST
