"""API endpoint definitions."""

from enum import Enum


class APIEndpoint(str, Enum):
    # Identity Service
    LOGIN = "/api/v1/auth/login"
    LOGOUT = "/api/v1/auth/logout"
    REFRESH_TOKEN = "/api/v1/auth/refresh"
    VERIFY_TOKEN = "/api/v1/auth/verify"

    # User Management
    USERS = "/api/v1/users"
    USER_BY_ID = "/api/v1/users/{user_id}"
    USER_SYNC = "/api/v1/users/sync"
    USER_FACE_TEMPLATE = "/api/v1/users/{user_id}/face-template"

    # Medication Service
    MEDICATIONS = "/api/v1/medications"
    MEDICATION_BY_CODE = "/api/v1/medications/{code}"
    MEDICATION_SEARCH = "/api/v1/medications/search"

    # Order Service
    ORDERS = "/api/v1/orders"
    ORDER_BY_ID = "/api/v1/orders/{order_id}"
    ORDERS_FOR_DEVICE = "/api/v1/orders/device/{device_id}"
    ORDER_DISPENSE = "/api/v1/orders/{order_id}/dispense"
    ORDER_COMPLETE = "/api/v1/orders/{order_id}/complete"

    # Inventory Service
    INVENTORY = "/api/v1/inventory"
    INVENTORY_BIN = "/api/v1/inventory/bins/{bin_id}"
    INVENTORY_SYNC = "/api/v1/inventory/sync"
    INVENTORY_UPDATE = "/api/v1/inventory/update"

    # Dispense Events
    DISPENSE_EVENTS = "/api/v1/dispense-events"
    DISPENSE_EVENT_UPLOAD = "/api/v1/dispense-events/upload"
    DISPENSE_EVENT_BATCH = "/api/v1/dispense-events/batch"

    # Audit Service
    AUDIT_EVENTS = "/api/v1/audit/events"
    AUDIT_EVENT_UPLOAD = "/api/v1/audit/events/upload"
    AUDIT_EVENT_BATCH = "/api/v1/audit/events/batch"

    # Device Management
    DEVICE_REGISTER = "/api/v1/devices/register"
    DEVICE_STATUS = "/api/v1/devices/{device_id}/status"
    DEVICE_HEARTBEAT = "/api/v1/devices/{device_id}/heartbeat"
    DEVICE_CONFIG = "/api/v1/devices/{device_id}/config"

    # Sync
    SYNC_FULL = "/api/v1/sync/full"
    SYNC_INCREMENTAL = "/api/v1/sync/incremental"

    # Health
    HEALTH = "/api/v1/health"
    HEALTH_LIVENESS = "/health/live"
    HEALTH_READINESS = "/health/ready"

    def format(self, **kwargs: str) -> str:
        return self.value.format(**kwargs)

    @property
    def requires_auth(self) -> bool:
        public_endpoints = {
            self.HEALTH,
            self.HEALTH_LIVENESS,
            self.HEALTH_READINESS,
            self.DEVICE_REGISTER,
        }
        return self not in public_endpoints
