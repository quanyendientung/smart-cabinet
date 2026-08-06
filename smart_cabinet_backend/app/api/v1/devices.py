"""Device management API endpoints."""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.device import Device
from app.schemas.device import DeviceRegistration, DeviceResponse, HealthCheck
from app.api.v1.websocket import manager

router = APIRouter(prefix="/devices", tags=["Devices"])


@router.post("/register", response_model=dict)
async def register_device(
    registration: DeviceRegistration,
    db: Session = Depends(get_db)
):
    """Register a new Smart Cabinet device."""
    # Check if device already exists
    existing = db.query(Device).filter(Device.id == registration.device_id).first()
    if existing:
        existing.is_registered = True
        existing.last_heartbeat = datetime.utcnow()
        db.commit()
        return {"deviceId": existing.id, "status": "updated"}
    
    device = Device(
        id=registration.device_id,
        device_name=registration.device_name,
        device_type=registration.device_type,
        firmware_version=registration.firmware_version,
        hardware_version=registration.hardware_version,
        location=registration.location,
        department=registration.department,
        capabilities=",".join(registration.capabilities),
        is_registered=True,
        is_online=True,
        status="active",
        last_heartbeat=datetime.utcnow(),
    )
    
    db.add(device)
    db.commit()
    db.refresh(device)
    
    return {"deviceId": device.id, "status": "created"}


@router.get("/{device_id}/status")
async def get_device_status(
    device_id: str,
    db: Session = Depends(get_db),
):
    """Get device status. Public — used by dashboards and monitors to
    surface reachability before a clinician logs in."""
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    return {
        "deviceId": device.id,
        "deviceName": device.device_name,
        "isOnline": device.is_online,
        "status": device.status,
        "lastHeartbeat": device.last_heartbeat.isoformat() if device.last_heartbeat else None,
    }


@router.post("/{device_id}/heartbeat")
async def device_heartbeat(
    device_id: str,
    health: HealthCheck,
    db: Session = Depends(get_db)
):
    """Receive device heartbeat and health status."""
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    device.is_online = health.status == "healthy"
    device.last_heartbeat = datetime.utcnow()
    device.uptime_seconds = health.uptime_seconds
    device.cpu_usage = health.cpu_usage
    device.memory_usage = health.memory_usage
    device.disk_usage = health.disk_usage
    device.temperature = health.temperature
    
    db.commit()
    
    return {"status": "ok"}


@router.get("/{device_id}/config")
async def get_device_config(
    device_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Get device configuration."""
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    return {
        "deviceId": device.id,
        "deviceName": device.device_name,
        "location": device.location,
        "department": device.department,
        "capabilities": device.capabilities.split(",") if device.capabilities else [],
    }


@router.post("/{device_id}/unlock")
async def remote_unlock_device(
    device_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Transmit hardware actuation directive to unlock the specified edge device.
    
    This endpoint acts as a REST-to-WebSocket bridge, sending an UNLOCK_DOOR
    command to the edge device via its established WebSocket connection.
    """
    # Verify device exists
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Build unlock command payload
    unlock_command = {
        "type": "command",
        "command": "UNLOCK_DOOR",
        "device_id": device_id,
        "timestamp": datetime.utcnow().isoformat(),
        "issued_by": current_user_id,
    }
    
    # Send command via WebSocket
    try:
        # Device connections are stored by device_id in user_connections
        await manager.send_personal(unlock_command, device_id)
        return {
            "status": "success",
            "message": f"Unlock directive propagated to edge device {device_id}",
            "command_id": str(uuid.uuid4()),
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to transmit actuation directive: {str(e)}"
        )
