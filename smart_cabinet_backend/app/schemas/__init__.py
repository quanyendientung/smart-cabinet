"""Pydantic schemas for API request/response validation."""

from app.schemas.user import UserCreate, UserUpdate, UserResponse, UserLogin
from app.schemas.device import DeviceCreate, DeviceUpdate, DeviceResponse, DeviceRegistration
from app.schemas.order import OrderCreate, OrderUpdate, OrderResponse, OrderSyncResponse
from app.schemas.audit import AuditEventCreate, AuditEventResponse
from app.schemas.dispense import DispenseEventCreate, DispenseEventResponse
from app.schemas.auth import Token, TokenData, LoginRequest
from app.schemas.patient import PatientCreate, PatientUpdate, PatientResponse, PatientSearchResponse
from app.schemas.inventory import (
    InventoryCreate, InventoryUpdate, InventoryResponse, InventoryAdjustRequest,
    InventoryListResponse, LowStockAlert, ExpirationAlert
)
from app.schemas.notification import (
    NotificationBase, NotificationCreate, NotificationRead,
    NotificationListResponse, NotificationUpdate, UnreadCountResponse,
    BulkMarkReadRequest, BulkMarkReadResponse,
    SubscriptionChannelSpec, SubscriptionRead, SubscriptionUpsert,
    SubscriptionListResponse,
)
from app.schemas.shift_handover import (
    HandoverCreate, HandoverSignRequest, HandoverCancelRequest,
    HandoverCompleteChecklistRequest,
    HandoverResponse, HandoverInitiateResponse, HandoverListResponse,
    ChecklistSummaryResponse, HandoverChecklistResponse,
)

__all__ = [
    # User
    "UserCreate", "UserUpdate", "UserResponse", "UserLogin",
    # Device
    "DeviceCreate", "DeviceUpdate", "DeviceResponse", "DeviceRegistration",
    # Order
    "OrderCreate", "OrderUpdate", "OrderResponse", "OrderSyncResponse",
    # Audit
    "AuditEventCreate", "AuditEventResponse",
    # Dispense
    "DispenseEventCreate", "DispenseEventResponse",
    # Auth
    "Token", "TokenData", "LoginRequest",
    # Patient
    "PatientCreate", "PatientUpdate", "PatientResponse", "PatientSearchResponse",
    # Inventory
    "InventoryCreate", "InventoryUpdate", "InventoryResponse",
    "InventoryAdjustRequest", "InventoryListResponse", "LowStockAlert", "ExpirationAlert",
    # Notification (Phase B / Step 1)
    "NotificationBase", "NotificationCreate", "NotificationRead",
    "NotificationListResponse", "NotificationUpdate", "UnreadCountResponse",
    "BulkMarkReadRequest", "BulkMarkReadResponse",
    "SubscriptionChannelSpec", "SubscriptionRead", "SubscriptionUpsert",
    "SubscriptionListResponse",
    # Shift Handover (Phase B / Step 2)
    "HandoverCreate", "HandoverSignRequest", "HandoverCancelRequest",
    "HandoverCompleteChecklistRequest",
    "HandoverResponse", "HandoverInitiateResponse", "HandoverListResponse",
    "ChecklistSummaryResponse", "HandoverChecklistResponse",
]
