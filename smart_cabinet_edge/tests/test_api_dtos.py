"""Unit tests for API DTOs."""

import pytest
from datetime import datetime, timezone

from domain.enums.controlled_level import ControlledLevel
from domain.enums.entity_status import EntityStatus
from domain.enums.user_role import UserRole
from infrastructure.api.dtos import (
    UserDTO,
    MedicationOrderDTO,
    DispenseEventDTO,
    InventoryUpdateDTO,
    AuditEventDTO,
    DeviceRegistrationDTO,
    SyncResponseDTO,
    HealthCheckDTO,
)


class TestUserDTO:
    def test_to_dict(self):
        user = UserDTO(
            user_id="user-123",
            employee_id="EMP001",
            username="jdoe",
            full_name="John Doe",
            role=UserRole.NURSE,
            department="ICU",
            email="jdoe@hospital.com",
            phone="555-1234",
            controlled_levels=[ControlledLevel.SCHEDULE_II],
            status=EntityStatus.ACTIVE,
        )
        data = user.to_dict()
        assert data["userId"] == "user-123"
        assert data["username"] == "jdoe"
        assert data["role"] == UserRole.NURSE.value
        assert data["phone"] == "555-1234"

    def test_from_dict(self):
        data = {
            "userId": "user-123",
            "employeeId": "EMP001",
            "username": "jdoe",
            "fullName": "John Doe",
            "role": UserRole.PHARMACIST.value,
            "department": "Pharmacy",
            "email": "jdoe@hospital.com",
            "phone": "555-1234",
            "controlledLevels": [ControlledLevel.SCHEDULE_II.value, ControlledLevel.SCHEDULE_III.value],
            "status": EntityStatus.ACTIVE.value,
        }
        user = UserDTO.from_dict(data)
        assert user.user_id == "user-123"
        assert user.role == UserRole.PHARMACIST
        assert ControlledLevel.SCHEDULE_II in user.controlled_levels


class TestMedicationOrderDTO:
    def test_to_dict(self):
        order = MedicationOrderDTO(
            order_id="order-456",
            patient_id="patient-789",
            patient_name="Jane Smith",
            medication_code="MED001",
            medication_name="Morphine",
            dosage="10mg",
            route="IV",
            frequency="Q4H",
            prescribed_by="Dr. Smith",
            bin_id="bin-01",
            quantity_ordered=10,
            controlled_level=ControlledLevel.SCHEDULE_II,
        )
        data = order.to_dict()
        assert data["orderId"] == "order-456"
        assert data["medicationCode"] == "MED001"

    def test_from_dict(self):
        data = {
            "orderId": "order-456",
            "patientId": "patient-789",
            "patientName": "Jane Smith",
            "medicationCode": "MED001",
            "medicationName": "Morphine",
            "controlledLevel": ControlledLevel.SCHEDULE_II.value,
            "quantityOrdered": 10,
        }
        order = MedicationOrderDTO.from_dict(data)
        assert order.order_id == "order-456"
        assert order.controlled_level == ControlledLevel.SCHEDULE_II


class TestDispenseEventDTO:
    def test_to_dict(self):
        event = DispenseEventDTO(
            event_id="event-001",
            device_id="cabinet-01",
            order_id="order-456",
            user_id="user-123",
            quantity=5,
            success=True,
            two_person_verified=True,
        )
        data = event.to_dict()
        assert data["eventId"] == "event-001"
        assert data["success"] is True
        assert data["twoPersonVerified"] is True

    def test_from_dict(self):
        data = {
            "eventId": "event-001",
            "deviceId": "cabinet-01",
            "orderId": "order-456",
            "userId": "user-123",
            "quantity": 5,
            "success": True,
        }
        event = DispenseEventDTO.from_dict(data)
        assert event.event_id == "event-001"
        assert event.quantity == 5


class TestInventoryUpdateDTO:
    def test_to_dict(self):
        update = InventoryUpdateDTO(
            bin_id="bin-01",
            medication_code="MED001",
            quantity_before=100,
            quantity_after=95,
            reason="dispense",
            user_id="user-123",
            device_id="cabinet-01",
        )
        data = update.to_dict()
        assert data["binId"] == "bin-01"
        assert data["quantityBefore"] == 100
        assert data["quantityAfter"] == 95
        assert data["reason"] == "dispense"


class TestAuditEventDTO:
    def test_to_dict(self):
        event = AuditEventDTO(
            event_id="audit-001",
            device_id="cabinet-01",
            user_id="user-123",
            event_type="LOGIN",
            severity="INFO",
            details={"method": "face"},
        )
        data = event.to_dict()
        assert data["eventId"] == "audit-001"
        assert data["eventType"] == "LOGIN"
        assert data["severity"] == "INFO"


class TestDeviceRegistrationDTO:
    def test_to_dict(self):
        device = DeviceRegistrationDTO(
            device_id="cabinet-01",
            device_name="ICU Cabinet 1",
            device_type="smart_cabinet",
            firmware_version="1.0.0",
            hardware_version="1.0.0",
            location="ICU Room 101",
            department="ICU",
            capabilities=["face_recognition", "rfid", "two_person_rule"],
        )
        data = device.to_dict()
        assert data["deviceId"] == "cabinet-01"
        assert "face_recognition" in data["capabilities"]

    def test_from_dict(self):
        data = {
            "deviceId": "cabinet-01",
            "deviceName": "ICU Cabinet 1",
            "deviceType": "smart_cabinet",
            "firmwareVersion": "1.0.0",
            "capabilities": ["rfid"],
        }
        device = DeviceRegistrationDTO.from_dict(data)
        assert device.device_id == "cabinet-01"
        assert "rfid" in device.capabilities


class TestSyncResponseDTO:
    def test_from_dict(self):
        data = {
            "syncId": "sync-001",
            "lastSyncTime": "2026-07-31T10:00:00Z",
            "hasMore": False,
            "users": [
                {"userId": "user-1", "employeeId": "E1", "username": "u1", "fullName": "User 1", "role": UserRole.NURSE.value, "department": "ICU"}
            ],
            "orders": [],
        }
        response = SyncResponseDTO.from_dict(data)
        assert response.sync_id == "sync-001"
        assert len(response.users) == 1
        assert response.users[0].user_id == "user-1"


class TestHealthCheckDTO:
    def test_to_dict(self):
        health = HealthCheckDTO(
            device_id="cabinet-01",
            status="healthy",
            uptime_seconds=3600,
            cpu_usage=25.5,
            memory_usage=50.0,
            disk_usage=30.0,
        )
        data = health.to_dict()
        assert data["deviceId"] == "cabinet-01"
        assert data["status"] == "healthy"
        assert data["cpuUsage"] == 25.5
