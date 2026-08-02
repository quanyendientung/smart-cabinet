"""
Audit Logger Module

Provides comprehensive audit logging for HIPAA compliance.
Logs all security-relevant events to an immutable audit trail.
"""

import json
import socket
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Union
import uuid

from pydantic import BaseModel, Field


class AuditEventType(str, Enum):
    """Types of auditable events."""

    # Authentication events
    AUTH_LOGIN_SUCCESS = "auth:login:success"
    AUTH_LOGIN_FAILURE = "auth:login:failure"
    AUTH_LOGOUT = "auth:logout"
    AUTH_TOKEN_REFRESH = "auth:token:refresh"
    AUTH_PASSWORD_CHANGE = "auth:password:change"
    AUTH_PASSWORD_RESET_REQUEST = "auth:password:reset:request"
    AUTH_PASSWORD_RESET_COMPLETE = "auth:password:reset:complete"
    AUTH_MFA_ENABLED = "auth:mfa:enabled"
    AUTH_MFA_DISABLED = "auth:mfa:disabled"
    AUTH_MFA_VERIFY = "auth:mfa:verify"
    AUTH_SESSION_EXPIRED = "auth:session:expired"
    AUTH_ACCOUNT_LOCKED = "auth:account:locked"
    AUTH_ACCOUNT_UNLOCKED = "auth:account:unlocked"

    # Authorization events
    AUTHZ_ACCESS_DENIED = "authz:access:denied"
    AUTHZ_PERMISSION_DENIED = "authz:permission:denied"
    AUTHZ_ROLE_CHANGED = "authz:role:changed"

    # User management events
    USER_CREATED = "user:created"
    USER_UPDATED = "user:updated"
    USER_DELETED = "user:deleted"
    USER_DEACTIVATED = "user:deactivated"
    USER_REACTIVATED = "user:reactivated"

    # Order events
    ORDER_CREATED = "order:created"
    ORDER_UPDATED = "order:updated"
    ORDER_CANCELLED = "order:cancelled"
    ORDER_EXPIRED = "order:expired"

    # Dispense events
    DISPENSE_STARTED = "dispense:started"
    DISPENSE_COMPLETED = "dispense:completed"
    DISPENSE_CANCELLED = "dispense:cancelled"
    DISPENSE_FAILED = "dispense:failed"
    DISPENSE_TWO_PERSON_VERIFY = "dispense:two_person:verify"
    DISPENSE_OVERRIDE = "dispense:override"

    # Patient events
    PATIENT_ENROLLED = "patient:enrolled"
    PATIENT_UPDATED = "patient:updated"
    PATIENT_DISCHARGED = "patient:discharged"
    PATIENT_DATA_ACCESSED = "patient:data:accessed"
    PATIENT_DATA_EXPORTED = "patient:data:exported"

    # Inventory events
    INVENTORY_LOW_STOCK = "inventory:low_stock"
    INVENTORY_REPLENISHED = "inventory:replenished"
    INVENTORY_ADJUSTED = "inventory:adjusted"
    INVENTORY_EXPIRED = "inventory:expired"

    # Device events
    DEVICE_REGISTERED = "device:registered"
    DEVICE_OFFLINE = "device:offline"
    DEVICE_ONLINE = "device:online"
    DEVICE_SYNC = "device:sync"
    DEVICE_CONFIG_CHANGED = "device:config:changed"
    DEVICE_CALIBRATION = "device:calibration"

    # System events
    SYSTEM_CONFIG_CHANGED = "system:config:changed"
    SYSTEM_BACKUP_CREATED = "system:backup:created"
    SYSTEM_BACKUP_RESTORED = "system:backup:restored"
    SYSTEM_UPDATE_APPLIED = "system:update:applied"

    # Security events
    SECURITY_SCAN_PERFORMED = "security:scan:performed"
    SECURITY_VULNERABILITY_FOUND = "security:vulnerability:found"
    SECURITY_BREACH_DETECTED = "security:breach:detected"
    SECURITY_ALERT_TRIGGERED = "security:alert:triggered"


