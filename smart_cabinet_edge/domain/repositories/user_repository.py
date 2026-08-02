"""
User Repository Interface

Abstract interface for user data access.
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from domain.entities.user import User


class IUserRepository(ABC):
    """
    Abstract repository interface for user data access.
    
    Implementations should handle persistence of User entities
    with appropriate security measures (e.g., encrypted storage).
    """
    
    @abstractmethod
    def find_by_id(self, user_id: str) -> Optional[User]:
        """
        Find a user by their unique ID.
        
        Args:
            user_id: The user's unique identifier
            
        Returns:
            User if found, None otherwise
        """
        pass
    
    @abstractmethod
    def find_by_rfid(self, rfid_uid: str) -> Optional[User]:
        """
        Find a user by their RFID card UID.
        
        Args:
            rfid_uid: The RFID card UID
            
        Returns:
            User if found, None otherwise
        """
        pass
    
    @abstractmethod
    def find_by_employee_code(self, employee_code: str) -> Optional[User]:
        """
        Find a user by their employee code.
        
        Args:
            employee_code: The hospital employee code
            
        Returns:
            User if found, None otherwise
        """
        pass
    
    @abstractmethod
    def find_all(self) -> List[User]:
        """
        Get all users.
        
        Returns:
            List of all users
        """
        pass
    
    @abstractmethod
    def find_by_role(self, role_name: str) -> List[User]:
        """
        Find all users with a specific role.
        
        Args:
            role_name: The role name to filter by
            
        Returns:
            List of users with the specified role
        """
        pass
    
    @abstractmethod
    def save(self, user: User) -> None:
        """
        Save or update a user.
        
        Args:
            user: The user entity to save
        """
        pass
    
    @abstractmethod
    def delete(self, user_id: str) -> None:
        """
        Delete a user (soft delete).
        
        Args:
            user_id: The ID of the user to delete
        """
        pass
    
    @abstractmethod
    def update_embedding(self, user_id: str, embedding: bytes) -> None:
        """
        Update a user's face embedding.
        
        Args:
            user_id: The user's ID
            embedding: The encrypted face embedding
        """
        pass
    
    @abstractmethod
    def exists(self, user_id: str) -> bool:
        """
        Check if a user exists.
        
        Args:
            user_id: The user ID to check
            
        Returns:
            True if user exists
        """
        pass
    
    @abstractmethod
    def count(self) -> int:
        """
        Get the total number of users.
        
        Returns:
            Number of users
        """
        pass
