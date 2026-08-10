"""Device management API endpoints.

Phase A / Step 4 changes
------------------------
* ``/register`` now requires an administrator (was unauthenticated),
  generates a per-device shared secret on first registration, persists
  it as a bcrypt hash, and returns the plaintext exactly once. Emits a
  ``device.registered`` audit event.
* ``/heartbeat`` now requires a device-scoped JWT (issued by
  ``/auth/device``). Replaces the previous completely-open endpoint
  that let anyone mark a cabinet online/offline. Audit 1 HIGH #7.
* ``/status`` now requires a clinical/admin caller (was public). The
  payload is operational data only (online flag, last heartbeat), no
  PHI, but it surfaces the device's reachability status and we no
  longer want unauthenticated probes.
* ``/config`` now requires any clinical-or-admin caller.
* ``/unlock`` is restricted to pharmacist-or-admin - previously any
  authenticated user could unlock any cabinet. Audit 1 HIGH #2.
"""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status, Query
from sqlalchemy.orm import Session

from app.core.capabilities import parse_capabilities, serialize_capabilities
from app.core.database import get_db
from app.core.permissions import (
    require_admin,
    require_clinical_or_admin,
    require_pharmacist_or_admin,
)
from app.core.security import (
    decode_token,
    hash_device_secret,
    oauth2_scheme,
)
from app.models.device import Device
from app.models.user import User
from app.schemas.device import DeviceRegistration, HealthCheck
from app.services.audit import record_audit_event
from app.api.v1.websocket import manager

router = APIRouter(prefix="/devices", tags=["Devices"])


def _client_ip(request: Request) -> Optional[str]:
    """Best-effort client IP - prefer the X-Forwarded-For header."""
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


# ---------------------------------------------------------------------------
# Device authentication (JWT issued by /auth/device)
# ---------------------------------------------------------------------------


async def require_device_jwt(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Device:
    """Resolve the caller as the Device referenced by the JWT ``sub``.

    Re-validates:
      * JWT signature / expiry
      * ``type == "device"`` claim
      * the Device row exists, is_registered, and status is "online"

    Returns the Device on success; raises 401 otherwise. Audit 1 HIGH #7.
    """
    payload = decode_token(token)
    if payload is None or payload.get("type") != "device":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device token required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    device_id = payload.get("sub")
    if not device_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device token missing subject",
        )

    device = db.query(Device).filter(Device.id == device_id).first()
    if device is None or not device.is_registered:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device not registered",
        )
    if device.status != "online" and device.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Device is not activated",
        )
    return device


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

from app.schemas.device import DeviceResponse  # noqa: F401


@router.get("/", response_model=list[DeviceResponse])
async def list_devices(
    status_filter: Optional[str] = Query(None, alias="status"),
    location: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_clinical_or_admin),
):
    """List all registered devices. Restricted to clinical / admin callers.

    Phase A / Step 7: added to support the DevicesPage in the Admin
    Dashboard, which previously consumed mock data.
    """
    query = db.query(Device).filter(Device.is_registered == True)

    if status_filter:
        query = query.filter(Device.status == status_filter)
    if location:
        query = query.filter(Device.location.ilike(f"%{location}%"))
    if department:
        query = query.filter(Device.department == department)

    return query.order_by(Device.device_name).all()


