"""
Audit Repository Interface

Abstract interface for immutable audit log access.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional

from domain.entities.audit_record import AuditRecord


class IAuditRepository(ABC):
    """
    Abstract repository interface for audit log access.
    
    Audit records are immutable - only append operations are allowed.
    The repository ensures integrity through hash chain verification.
    """
    
    @abstractmethod
    def append(self, record: AuditRecord) -> None:
        """
        Append a new audit record.
        
        This is the only write operation allowed on audit records.
        
        Args:
            record: The audit record to append
        """
        pass
    
    @abstractmethod
    def get_all(self) -> List[AuditRecord]:
        """
        Get all audit records in chronological order.
        
        Returns:
            List of all audit records
        """
        pass
    
    @abstractmethod
    def get_by_id(self, log_id: int) -> Optional[AuditRecord]:
        """
        Get an audit record by its ID.
        
        Args:
            log_id: The log record ID
            
        Returns:
            AuditRecord if found
        """
        pass
    
    @abstractmethod
    def get_by_operator(self, operator_id: str) -> List[AuditRecord]:
        """
        Get all audit records for a specific operator.
        
        Args:
            operator_id: The operator's user ID
            
        Returns:
            List of audit records for the operator
        """
        pass
    
    @abstractmethod
    def get_by_action(self, action: str) -> List[AuditRecord]:
        """
        Get all audit records for a specific action type.
        
        Args:
            action: The action type
            
        Returns:
            List of audit records with the action
        """
        pass
    
    @abstractmethod
    def get_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[AuditRecord]:
        """
        Get audit records within a date range.
        
        Args:
            start_date: Start of the range
            end_date: End of the range
            
        Returns:
            List of audit records in the range
        """
        pass
    
    @abstractmethod
    def get_recent(self, limit: int = 100) -> List[AuditRecord]:
        """
        Get the most recent audit records.
        
        Args:
            limit: Maximum number of records to return
            
        Returns:
            List of recent audit records
        """
        pass
    
    @abstractmethod
    def verify_integrity(self) -> bool:
        """
        Verify the integrity of the entire audit chain.
        
        Returns:
            True if the hash chain is valid
        """
        pass
    
    @abstractmethod
    def get_genesis_hash(self) -> str:
        """
        Get the genesis hash for chain initialization.
        
        Returns:
            The genesis hash string
        """
        pass
    
    @abstractmethod
    def get_last_record(self) -> Optional[AuditRecord]:
        """
        Get the most recent audit record.
        
        Returns:
            The last audit record, or None if empty
        """
        pass
    
    @abstractmethod
    def count(self) -> int:
        """
        Get the total number of audit records.
        
        Returns:
            Number of audit records
        """
        pass
