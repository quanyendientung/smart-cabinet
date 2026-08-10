"""WebSocket endpoints for real-time updates."""

import json
from typing import Dict, Set, Any
from datetime import datetime
from enum import Enum

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session
import asyncio

from app.core.database import get_db, SessionLocal
from app.core.security import decode_token

router = APIRouter(tags=["WebSocket"])


class EventType(str, Enum):
    """WebSocket event types."""

    DISPENSE_EVENT = "dispense_event"
    INVENTORY_UPDATE = "inventory_update"
    DEVICE_STATUS = "device_status"
    ALERT = "alert"
    ORDER_UPDATE = "order_update"
    SYNC_COMPLETE = "sync_complete"
    NOTIFICATION = "notification"


class ConnectionManager:
    """Manages WebSocket connections."""

    def __init__(self):
        # Connections grouped by room/topic
        self.active_connections: Dict[str, Set[WebSocket]] = {
            "dispense": set(),
            "inventory": set(),
            "devices": set(),
            "alerts": set(),
            "orders": set(),
            "notifications": set(),
            "all": set(),
        }
        self.user_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, room: str = "all", user_id: str = None):
        """Accept and register a new connection."""
        await websocket.accept()
        if room in self.active_connections:
            self.active_connections[room].add(websocket)
        self.active_connections["all"].add(websocket)

        if user_id:
            self.user_connections[user_id] = websocket

    def disconnect(self, websocket: WebSocket, room: str = "all", user_id: str = None):
        """Remove a connection."""
        if room in self.active_connections:
            self.active_connections[room].discard(websocket)
        self.active_connections["all"].discard(websocket)

        if user_id and user_id in self.user_connections:
            del self.user_connections[user_id]

    async def send_personal(self, message: dict, user_id: str):
        """Send message to a specific user."""
        if user_id in self.user_connections:
            websocket = self.user_connections[user_id]
            try:
                await websocket.send_json(message)
            except Exception:
                self.disconnect(websocket, user_id=user_id)

    async def broadcast(self, message: dict, room: str = "all"):
        """Broadcast message to all connections in a room."""
        if room not in self.active_connections:
            room = "all"

        disconnected = []
        for connection in self.active_connections[room]:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)

        # Clean up disconnected
        for conn in disconnected:
            self.active_connections[room].discard(conn)
            self.active_connections["all"].discard(conn)

    async def send_to_role(self, message: dict, role: str):
        """Send message to users with specific role."""
        # This would need user session tracking to implement properly
        await self.broadcast(message, room="all")


# Global connection manager instance
manager = ConnectionManager()


def create_event(event_type: EventType, data: Any, action: str = "update") -> dict:
    """Create a standardized event message."""
    return {
        "type": event_type.value,
        "action": action,
        "data": data,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(None),
):
    """
    Main WebSocket endpoint for real-time updates.

    Connect with: ws://host/api/v1/ws?token=<jwt_token>

    Subscribe to rooms using messages:
    {
        "action": "subscribe",
        "room": "dispense" | "inventory" | "devices" | "alerts" | "orders" | "all"
    }
    """
    # Authenticate
    user_id = None
    if token:
        try:
            payload = decode_token(token)
            user_id = payload.get("sub")
        except Exception:
            pass

    room = "all"
    await manager.connect(websocket, room=room, user_id=user_id)

    # Send connection confirmation
    await websocket.send_json(create_event(
        EventType.ALERT,
        {"message": "Connected", "user_id": user_id},
        action="connected"
    ))

    try:
        while True:
            data = await websocket.receive_text()

            try:
                message = json.loads(data)
                action = message.get("action")

                if action == "subscribe":
                    room = message.get("room", "all")
                    manager.disconnect(websocket, room="all", user_id=user_id)
                    await manager.connect(websocket, room=room, user_id=user_id)
                    await websocket.send_json(create_event(
                        EventType.ALERT,
                        {"message": f"Subscribed to {room}"},
                        action="subscribed"
                    ))

                elif action == "unsubscribe":
                    room = message.get("room", "all")
                    manager.disconnect(websocket, room=room, user_id=user_id)
                    await websocket.send_json(create_event(
                        EventType.ALERT,
                        {"message": f"Unsubscribed from {room}"},
                        action="unsubscribed"
                    ))

                elif action == "ping":
                    await websocket.send_json({"type": "pong", "timestamp": datetime.utcnow().isoformat()})

            except json.JSONDecodeError:
                await websocket.send_json(create_event(
                    EventType.ALERT,
                    {"error": "Invalid JSON"},
                    action="error"
                ))

    except WebSocketDisconnect:
        manager.disconnect(websocket, room=room, user_id=user_id)


@router.websocket("/ws/devices")
async def device_websocket(websocket: WebSocket, device_id: str = Query(...)):
    """
    WebSocket endpoint for device-specific updates.

    Connect with: ws://host/api/v1/ws/devices?device_id=<device_id>
    """
    await manager.connect(websocket, room="devices", user_id=device_id)

    try:
        while True:
            data = await websocket.receive_text()
            # Device sends status updates
            try:
                message = json.loads(data)
                if message.get("type") == "status_update":
                    # Broadcast to all monitoring this device
                    await manager.broadcast(create_event(
                        EventType.DEVICE_STATUS,
                        {
                            "device_id": device_id,
                            "status": message.get("status"),
                            "metrics": message.get("metrics", {}),
                        }
                    ), room="devices")
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket, room="devices", user_id=device_id)


# Helper functions to broadcast events from other parts of the application

async def broadcast_dispense_event(event_data: dict):
    """Broadcast a dispense event to all subscribers."""
    await manager.broadcast(create_event(
        EventType.DISPENSE_EVENT,
        event_data,
        action="created"
    ), room="dispense")


async def broadcast_inventory_update(inventory_data: dict):
    """Broadcast inventory changes to all subscribers."""
    await manager.broadcast(create_event(
        EventType.INVENTORY_UPDATE,
        inventory_data,
        action="updated"
    ), room="inventory")

    # Also send to alerts if low stock
    if inventory_data.get("stock_status") in ["low", "critical", "out_of_stock"]:
        await manager.broadcast(create_event(
            EventType.ALERT,
            {
                "alert_type": "low_stock",
                **inventory_data
            },
            action="alert"
        ), room="alerts")


async def broadcast_device_status(device_id: str, status: dict):
    """Broadcast device status changes."""
    await manager.broadcast(create_event(
        EventType.DEVICE_STATUS,
        {
            "device_id": device_id,
            **status
        },
        action="status_update"
    ), room="devices")


async def broadcast_alert(alert_data: dict):
    """Broadcast system alerts."""
    await manager.broadcast(create_event(
        EventType.ALERT,
        alert_data,
        action="alert"
    ), room="alerts")


async def broadcast_order_update(order_data: dict):
    """Broadcast order updates."""
    await manager.broadcast(create_event(
        EventType.ORDER_UPDATE,
        order_data,
        action="updated"
    ), room="orders")


async def broadcast_notification(notification_data: dict, *, user_id: str = None):
    """Push a notification event to a specific user (or everyone).

    The payload mirrors the notification's wire format so the
    admin-dashboard bell can drop the row straight into state without
    a re-fetch. ``user_id`` is matched against
    ``manager.user_connections``; if missing, the event is broadcast
    to the ``notifications`` room (clients subscribed to ``all`` or
    ``notifications`` pick it up).
    """
    message = create_event(
        EventType.NOTIFICATION,
        notification_data,
        action="created",
    )
    if user_id:
        await manager.send_personal(message, user_id)
    await manager.broadcast(message, room="notifications")