@router.post("/register", response_model=dict)
async def register_device(
    registration: DeviceRegistration,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Register a new Smart Cabinet device. Admin-only.

    On first registration a per-device shared secret is generated and
    returned to the caller exactly once in the response body. The
    plaintext is never persisted; only the bcrypt hash is stored on
    the Device row. Subsequent calls return ``status=updated`` and do
    NOT rotate the secret - rotation is a separate flow (deferred to
    a future hardening step).
    """
    existing = db.query(Device).filter(Device.id == registration.device_id).first()

    if existing:
        existing.is_registered = True
        existing.last_heartbeat = datetime.utcnow()
        db.commit()
        record_audit_event(
            db,
            event_type="device.registration.duplicate",
            device_id=existing.id,
            user_id=admin.id,
            severity="INFO",
            details={"device_name": existing.device_name},
            ip_address=_client_ip(request),
        )
        db.commit()
        return {"deviceId": existing.id, "status": "updated"}

    device_secret_plain = uuid.uuid4().hex + uuid.uuid4().hex  # 64 hex chars
    hashed_secret, prefix = hash_device_secret(device_secret_plain)

    device = Device(
        id=registration.device_id,
        device_name=registration.device_name,
        device_type=registration.device_type,
        firmware_version=registration.firmware_version,
        hardware_version=registration.hardware_version,
        location=registration.location,
        department=registration.department,
        capabilities=serialize_capabilities(registration.capabilities),
        is_registered=True,
        is_online=True,
        status="active",
        last_heartbeat=datetime.utcnow(),
        device_secret_hash=hashed_secret,
        device_secret_prefix=prefix,
    )

    db.add(device)
    db.flush()  # surface unique-constraint errors before audit insert
    record_audit_event(
        db,
        event_type="device.registered",
        device_id=device.id,
        user_id=admin.id,
        severity="INFO",
        details={
            "device_name": device.device_name,
            "department": device.department,
            "secret_prefix": prefix,
        },
        ip_address=_client_ip(request),
    )
    db.commit()
    db.refresh(device)

    return {
        "deviceId": device.id,
        "status": "created",
        # Plaintext secret returned ONCE. Caller must persist it
        # securely on the edge controller. The backend never stores it.
        "deviceSecret": device_secret_plain,
        "deviceSecretPrefix": prefix,
    }


@router.get("/{device_id}/status")
async def get_device_status(
    device_id: str,
    db: Session = Depends(get_db),
    _user: User = Depends(require_clinical_or_admin),
):
    """Get device status. Restricted to clinical / admin callers.

    Operational payload only - online flag, last heartbeat - no PHI.
    """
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
    request: Request,
    db: Session = Depends(get_db),
    device: Device = Depends(require_device_jwt),
):
    """Receive device heartbeat. Requires a device-scoped JWT.

    The device_id in the URL must match the JWT ``sub`` (a heartbeat
    cannot update a different cabinet). Failures and notable health
    states (cpu/memory/disk above 90%, temperature outside range)
    are recorded in the audit log.
    """
    if device.id != device_id:
        record_audit_event(
            db,
            event_type="device.heartbeat.mismatch",
            device_id=device_id,
            severity="WARNING",
            details={"token_subject": device.id, "url_device_id": device_id},
            ip_address=_client_ip(request),
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token does not match URL device",
        )

    device.is_online = health.status == "healthy"
    device.last_heartbeat = datetime.utcnow()
    device.uptime_seconds = health.uptime_seconds
    device.cpu_usage = health.cpu_usage
    device.memory_usage = health.memory_usage
    device.disk_usage = health.disk_usage
    device.temperature = health.temperature

    # Phase B / Step 1: emit device-offline bell alert when the
    # heartbeat reports an unhealthy device. The rule itself
    # deduplicates so we don't push a row on every degraded poll.
    if health.status != "healthy":
        try:
            from app.services.alert_rules import emit_device_offline
            emit_device_offline(
                db,
                device_id=device.id,
                device_name=device.device_name,
                last_heartbeat=device.last_heartbeat,
            )
        except Exception as _alert_exc:  # pragma: no cover - best effort
            import logging as _logging
            _logging.getLogger(__name__).warning(
                "device-offline alert failed: %s", _alert_exc
            )

    # Surface persistent degraded health into the audit log so ops can
    # build alerting on it.
    degraded = (
        health.cpu_usage > 90
        or health.memory_usage > 90
        or health.disk_usage > 90
        or (health.temperature is not None and health.temperature > 70)
    )
    if degraded or health.status != "healthy":
        record_audit_event(
            db,
            event_type="device.health.degraded",
            device_id=device.id,
            severity="WARNING" if degraded else "INFO",
            details={
                "status": health.status,
                "cpu": health.cpu_usage,
                "memory": health.memory_usage,
                "disk": health.disk_usage,
                "temperature": health.temperature,
            },
            ip_address=_client_ip(request),
        )

    db.commit()

    return {"status": "ok"}


@router.get("/{device_id}/config")
async def get_device_config(
    device_id: str,
    db: Session = Depends(get_db),
    _user: User = Depends(require_clinical_or_admin),
):
    """Get device configuration. Restricted to clinical / admin callers."""
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    return {
        "deviceId": device.id,
        "deviceName": device.device_name,
        "location": device.location,
        "department": device.department,
        "capabilities": list(parse_capabilities(device.capabilities)),
    }


@router.post("/{device_id}/unlock")
async def remote_unlock_device(
    device_id: str,
    request: Request,
    db: Session = Depends(get_db),
    actor: User = Depends(require_pharmacist_or_admin),
):
    """Transmit an UNLOCK_DOOR command to the edge device.

    Restricted to pharmacist-or-admin - previously any authenticated
    user could unlock any cabinet. Audit 1 HIGH #2. Emits an
    ``device.unlock`` audit event capturing the actor, target, and
    issued command id.
    """
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    command_id = str(uuid.uuid4())
    unlock_command = {
        "type": "command",
        "command": "UNLOCK_DOOR",
        "device_id": device_id,
        "timestamp": datetime.utcnow().isoformat(),
        "issued_by": actor.id,
        "command_id": command_id,
    }

    try:
        await manager.send_personal(unlock_command, device_id)
    except Exception as exc:
        record_audit_event(
            db,
            event_type="device.unlock.failed",
            device_id=device_id,
            user_id=actor.id,
            severity="ERROR",
            details={"command_id": command_id, "error": str(exc)},
            ip_address=_client_ip(request),
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to transmit actuation directive: {str(exc)}",
        )

    record_audit_event(
        db,
        event_type="device.unlock",
        device_id=device_id,
        user_id=actor.id,
        severity="WARNING",  # unlocking is high-impact
        details={"command_id": command_id, "actor_role": actor.role.value if hasattr(actor.role, "value") else str(actor.role)},
        ip_address=_client_ip(request),
    )
    db.commit()

    return {
        "status": "success",
        "message": f"Unlock directive propagated to edge device {device_id}",
        "command_id": command_id,
    }