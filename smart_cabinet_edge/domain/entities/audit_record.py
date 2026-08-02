"""
Audit Record Entity

Represents an immutable audit log entry.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Any
import hashlib
import json


@dataclass
class AuditRecord:
    """
    Represents an immutable audit log record.
    
    Audit records track all security-relevant events and are chained
    using SHA-256 hashes to ensure immutability.
    
    Attributes:
        log_id: Unique sequential log identifier
        timestamp: When the event occurred
        operator_id: User who performed the action
        action: The action performed
        result: The result of the action
        details: Additional context (JSON string)
        previous_hash: Hash of the previous record
        hash: Hash of this record
        signature: Digital signature (optional)
    """
    
    log_id: Optional[int] = None
    timestamp: datetime = field(default_factory=datetime.now)
    operator_id: Optional[str] = None
    action: str = ""
    result: str = ""
    details: Optional[str] = None
    previous_hash: str = ""
    hash: str = ""
    signature: Optional[str] = None
    
    def __post_init__(self):
        """Calculate hash after initialization."""
        if not self.hash:
            self.calculate_hash()
    
    def calculate_hash(self) -> str:
        """
        Calculate SHA-256 hash of this record.
        
        The hash includes all meaningful fields to ensure integrity.
        """
        hash_data = {
            "log_id": self.log_id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "operator_id": self.operator_id,
            "action": self.action,
            "result": self.result,
            "details": self.details,
            "previous_hash": self.previous_hash,
        }
        
        content = json.dumps(hash_data, sort_keys=True, default=str)
        self.hash = hashlib.sha256(content.encode()).hexdigest()
        return self.hash
    
    def verify_integrity(self) -> bool:
        """Verify that this record's hash is valid."""
        expected_hash = self.calculate_hash()
        return self.hash == expected_hash
    
    def verify_chain(self, previous_record: Optional["AuditRecord"] = None) -> bool:
        """
        Verify chain integrity with previous record.
        
        Args:
            previous_record: The record that should precede this one
            
        Returns:
            True if chain is valid
        """
        # Check hash integrity
        if not self.verify_integrity():
            return False
        
        # Check chain link
        if previous_record is not None:
            if self.previous_hash != previous_record.hash:
                return False
        
        return True
    
    @staticmethod
    def create_genesis() -> "AuditRecord":
        """Create a genesis record with zero hash."""
        record = AuditRecord(
            log_id=0,
            action="SYSTEM_INIT",
            result="GENESIS",
            details="Audit chain initialized",
            previous_hash="0" * 64,
        )
        return record
    
    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "log_id": self.log_id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "operator_id": self.operator_id,
            "action": self.action,
            "result": self.result,
            "details": self.details,
            "previous_hash": self.previous_hash,
            "hash": self.hash,
        }


class AuditAction:
    """Audit action constants."""
    
    # Authentication actions
    AUTH_SUCCESS = "AUTH_SUCCESS"
    AUTH_FAILED = "AUTH_FAILED"
    AUTH_LIVENESS_FAILED = "AUTH_LIVENESS_FAILED"
    AUTH_TIMEOUT = "AUTH_TIMEOUT"
    
    # User management
    USER_LOGIN = "USER_LOGIN"
    USER_LOGOUT = "USER_LOGOUT"
    USER_ENROLLED = "USER_ENROLLED"
    USER_UPDATED = "USER_UPDATED"
    USER_SUSPENDED = "USER_SUSPENDED"
    
    # Dispensing actions
    DISPENSE_STARTED = "DISPENSE_STARTED"
    DISPENSE_COMPLETED = "DISPENSE_COMPLETED"
    DISPENSE_CANCELLED = "DISPENSE_CANCELLED"
    DISPENSE_DENIED = "DISPENSE_DENIED"
    DISPENSE_RESTOCK = "DISPENSE_RESTOCK"
    
    # Two-person rule
    TWO_PERSON_START = "TWO_PERSON_START"
    TWO_PERSON_SECOND_USER = "TWO_PERSON_SECOND_USER"
    TWO_PERSON_COMPLETED = "TWO_PERSON_COMPLETED"
    TWO_PERSON_FAILED = "TWO_PERSON_FAILED"
    
    # Cabinet actions
    DRAWER_UNLOCKED = "DRAWER_UNLOCKED"
    DRAWER_LOCKED = "DRAWER_LOCKED"
    DRAWER_OPEN = "DRAWER_OPEN"
    DRAWER_CLOSE = "DRAWER_CLOSE"
    DRAWER_JAMMED = "DRAWER_JAMMED"
    
    # Security events
    EMERGENCY_OVERRIDE = "EMERGENCY_OVERRIDE"
    UNAUTHORIZED_ACCESS = "UNAUTHORIZED_ACCESS"
    SPOOFING_ATTEMPT = "SPOOFING_ATTEMPT"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    
    # System events
    SYSTEM_STARTUP = "SYSTEM_STARTUP"
    SYSTEM_SHUTDOWN = "SYSTEM_SHUTDOWN"
    SYSTEM_ERROR = "SYSTEM_ERROR"
    CONFIG_CHANGED = "CONFIG_CHANGED"
    FIRMWARE_UPDATED = "FIRMWARE_UPDATED"
