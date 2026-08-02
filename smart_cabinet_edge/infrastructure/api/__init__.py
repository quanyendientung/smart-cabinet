"""Backend API infrastructure module."""

from infrastructure.api.backend_client import (
    APIResponse,
    BackendAPIClient,
    BackendAPIError,
    CircuitBreakerOpenError,
    CircuitState,
    create_api_client,
)
from infrastructure.api.dtos import (
    AuditEventDTO,
    DeviceRegistrationDTO,
    DispenseEventDTO,
    HealthCheckDTO,
    InventoryUpdateDTO,
    MedicationOrderDTO,
    SyncResponseDTO,
    SyncRequestDTO,
    UserDTO,
)
from infrastructure.api.endpoints import APIEndpoint
from infrastructure.api.his_sync_service import (
    HISSyncService,
    OfflineQueue,
    SyncState,
    SyncStatus,
    SyncType,
)
from infrastructure.api.jwt_manager import (
    JWTTokenManager,
    SecureTokenStorage,
    TokenData,
)
from infrastructure.api.sync_scheduler import (
    ScheduledTask,
    SyncScheduler,
    TaskResult,
    TaskStatus,
)

__all__ = [
    "APIEndpoint",
    "APIResponse",
    "AuditEventDTO",
    "BackendAPIClient",
    "BackendAPIError",
    "CircuitBreakerOpenError",
    "CircuitState",
    "create_api_client",
    "DeviceRegistrationDTO",
    "DispenseEventDTO",
    "HealthCheckDTO",
    "HISSyncService",
    "InventoryUpdateDTO",
    "JWTTokenManager",
    "MedicationOrderDTO",
    "OfflineQueue",
    "ScheduledTask",
    "SecureTokenStorage",
    "SyncResponseDTO",
    "SyncRequestDTO",
    "SyncScheduler",
    "SyncState",
    "SyncStatus",
    "SyncType",
    "TaskResult",
    "TaskStatus",
    "TokenData",
    "UserDTO",
]
