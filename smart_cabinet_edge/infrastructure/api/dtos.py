"""API DTOs for backend communication."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from domain.enums.controlled_level import ControlledLevel
from domain.enums.entity_status import EntityStatus
from domain.enums.user_role import UserRole


@dataclass
class UserDTO:
    user_id: str
    employee_id: str
    username: str
    full_name: str
    role: UserRole
    department: str
    email: str | None
    phone: str | None
    controlled_levels: list[ControlledLevel] = field(default_factory=list)
    status: EntityStatus = EntityStatus.ACTIVE
    is_two_person_required: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None
    face_template_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "userId": self.user_id,
            "employeeId": self.employee_id,
            "username": self.username,
            "fullName": self.full_name,
            "role": self.role.value if isinstance(self.role, UserRole) else self.role,
            "department": self.department,
            "email": self.email,
            "phone": self.phone,
            "controlledLevels": [
                c.value if isinstance(c, ControlledLevel) else c
                for c in self.controlled_levels
            ],
            "status": self.status.value if isinstance(self.status, EntityStatus) else self.status,
            "isTwoPersonRequired": self.is_two_person_required,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
            "faceTemplateIds": self.face_template_ids,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UserDTO:
        return cls(
            user_id=data.get("userId", ""),
            employee_id=data.get("employeeId", ""),
            username=data.get("username", ""),
            full_name=data.get("fullName", ""),
            role=UserRole(data.get("role", UserRole.NURSE.value)),
            department=data.get("department", ""),
            email=data.get("email"),
            phone=data.get("phone"),
            controlled_levels=[
                ControlledLevel(c) for c in data.get("controlledLevels", [])
            ],
            status=EntityStatus(data.get("status", EntityStatus.ACTIVE.value)),
            is_two_person_required=data.get("isTwoPersonRequired", False),
            created_at=datetime.fromisoformat(data["createdAt"]) if data.get("createdAt") else None,
            updated_at=datetime.fromisoformat(data["updatedAt"]) if data.get("updatedAt") else None,
            face_template_ids=data.get("faceTemplateIds", []),
        )


@dataclass
class MedicationOrderDTO:
    order_id: str
    patient_id: str
    patient_name: str
    medication_code: str
    medication_name: str
    dosage: str
    route: str
    frequency: str
    prescribed_by: str
    bin_id: str
    quantity_ordered: int
    quantity_dispensed: int = 0
    controlled_level: ControlledLevel = ControlledLevel.NONE
    status: str = "pending"
    start_time: datetime | None = None
    end_time: datetime | None = None
    instructions: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "orderId": self.order_id,
            "patientId": self.patient_id,
            "patientName": self.patient_name,
            "medicationCode": self.medication_code,
            "medicationName": self.medication_name,
            "dosage": self.dosage,
            "route": self.route,
            "frequency": self.frequency,
            "prescribedBy": self.prescribed_by,
            "binId": self.bin_id,
            "quantityOrdered": self.quantity_ordered,
            "quantityDispensed": self.quantity_dispensed,
            "controlledLevel": self.controlled_level.value if isinstance(self.controlled_level, ControlledLevel) else self.controlled_level,
            "status": self.status,
            "startTime": self.start_time.isoformat() if self.start_time else None,
            "endTime": self.end_time.isoformat() if self.end_time else None,
            "instructions": self.instructions,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MedicationOrderDTO:
        return cls(
            order_id=data.get("orderId", ""),
            patient_id=data.get("patientId", ""),
            patient_name=data.get("patientName", ""),
            medication_code=data.get("medicationCode", ""),
            medication_name=data.get("medicationName", ""),
            dosage=data.get("dosage", ""),
            route=data.get("route", ""),
            frequency=data.get("frequency", ""),
            prescribed_by=data.get("prescribedBy", ""),
            bin_id=data.get("binId", ""),
            quantity_ordered=data.get("quantityOrdered", 0),
            quantity_dispensed=data.get("quantityDispensed", 0),
            controlled_level=ControlledLevel(data.get("controlledLevel", ControlledLevel.NONE.value)),
            status=data.get("status", "pending"),
            start_time=datetime.fromisoformat(data["startTime"]) if data.get("startTime") else None,
            end_time=datetime.fromisoformat(data["endTime"]) if data.get("endTime") else None,
            instructions=data.get("instructions"),
        )


@dataclass
class DispenseEventDTO:
    event_id: str
    device_id: str
    order_id: str
    user_id: str
    secondary_user_id: str | None = None
    bin_id: str | None = None
    medication_code: str | None = None
    quantity: int = 0
    timestamp: datetime | None = None
    success: bool = True
    failure_reason: str | None = None
    rfid_tags: list[str] = field(default_factory=list)
    face_verified: bool = False
    two_person_verified: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "eventId": self.event_id,
            "deviceId": self.device_id,
            "orderId": self.order_id,
            "userId": self.user_id,
            "secondaryUserId": self.secondary_user_id,
            "binId": self.bin_id,
            "medicationCode": self.medication_code,
            "quantity": self.quantity,
            "timestamp": self.timestamp.isoformat() if self.timestamp else datetime.now().isoformat(),
            "success": self.success,
            "failureReason": self.failure_reason,
            "rfidTags": self.rfid_tags,
            "faceVerified": self.face_verified,
            "twoPersonVerified": self.two_person_verified,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DispenseEventDTO:
        return cls(
            event_id=data.get("eventId", ""),
            device_id=data.get("deviceId", ""),
            order_id=data.get("orderId", ""),
            user_id=data.get("userId", ""),
            secondary_user_id=data.get("secondaryUserId"),
            bin_id=data.get("binId"),
            medication_code=data.get("medicationCode"),
            quantity=data.get("quantity", 0),
            timestamp=datetime.fromisoformat(data["timestamp"]) if data.get("timestamp") else None,
            success=data.get("success", True),
            failure_reason=data.get("failureReason"),
            rfid_tags=data.get("rfidTags", []),
            face_verified=data.get("faceVerified", False),
            two_person_verified=data.get("twoPersonVerified", False),
        )


@dataclass
class InventoryUpdateDTO:
    bin_id: str
    medication_code: str
    quantity_before: int
    quantity_after: int
    reason: str
    user_id: str
    device_id: str
    timestamp: datetime | None = None
    order_id: str | None = None
    reference_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "binId": self.bin_id,
            "medicationCode": self.medication_code,
            "quantityBefore": self.quantity_before,
            "quantityAfter": self.quantity_after,
            "reason": self.reason,
            "userId": self.user_id,
            "deviceId": self.device_id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else datetime.now().isoformat(),
            "orderId": self.order_id,
            "referenceId": self.reference_id,
        }


@dataclass
class AuditEventDTO:
    event_id: str
    device_id: str
    user_id: str | None
    event_type: str
    severity: str
    details: dict[str, Any]
    timestamp: datetime | None = None
    ip_address: str | None = None
    session_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "eventId": self.event_id,
            "deviceId": self.device_id,
            "userId": self.user_id,
            "eventType": self.event_type,
            "severity": self.severity,
            "details": self.details,
            "timestamp": self.timestamp.isoformat() if self.timestamp else datetime.now().isoformat(),
            "ipAddress": self.ip_address,
            "sessionId": self.session_id,
        }


@dataclass
class DeviceRegistrationDTO:
    device_id: str
    device_name: str
    device_type: str
    firmware_version: str
    hardware_version: str
    location: str
    department: str
    capabilities: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "deviceId": self.device_id,
            "deviceName": self.device_name,
            "deviceType": self.device_type,
            "firmwareVersion": self.firmware_version,
            "hardwareVersion": self.hardware_version,
            "location": self.location,
            "department": self.department,
            "capabilities": self.capabilities,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DeviceRegistrationDTO:
        return cls(
            device_id=data.get("deviceId", ""),
            device_name=data.get("deviceName", ""),
            device_type=data.get("deviceType", "smart_cabinet"),
            firmware_version=data.get("firmwareVersion", "1.0.0"),
            hardware_version=data.get("hardwareVersion", "1.0.0"),
            location=data.get("location", ""),
            department=data.get("department", ""),
            capabilities=data.get("capabilities", []),
        )


@dataclass
class SyncRequestDTO:
    device_id: str
    last_sync_time: datetime | None
    sync_type: str
    data: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "deviceId": self.device_id,
            "lastSyncTime": self.last_sync_time.isoformat() if self.last_sync_time else None,
            "syncType": self.sync_type,
            "data": self.data,
        }


@dataclass
class SyncResponseDTO:
    sync_id: str
    last_sync_time: datetime
    has_more: bool = False
    data: dict[str, Any] | None = None
    users: list[UserDTO] = field(default_factory=list)
    orders: list[MedicationOrderDTO] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SyncResponseDTO:
        return cls(
            sync_id=data.get("syncId", ""),
            last_sync_time=datetime.fromisoformat(data["lastSyncTime"]) if data.get("lastSyncTime") else datetime.now(),
            has_more=data.get("hasMore", False),
            data=data.get("data"),
            users=[UserDTO.from_dict(u) for u in data.get("users", [])],
            orders=[MedicationOrderDTO.from_dict(o) for o in data.get("orders", [])],
        )


@dataclass
class HealthCheckDTO:
    device_id: str
    status: str
    uptime_seconds: int
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    temperature: float | None = None
    active_sessions: int = 0
    pending_alerts: int = 0
    last_heartbeat: datetime | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "deviceId": self.device_id,
            "status": self.status,
            "uptimeSeconds": self.uptime_seconds,
            "cpuUsage": self.cpu_usage,
            "memoryUsage": self.memory_usage,
            "diskUsage": self.disk_usage,
            "temperature": self.temperature,
            "activeSessions": self.active_sessions,
            "pendingAlerts": self.pending_alerts,
            "lastHeartbeat": self.last_heartbeat.isoformat() if self.last_heartbeat else None,
        }
