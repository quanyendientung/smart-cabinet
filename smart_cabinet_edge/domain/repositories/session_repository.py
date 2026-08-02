"""
Session Repository Interface

Abstract interface for authentication session storage.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional

from domain.entities.authentication_session import AuthenticationSession


class ISessionRepository(ABC):
    """
    Abstract repository interface for authentication session storage.
    
    Sessions track authentication attempts and are used for
    timeout management and audit purposes.
    """
    
    @abstractmethod
    def create(self, session: AuthenticationSession) -> None:
        """
        Create a new session.
        
        Args:
            session: The session to create
        """
        pass
    
    @abstractmethod
    def find_by_id(self, session_id: str) -> Optional[AuthenticationSession]:
        """
        Find a session by its ID.
        
        Args:
            session_id: The session ID
            
        Returns:
            Session if found
        """
        pass
    
    @abstractmethod
    def find_active_by_user(self, user_id: str) -> Optional[AuthenticationSession]:
        """
        Find the active session for a user.
        
        Args:
            user_id: The user ID
            
        Returns:
            Active session if found
        """
        pass
    
    @abstractmethod
    def update(self, session: AuthenticationSession) -> None:
        """
        Update a session.
        
        Args:
            session: The session to update
        """
        pass
    
    @abstractmethod
    def delete(self, session_id: str) -> None:
        """
        Delete a session.
        
        Args:
            session_id: The session ID to delete
        """
        pass
    
    @abstractmethod
    def delete_expired(self, before: datetime) -> int:
        """
        Delete all expired sessions older than the given time.
        
        Args:
            before: Delete sessions that ended before this time
            
        Returns:
            Number of sessions deleted
        """
        pass
    
    @abstractmethod
    def get_recent(self, limit: int = 100) -> List[AuthenticationSession]:
        """
        Get recent sessions.
        
        Args:
            limit: Maximum number to return
            
        Returns:
            List of recent sessions
        """
        pass
    
    @abstractmethod
    def count_failed_recent(self, user_id: str, within_minutes: int = 15) -> int:
        """
        Count failed authentication attempts for a user recently.
        
        Args:
            user_id: The user ID
            within_minutes: Count failures within this time window
            
        Returns:
            Number of recent failed attempts
        """
        pass
    
    @abstractmethod
    def cleanup_old(self, days: int = 7) -> int:
        """
        Clean up old completed sessions.
        
        Args:
            days: Delete sessions older than this many days
            
        Returns:
            Number of sessions deleted
        """
        pass
