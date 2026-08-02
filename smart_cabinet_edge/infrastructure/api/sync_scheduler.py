"""Sync scheduler and background tasks."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Callable, TypeVar

from infrastructure.api.his_sync_service import HISSyncService, SyncType
from infrastructure.api.dtos import HealthCheckDTO

logger = logging.getLogger(__name__)

T = TypeVar("T")


class TaskStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    FAILED = "failed"
    STOPPED = "stopped"


@dataclass
class ScheduledTask:
    name: str
    task_type: SyncType
    interval: timedelta
    last_run: datetime | None = None
    next_run: datetime | None = None
    status: TaskStatus = TaskStatus.IDLE
    error_count: int = 0
    max_errors: int = 3
    enabled: bool = True

    def should_run(self) -> bool:
        if not self.enabled:
            return False
        if self.next_run is None:
            return True
        return datetime.now(timezone.utc) >= self.next_run

    def update_next_run(self) -> None:
        self.last_run = datetime.now(timezone.utc)
        self.next_run = self.last_run + self.interval


@dataclass
class TaskResult:
    task_name: str
    success: bool
    started_at: datetime
    completed_at: datetime
    result: dict | None = None
    error: str | None = None
    duration_ms: int = 0

    @property
    def is_success(self) -> bool:
        return self.success


class SyncScheduler:
    def __init__(
        self,
        sync_service: HISSyncService,
        device_id: str,
    ):
        self.sync_service = sync_service
        self.device_id = device_id
        self._tasks: dict[str, ScheduledTask] = {}
        self._running = False
        self._scheduler_task: asyncio.Task | None = None
        self._task_results: list[TaskResult] = []
        self._max_results = 100
        self._listeners: list[Callable[[TaskResult], None]] = []

    def register_task(
        self,
        name: str,
        task_type: SyncType,
        interval_seconds: int,
        enabled: bool = True,
    ) -> ScheduledTask:
        task = ScheduledTask(
            name=name,
            task_type=task_type,
            interval=timedelta(seconds=interval_seconds),
            next_run=datetime.now(timezone.utc),
            enabled=enabled,
        )
        self._tasks[name] = task
        logger.info(f"Registered task: {name} (interval: {interval_seconds}s)")
        return task

    def register_default_tasks(self) -> None:
        self.register_task("user_sync", SyncType.USER, interval_seconds=300)
        self.register_task("order_sync", SyncType.ORDER, interval_seconds=60)
        self.register_task("inventory_sync", SyncType.INVENTORY, interval_seconds=120)
        self.register_task("heartbeat", SyncType.FULL, interval_seconds=30)

    def enable_task(self, name: str) -> bool:
        if name in self._tasks:
            self._tasks[name].enabled = True
            return True
        return False

    def disable_task(self, name: str) -> bool:
        if name in self._tasks:
            self._tasks[name].enabled = False
            return True
        return False

    def get_task(self, name: str) -> ScheduledTask | None:
        return self._tasks.get(name)

    def get_all_tasks(self) -> list[ScheduledTask]:
        return list(self._tasks.values())

    def get_task_status(self, name: str) -> dict:
        task = self._tasks.get(name)
        if not task:
            return {"error": "Task not found"}
        return {
            "name": task.name,
            "type": task.task_type.value,
            "status": task.status.value,
            "enabled": task.enabled,
            "last_run": task.last_run.isoformat() if task.last_run else None,
            "next_run": task.next_run.isoformat() if task.next_run else None,
            "error_count": task.error_count,
        }

    def add_listener(self, listener: Callable[[TaskResult], None]) -> None:
        self._listeners.append(listener)

    def remove_listener(self, listener: Callable[[TaskResult], None]) -> None:
        if listener in self._listeners:
            self._listeners.remove(listener)

    async def _notify_listeners(self, result: TaskResult) -> None:
        for listener in self._listeners:
            try:
                if asyncio.iscoroutinefunction(listener):
                    await listener(result)
                else:
                    listener(result)
            except Exception as e:
                logger.error(f"Listener error: {e}")

    async def _execute_task(self, task: ScheduledTask) -> TaskResult:
        started_at = datetime.now(timezone.utc)
        task.status = TaskStatus.RUNNING
        result_data: dict | None = None
        error: str | None = None
        success = True

        try:
            logger.info(f"Executing task: {task.name}")
            if task.task_type == SyncType.USER:
                users = await self.sync_service.sync_users()
                result_data = {"users_synced": len(users)}
            elif task.task_type == SyncType.ORDER:
                orders = await self.sync_service.sync_orders()
                result_data = {"orders_synced": len(orders)}
            elif task.task_type == SyncType.INVENTORY:
                result_data = await self.sync_service.sync_inventory()
            elif task.task_type == SyncType.DISPENSE:
                pending = await self.sync_service.queue.get_pending_items()
                result_data = {"pending_items": len(pending)}
            elif task.task_type == SyncType.FULL:
                result_data = await self.sync_service.full_sync().to_dict() if hasattr(self.sync_service.full_sync(), 'to_dict') else {}
            else:
                result_data = {}

            task.error_count = 0
        except Exception as e:
            success = False
            error = str(e)
            task.error_count += 1
            logger.error(f"Task {task.name} failed: {e}")

        completed_at = datetime.now(timezone.utc)
        duration_ms = int((completed_at - started_at).total_seconds() * 1000)

        result = TaskResult(
            task_name=task.name,
            success=success,
            started_at=started_at,
            completed_at=completed_at,
            result=result_data,
            error=error,
            duration_ms=duration_ms,
        )

        task.status = TaskStatus.IDLE if success else TaskStatus.FAILED
        task.update_next_run()

        self._task_results.append(result)
        if len(self._task_results) > self._max_results:
            self._task_results = self._task_results[-self._max_results:]

        await self._notify_listeners(result)

        return result

    async def _send_heartbeat(self) -> None:
        try:
            import psutil
            health = HealthCheckDTO(
                device_id=self.device_id,
                status="healthy",
                uptime_seconds=self._get_uptime_seconds(),
                cpu_usage=psutil.cpu_percent(),
                memory_usage=psutil.virtual_memory().percent,
                disk_usage=psutil.disk_usage("/").percent,
                active_sessions=0,
                pending_alerts=0,
                last_heartbeat=datetime.now(timezone.utc),
            )
            await self.sync_service.send_heartbeat(health)
        except ImportError:
            health = HealthCheckDTO(
                device_id=self.device_id,
                status="healthy",
                uptime_seconds=self._get_uptime_seconds(),
                cpu_usage=0.0,
                memory_usage=0.0,
                disk_usage=0.0,
                active_sessions=0,
                pending_alerts=0,
            )
            await self.sync_service.send_heartbeat(health)
        except Exception as e:
            logger.error(f"Heartbeat failed: {e}")

    def _get_uptime_seconds(self) -> int:
        try:
            import psutil
            return int(psutil.boot_time())
        except Exception:
            return 0

    async def _scheduler_loop(self) -> None:
        while self._running:
            try:
                for task in self._tasks.values():
                    if task.should_run():
                        asyncio.create_task(self._execute_task(task))

                heartbeat_task = self._tasks.get("heartbeat")
                if heartbeat_task and heartbeat_task.should_run():
                    asyncio.create_task(self._send_heartbeat())
                    heartbeat_task.update_next_run()

                await asyncio.sleep(5)
            except Exception as e:
                logger.error(f"Scheduler error: {e}")
                await asyncio.sleep(10)

    async def start(self) -> None:
        if self._running:
            logger.warning("Scheduler already running")
            return

        self._running = True
        self._scheduler_task = asyncio.create_task(self._scheduler_loop())
        logger.info("Sync scheduler started")

    async def stop(self) -> None:
        self._running = False
        if self._scheduler_task:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        logger.info("Sync scheduler stopped")

    async def run_task_now(self, name: str) -> TaskResult | None:
        task = self._tasks.get(name)
        if not task:
            return None
        return await self._execute_task(task)

    def get_results(self, limit: int = 10) -> list[TaskResult]:
        return self._task_results[-limit:]

    def get_stats(self) -> dict:
        total_runs = len(self._task_results)
        successful_runs = sum(1 for r in self._task_results if r.success)
        failed_runs = total_runs - successful_runs
        avg_duration = (
            sum(r.duration_ms for r in self._task_results) / total_runs
            if total_runs > 0
            else 0
        )

        return {
            "total_runs": total_runs,
            "successful_runs": successful_runs,
            "failed_runs": failed_runs,
            "success_rate": (successful_runs / total_runs * 100) if total_runs > 0 else 0,
            "average_duration_ms": avg_duration,
            "active_tasks": sum(1 for t in self._tasks.values() if t.enabled),
            "paused_tasks": sum(1 for t in self._tasks.values() if not t.enabled),
        }
