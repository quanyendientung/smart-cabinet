"""HIS synchronization service with offline queue support."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, TypeVar

from domain.enums.entity_status import EntityStatus
from domain.enums.user_role import UserRole
from infrastructure.api.backend_client import APIResponse, BackendAPIClient
from infrastructure.api.dtos import (
    AuditEventDTO,
    DeviceRegistrationDTO,
    DispenseEventDTO,
    HealthCheckDTO,
    InventoryUpdateDTO,
    MedicationOrderDTO,
    SyncResponseDTO,
    UserDTO,
)
from infrastructure.api.endpoints import APIEndpoint

logger = logging.getLogger(__name__)

T = TypeVar("T")


class SyncType(str, Enum):
    FULL = "full"
    INCREMENTAL = "incremental"
    USER = "user"
    ORDER = "order"
    INVENTORY = "inventory"
    DISPENSE = "dispense"
    AUDIT = "audit"


class SyncStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    QUEUED = "queued"


@dataclass
class SyncQueueItem:
    id: str
    sync_type: SyncType
    data: dict[str, Any]
    created_at: datetime
    attempts: int = 0
    max_attempts: int = 3
    last_attempt: datetime | None = None
    status: SyncStatus = SyncStatus.PENDING
    error_message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "syncType": self.sync_type.value,
            "data": self.data,
            "createdAt": self.created_at.isoformat(),
            "attempts": self.attempts,
            "maxAttempts": self.max_attempts,
            "lastAttempt": self.last_attempt.isoformat() if self.last_attempt else None,
            "status": self.status.value,
            "errorMessage": self.error_message,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SyncQueueItem:
        return cls(
            id=data["id"],
            sync_type=SyncType(data["syncType"]),
            data=data["data"],
            created_at=datetime.fromisoformat(data["createdAt"]),
            attempts=data.get("attempts", 0),
            max_attempts=data.get("maxAttempts", 3),
            last_attempt=datetime.fromisoformat(data["lastAttempt"]) if data.get("lastAttempt") else None,
            status=SyncStatus(data.get("status", SyncStatus.PENDING.value)),
            error_message=data.get("errorMessage"),
        )


@dataclass
class SyncState:
    last_full_sync: datetime | None = None
    last_user_sync: datetime | None = None
    last_order_sync: datetime | None = None
    last_inventory_sync: datetime | None = None
    device_registered: bool = False
    device_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "lastFullSync": self.last_full_sync.isoformat() if self.last_full_sync else None,
            "lastUserSync": self.last_user_sync.isoformat() if self.last_user_sync else None,
            "lastOrderSync": self.last_order_sync.isoformat() if self.last_order_sync else None,
            "lastInventorySync": self.last_inventory_sync.isoformat() if self.last_inventory_sync else None,
            "deviceRegistered": self.device_registered,
            "deviceId": self.device_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SyncState:
        return cls(
            last_full_sync=datetime.fromisoformat(data["lastFullSync"]) if data.get("lastFullSync") else None,
            last_user_sync=datetime.fromisoformat(data["lastUserSync"]) if data.get("lastUserSync") else None,
            last_order_sync=datetime.fromisoformat(data["lastOrderSync"]) if data.get("lastOrderSync") else None,
            last_inventory_sync=datetime.fromisoformat(data["lastInventorySync"]) if data.get("lastInventorySync") else None,
            device_registered=data.get("deviceRegistered", False),
            device_id=data.get("deviceId"),
        )


class OfflineQueue:
    def __init__(self, storage_path: Path):
        self.storage_path = storage_path
        self.queue_file = storage_path / "sync_queue.json"
        self.state_file = storage_path / "sync_state.json"
        self._queue: list[SyncQueueItem] = []
        self._state: SyncState = SyncState()
        self._lock = asyncio.Lock()
        self._load_queue()
        self._load_state()

    def _load_queue(self) -> None:
        if self.queue_file.exists():
            try:
                with open(self.queue_file, "r") as f:
                    data = json.load(f)
                    self._queue = [SyncQueueItem.from_dict(item) for item in data]
            except Exception as e:
                logger.error(f"Failed to load sync queue: {e}")
                self._queue = []

    def _load_state(self) -> None:
        if self.state_file.exists():
            try:
                with open(self.state_file, "r") as f:
                    data = json.load(f)
                    self._state = SyncState.from_dict(data)
            except Exception as e:
                logger.error(f"Failed to load sync state: {e}")
                self._state = SyncState()

    async def _save_queue(self) -> None:
        async with self._lock:
            try:
                self.storage_path.mkdir(parents=True, exist_ok=True)
                with open(self.queue_file, "w") as f:
                    json.dump([item.to_dict() for item in self._queue], f, indent=2)
            except Exception as e:
                logger.error(f"Failed to save sync queue: {e}")

    async def _save_state(self) -> None:
        async with self._lock:
            try:
                self.storage_path.mkdir(parents=True, exist_ok=True)
                with open(self.state_file, "w") as f:
                    json.dump(self._state.to_dict(), f, indent=2)
            except Exception as e:
                logger.error(f"Failed to save sync state: {e}")

    async def enqueue(self, sync_type: SyncType, data: dict[str, Any]) -> str:
        item = SyncQueueItem(
            id=str(uuid.uuid4()),
            sync_type=sync_type,
            data=data,
            created_at=datetime.now(),
        )
        self._queue.append(item)
        await self._save_queue()
        logger.info(f"Enqueued {sync_type.value} sync item: {item.id}")
        return item.id

    async def enqueue_dispense_event(self, event: DispenseEventDTO) -> str:
        return await self.enqueue(SyncType.DISPENSE, event.to_dict())

    async def enqueue_audit_event(self, event: AuditEventDTO) -> str:
        return await self.enqueue(SyncType.AUDIT, event.to_dict())

    async def enqueue_inventory_update(self, update: InventoryUpdateDTO) -> str:
        return await self.enqueue(SyncType.INVENTORY, update.to_dict())

    async def get_pending_items(self) -> list[SyncQueueItem]:
        return [item for item in self._queue if item.status in (SyncStatus.PENDING, SyncStatus.QUEUED)]

    async def mark_in_progress(self, item_id: str) -> bool:
        async with self._lock:
            for item in self._queue:
                if item.id == item_id:
                    item.status = SyncStatus.IN_PROGRESS
                    item.last_attempt = datetime.now()
                    item.attempts += 1
                    await self._save_queue()
                    return True
        return False

    async def mark_completed(self, item_id: str) -> bool:
        async with self._lock:
            self._queue = [item for item in self._queue if item.id != item_id]
            await self._save_queue()
            return True

    async def mark_failed(self, item_id: str, error: str) -> bool:
        async with self._lock:
            for item in self._queue:
                if item.id == item_id:
                    item.status = SyncStatus.FAILED if item.attempts >= item.max_attempts else SyncStatus.QUEUED
                    item.error_message = error
                    await self._save_queue()
                    return True
        return False

    async def get_queue_size(self) -> int:
        return len(self._queue)

    async def get_failed_items(self) -> list[SyncQueueItem]:
        return [item for item in self._queue if item.status == SyncStatus.FAILED]

    async def clear_failed_items(self) -> int:
        count = len([i for i in self._queue if i.status == SyncStatus.FAILED])
        self._queue = [item for item in self._queue if item.status != SyncStatus.FAILED]
        await self._save_queue()
        return count

    def get_state(self) -> SyncState:
        return self._state

    async def update_state(self, **kwargs: Any) -> None:
        for key, value in kwargs.items():
            if hasattr(self._state, key):
                setattr(self._state, key, value)
        await self._save_state()


class HISSyncService:
    def __init__(
        self,
        api_client: BackendAPIClient,
        offline_queue: OfflineQueue,
        device_id: str,
    ):
        self.api_client = api_client
        self.queue = offline_queue
        self.device_id = device_id
        self._sync_callbacks: dict[SyncType, list[Callable]] = {
            sync_type: [] for sync_type in SyncType
        }
        self._sync_lock = asyncio.Lock()
        self._running = False
        self._process_task: asyncio.Task | None = None

    def register_callback(self, sync_type: SyncType, callback: Callable) -> None:
        if sync_type in self._sync_callbacks:
            self._sync_callbacks[sync_type].append(callback)

    async def _execute_callbacks(self, sync_type: SyncType, data: Any) -> None:
        for callback in self._sync_callbacks.get(sync_type, []):
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(data)
                else:
                    callback(data)
            except Exception as e:
                logger.error(f"Callback error for {sync_type.value}: {e}")

    async def sync_users(self) -> list[UserDTO]:
        last_sync = self.queue.get_state().last_user_sync
        response = await self.api_client.get(
            APIEndpoint.USER_SYNC.format(device_id=self.device_id),
            params={"since": last_sync.isoformat() if last_sync else None},
        )
        if response.is_success and response.data:
            users = [UserDTO.from_dict(u) for u in response.data.get("users", [])]
            await self.queue.update_state(last_user_sync=datetime.now())
            await self._execute_callbacks(SyncType.USER, users)
            return users
        return []

    async def sync_orders(self) -> list[MedicationOrderDTO]:
        last_sync = self.queue.get_state().last_order_sync
        response = await self.api_client.get(
            APIEndpoint.ORDERS_FOR_DEVICE.format(device_id=self.device_id),
            params={"since": last_sync.isoformat() if last_sync else None},
        )
        if response.is_success and response.data:
            orders = [MedicationOrderDTO.from_dict(o) for o in response.data.get("orders", [])]
            await self.queue.update_state(last_order_sync=datetime.now())
            await self._execute_callbacks(SyncType.ORDER, orders)
            return orders
        return []

    async def sync_inventory(self) -> dict[str, Any]:
        last_sync = self.queue.get_state().last_inventory_sync
        response = await self.api_client.get(
            APIEndpoint.INVENTORY_SYNC,
            params={
                "deviceId": self.device_id,
                "since": last_sync.isoformat() if last_sync else None,
            },
        )
        if response.is_success and response.data:
            await self.queue.update_state(last_inventory_sync=datetime.now())
            await self._execute_callbacks(SyncType.INVENTORY, response.data)
            return response.data
        return {}

    async def upload_dispense_event(self, event: DispenseEventDTO) -> bool:
        response = await self.api_client.post(
            APIEndpoint.DISPENSE_EVENT_UPLOAD,
            json_data=event.to_dict(),
        )
        return response.is_success

    async def upload_dispense_events_batch(self, events: list[DispenseEventDTO]) -> int:
        if not events:
            return 0
        response = await self.api_client.post(
            APIEndpoint.DISPENSE_EVENT_BATCH,
            json_data={"events": [e.to_dict() for e in events]},
        )
        if response.is_success:
            return len(events)
        return 0

    async def upload_audit_events_batch(self, events: list[AuditEventDTO]) -> int:
        if not events:
            return 0
        response = await self.api_client.post(
            APIEndpoint.AUDIT_EVENT_BATCH,
            json_data={"events": [e.to_dict() for e in events]},
        )
        if response.is_success:
            return len(events)
        return 0

    async def register_device(self, registration: DeviceRegistrationDTO) -> bool:
        response = await self.api_client.post(
            APIEndpoint.DEVICE_REGISTER,
            json_data=registration.to_dict(),
        )
        if response.is_success and response.data:
            self.queue.update_state(device_registered=True, device_id=response.data.get("deviceId"))
            return True
        return False

    async def send_heartbeat(self, health: HealthCheckDTO) -> bool:
        response = await self.api_client.post(
            APIEndpoint.DEVICE_HEARTBEAT.format(device_id=self.device_id),
            json_data=health.to_dict(),
        )
        return response.is_success

    async def full_sync(self) -> SyncResponseDTO:
        last_sync = self.queue.get_state().last_full_sync
        response = await self.api_client.get(
            APIEndpoint.SYNC_FULL,
            params={
                "deviceId": self.device_id,
                "since": last_sync.isoformat() if last_sync else None,
            },
        )
        if response.is_success and response.data:
            sync_response = SyncResponseDTO.from_dict(response.data)
            await self.queue.update_state(last_full_sync=datetime.now())
            await self._execute_callbacks(SyncType.FULL, sync_response)
            return sync_response
        return SyncResponseDTO(sync_id="", last_sync_time=datetime.now())

    async def _process_queue_worker(self) -> None:
        while self._running:
            try:
                items = await self.queue.get_pending_items()
                for item in items[:10]:
                    await self.queue.mark_in_progress(item.id)
                    success = False
                    try:
                        if item.sync_type == SyncType.DISPENSE:
                            event = DispenseEventDTO.from_dict(item.data)
                            success = await self.upload_dispense_event(event)
                        elif item.sync_type == SyncType.AUDIT:
                            event = AuditEventDTO.from_dict(item.data)
                            count = await self.upload_audit_events_batch([event])
                            success = count > 0
                        elif item.sync_type == SyncType.INVENTORY:
                            update = InventoryUpdateDTO.from_dict(item.data)
                            success = await self.enqueue_inventory_update(update) is not None

                        if success:
                            await self.queue.mark_completed(item.id)
                        else:
                            await self.queue.mark_failed(item.id, "Upload failed")
                    except Exception as e:
                        await self.queue.mark_failed(item.id, str(e))
                await asyncio.sleep(5)
            except Exception as e:
                logger.error(f"Queue processing error: {e}")
                await asyncio.sleep(30)

    async def enqueue_inventory_update(self, update: InventoryUpdateDTO) -> str | None:
        return await self.queue.enqueue_inventory_update(update)

    async def start_queue_processor(self) -> None:
        self._running = True
        self._process_task = asyncio.create_task(self._process_queue_worker())
        logger.info("Started sync queue processor")

    async def stop_queue_processor(self) -> None:
        self._running = False
        if self._process_task:
            self._process_task.cancel()
            try:
                await self._process_task
            except asyncio.CancelledError:
                pass
        logger.info("Stopped sync queue processor")

    async def sync_all(self) -> dict[str, Any]:
        async with self._sync_lock:
            results = {
                "users": 0,
                "orders": 0,
                "inventory": False,
                "dispense_events": 0,
                "audit_events": 0,
                "errors": [],
            }
            try:
                users = await self.sync_users()
                results["users"] = len(users)
            except Exception as e:
                results["errors"].append(f"User sync: {e}")

            try:
                orders = await self.sync_orders()
                results["orders"] = len(orders)
            except Exception as e:
                results["errors"].append(f"Order sync: {e}")

            try:
                results["inventory"] = await self.sync_inventory() is not None
            except Exception as e:
                results["errors"].append(f"Inventory sync: {e}")

            pending = await self.queue.get_pending_items()
            results["pending_items"] = len(pending)

            return results