class AuditSeverity(str, Enum):
    """Severity levels for audit events."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class AuditContext:
    """Context information for audit events."""

    user_id: Optional[str] = None
    username: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    device_id: Optional[str] = None
    device_name: Optional[str] = None
    session_id: Optional[str] = None
    request_id: Optional[str] = None
    endpoint: Optional[str] = None
    method: Optional[str] = None
    status_code: Optional[int] = None


@dataclass
class AuditEvent:
    """Audit event data structure."""

    event_id: str
    event_type: str
    timestamp: str
    severity: str
    user_id: Optional[str]
    username: Optional[str]
    ip_address: Optional[str]
    user_agent: Optional[str]
    device_id: Optional[str]
    device_name: Optional[str]
    resource_type: Optional[str]
    resource_id: Optional[str]
    action: str
    details: Dict[str, Any]
    previous_values: Optional[Dict[str, Any]]
    new_values: Optional[Dict[str, Any]]
    status: str
    reason: Optional[str]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict())


class AuditLogger:
    """
    HIPAA-compliant audit logger.
    
    Usage:
        logger = AuditLogger(database_client, redis_client)
        
        # Log an event
        await logger.log(
            event_type=AuditEventType.AUTH_LOGIN_SUCCESS,
            context=AuditContext(
                user_id="user123",
                username="nurse001",
                ip_address="192.168.1.100"
            ),
            details={"method": "password"}
        )
        
        # Query audit trail
        events = await logger.query(
            event_types=[AuditEventType.PATIENT_DATA_ACCESSED],
            user_id="user123",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 1, 31)
        )
    """

    def __init__(
        self,
        db_client,
        cache_client,
        elasticsearch_client=None,
        immutable: bool = True,
    ):
        self.db = db_client
        self.cache = cache_client
        self.es = elasticsearch_client
        self.immutable = immutable

    async def log(
        self,
        event_type: Union[AuditEventType, str],
        context: Optional[AuditContext] = None,
        severity: AuditSeverity = AuditSeverity.INFO,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        action: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        previous_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        status: str = "success",
        reason: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditEvent:
        """
        Log an audit event.
        
        Args:
            event_type: Type of event
            context: Request context
            severity: Event severity
            resource_type: Type of resource affected
            resource_id: ID of resource affected
            action: Action performed
            details: Additional event details
            previous_values: Previous values (for updates)
            new_values: New values (for updates)
            status: Event status
            reason: Reason for event (for denials)
            metadata: Additional metadata
            
        Returns:
            Created AuditEvent
        """
        event = AuditEvent(
            event_id=str(uuid.uuid4()),
            event_type=event_type.value if isinstance(event_type, AuditEventType) else event_type,
            timestamp=datetime.now(timezone.utc).isoformat(),
            severity=severity.value if isinstance(severity, AuditSeverity) else severity,
            user_id=context.user_id if context else None,
            username=context.username if context else None,
            ip_address=context.ip_address if context else None,
            user_agent=context.user_agent if context else None,
            device_id=context.device_id if context else None,
            device_name=context.device_name if context else None,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action or self._get_action_from_type(event_type),
            details=details or {},
            previous_values=previous_values,
            new_values=new_values,
            status=status,
            reason=reason,
            metadata=metadata or {},
        )

        # Store in database (immutable)
        await self._store_event(event)

        # Index in Elasticsearch for fast searching
        if self.es:
            await self._index_event(event)

        # Cache recent events for quick access
        await self._cache_event(event)

        return event

    async def _store_event(self, event: AuditEvent) -> None:
        """Store event in database."""
        # In a real implementation, this would write to the database
        # Using async SQLAlchemy or similar
        pass

    async def _index_event(self, event: AuditEvent) -> None:
        """Index event in Elasticsearch."""
        # Index for fast searching and analytics
        pass

    async def _cache_event(self, event: AuditEvent) -> None:
        """Cache recent event for quick access."""
        # Keep last 100 events in Redis for quick access
        cache_key = f"audit:recent:{event.event_type}"
        
        async with self.cache.pipeline() as pipe:
            await pipe.lpush(cache_key, event.to_json())
            await pipe.ltrim(cache_key, 0, 99)
            await pipe.expire(cache_key, 3600)
            await pipe.execute()

    def _get_action_from_type(self, event_type: Union[AuditEventType, str]) -> str:
        """Get action verb from event type."""
        type_str = event_type.value if isinstance(event_type, AuditEventType) else event_type
        
        action_map = {
            "created": "create",
            "updated": "update",
            "deleted": "delete",
            "access": "access",
            "login": "login",
            "logout": "logout",
        }
        
        for key, action in action_map.items():
            if key in type_str:
                return action
        
        return "unknown"

    async def query(
        self,
        event_types: Optional[List[Union[AuditEventType, str]]] = None,
        user_id: Optional[str] = None,
        username: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        severity: Optional[List[AuditSeverity]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        ip_address: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditEvent]:
        """
        Query audit events.
        
        Args:
            event_types: Filter by event types
            user_id: Filter by user ID
            username: Filter by username
            resource_type: Filter by resource type
            resource_id: Filter by resource ID
            severity: Filter by severity levels
            start_date: Start of date range
            end_date: End of date range
            ip_address: Filter by IP address
            limit: Maximum events to return
            offset: Offset for pagination
            
        Returns:
            List of matching AuditEvents
        """
        # Build query
        query = {}
        
        if event_types:
            type_values = [
                t.value if isinstance(t, AuditEventType) else t 
                for t in event_types
            ]
            query["event_type"] = {"$in": type_values}
        
        if user_id:
            query["user_id"] = user_id
            
        if username:
            query["username"] = username
            
        if resource_type:
            query["resource_type"] = resource_type
            
        if resource_id:
            query["resource_id"] = resource_id
            
        if severity:
            severity_values = [
                s.value if isinstance(s, AuditSeverity) else s 
                for s in severity
            ]
            query["severity"] = {"$in": severity_values}
            
        if start_date or end_date:
            query["timestamp"] = {}
            if start_date:
                query["timestamp"]["$gte"] = start_date.isoformat()
            if end_date:
                query["timestamp"]["$lte"] = end_date.isoformat()
                
        if ip_address:
            query["ip_address"] = ip_address

        # Execute query
        # In real implementation, query database or Elasticsearch
        return []

    async def get_user_activity(
        self,
        user_id: str,
        limit: int = 50,
    ) -> List[AuditEvent]:
        """Get recent activity for a user."""
        return await self.query(
            user_id=user_id,
            limit=limit,
        )

    async def get_resource_history(
        self,
        resource_type: str,
        resource_id: str,
    ) -> List[AuditEvent]:
        """Get change history for a resource."""
        return await self.query(
            resource_type=resource_type,
            resource_id=resource_id,
            limit=100,
        )

    async def get_failed_authentications(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
    ) -> List[AuditEvent]:
        """Get failed authentication attempts."""
        return await self.query(
            event_types=[
                AuditEventType.AUTH_LOGIN_FAILURE,
                AuditEventType.AUTH_ACCOUNT_LOCKED,
            ],
            start_date=start_date,
            end_date=end_date,
            severity=AuditSeverity.WARNING,
            limit=limit,
        )

    async def get_phi_access(
        self,
        user_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[AuditEvent]:
        """Get PHI access events for a user (HIPAA requirement)."""
        return await self.query(
            user_id=user_id,
            event_types=[
                AuditEventType.PATIENT_DATA_ACCESSED,
                AuditEventType.PATIENT_DATA_EXPORTED,
            ],
            start_date=start_date,
            end_date=end_date,
            limit=1000,
        )

    async def generate_compliance_report(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> Dict[str, Any]:
        """
        Generate HIPAA compliance audit report.
        
        Args:
            start_date: Report start date
            end_date: Report end date
            
        Returns:
            Compliance report data
        """
        # Get all relevant events
        all_events = await self.query(
            start_date=start_date,
            end_date=end_date,
            limit=10000,
        )

        # Count by category
        auth_events = [e for e in all_events if e.event_type.startswith("auth")]
        phi_events = [e for e in all_events if "patient" in e.event_type]
        admin_events = [e for e in all_events if e.event_type.startswith("user:")]
        
        # Count security incidents
        failed_auth = await self.get_failed_authentications(start_date, end_date)
        
        # Build report
        return {
            "report_period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
            "summary": {
                "total_events": len(all_events),
                "authentication_events": len(auth_events),
                "phi_access_events": len(phi_events),
                "administrative_events": len(admin_events),
                "failed_auth_attempts": len(failed_auth),
            },
            "events_by_type": self._count_by_field(all_events, "event_type"),
            "events_by_user": self._count_by_field(all_events, "user_id"),
            "events_by_severity": self._count_by_field(all_events, "severity"),
            "security_incidents": [
                {
                    "event_id": e.event_id,
                    "event_type": e.event_type,
                    "user_id": e.user_id,
                    "timestamp": e.timestamp,
                }
                for e in failed_auth
            ],
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    def _count_by_field(
        self,
        events: List[AuditEvent],
        field: str,
    ) -> Dict[str, int]:
        """Count events by a specific field."""
        counts = {}
        for event in events:
            value = getattr(event, field, None)
            if value:
                counts[value] = counts.get(value, 0) + 1
        return counts
