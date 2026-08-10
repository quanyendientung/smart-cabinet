"""Sync API endpoints for full and incremental synchronization."""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.core.config import get_settings
from app.models.user import User
from app.models.order import MedicationOrder
from app.models.inventory import Inventory
from app.his import FHIRApiClient, FhirSynchronizationService
from app.schemas.order import project_order

router = APIRouter(prefix="/sync", tags=["Synchronization"])
settings = get_settings()


def _orders_for_device(db: Session, device_id: str) -> list[MedicationOrder]:
    """Return all MedicationOrder rows that touch the given device.

    The redesigned model has no `MedicationOrder.device_id` column.
    The device association now lives on `Inventory.device_id`, joined
    through `OrderItem.medication_id`. We collect every order whose
    first/only item points at an inventory row on this device.
    """
    from app.models.order import OrderItem

    medication_ids = [
        row[0]
        for row in db.query(Inventory.medication_id)
        .filter(Inventory.device_id == device_id)
        .all()
    ]
    if not medication_ids:
        return []
    return (
        db.query(MedicationOrder)
        .join(OrderItem, OrderItem.order_id == MedicationOrder.id)
        .filter(OrderItem.medication_id.in_(medication_ids))
        .all()
    )


def _serialize_order_for_sync(order: MedicationOrder) -> dict:
    """Project a MedicationOrder into the legacy camelCase sync wire shape.

    Returns only the fields the edge controller consumes; anything else
    is dropped to avoid leaking internal fields over the wire.
    """
    flat = project_order(order, order.order_items[0] if order.order_items else None)
    return {
        "orderId": flat["id"],
        "patientId": flat["patient_id"],
        "patientName": flat["patient_name"],
        "medicationCode": flat["medication_code"],
        "medicationName": flat["drug_name"],
        "dosage": flat["dosage"],
        "route": flat["route"],
        "frequency": flat["frequency"],
        "prescribedBy": flat["prescribed_by"],
        "binId": flat["bin_id"],
        "quantityOrdered": flat["quantity_ordered"],
        "quantityDispensed": flat["quantity_dispensed"],
        "controlledLevel": flat["controlled_level"],
        "status": flat["status"],
        "instructions": flat["instructions"],
        "startTime": flat["start_time"].isoformat() if flat["start_time"] else None,
        "endTime": flat["end_time"].isoformat() if flat["end_time"] else None,
    }


def _serialize_order_minimal(order: MedicationOrder) -> dict:
    """Subset used by incremental sync — only the changed bits."""
    flat = project_order(order, order.order_items[0] if order.order_items else None)
    return {
        "orderId": flat["id"],
        "patientId": flat["patient_id"],
        "patientName": flat["patient_name"],
        "medicationCode": flat["medication_code"],
        "medicationName": flat["drug_name"],
        "quantityOrdered": flat["quantity_ordered"],
        "quantityDispensed": flat["quantity_dispensed"],
        "status": flat["status"],
    }


@router.get("/full")
async def full_sync(
    device_id: Optional[str] = None,
    since: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Perform a full sync of all data for a device."""
    last_sync = None
    if since:
        try:
            last_sync = datetime.fromisoformat(since.replace('Z', '+00:00'))
        except ValueError:
            last_sync = None

    # Sync users
    user_query = db.query(User)
    if last_sync:
        user_query = user_query.filter(User.updated_at >= last_sync)
    users = user_query.all()

    # Sync orders for device
    if device_id:
        orders = _orders_for_device(db, device_id)
        if last_sync:
            orders = [o for o in orders if o.updated_at and o.updated_at >= last_sync]
    else:
        order_query = db.query(MedicationOrder)
        if last_sync:
            order_query = order_query.filter(MedicationOrder.updated_at >= last_sync)
        orders = order_query.all()

    return {
        "syncId": str(uuid.uuid4()),
        "lastSyncTime": datetime.utcnow().isoformat(),
        "hasMore": False,
        "users": [
            {
                "userId": u.id,
                "employeeId": u.employee_code,
                "username": u.username,
                "fullName": u.full_name,
                "role": u.role.value if hasattr(u.role, 'value') else u.role,
                "department": u.department,
                "email": u.email,
                "phone": u.phone,
                "controlledLevels": u.controlled_levels or [],
                "status": u.status.value if hasattr(u.status, 'value') else u.status,
                "isTwoPersonRequired": u.is_two_person_required,
                "createdAt": u.created_at.isoformat() if u.created_at else None,
                "updatedAt": u.updated_at.isoformat() if u.updated_at else None,
                "faceTemplateIds": u.face_template_ids or [],
            }
            for u in users
        ],
        "orders": [_serialize_order_for_sync(o) for o in orders],
    }


@router.get("/incremental")
async def incremental_sync(
    device_id: str,
    since: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Perform an incremental sync of changed data."""
    last_sync = None
    if since:
        try:
            last_sync = datetime.fromisoformat(since.replace('Z', '+00:00'))
        except ValueError:
            last_sync = None

    # Get updated users
    user_query = db.query(User)
    if last_sync:
        user_query = user_query.filter(User.updated_at >= last_sync)
    users = user_query.all()

    # Get updated orders for this device
    orders = _orders_for_device(db, device_id)
    if last_sync:
        orders = [o for o in orders if o.updated_at and o.updated_at >= last_sync]

    return {
        "syncId": str(uuid.uuid4()),
        "lastSyncTime": datetime.utcnow().isoformat(),
        "hasMore": False,
        "users": [
            {
                "userId": u.id,
                "employeeId": u.employee_code,
                "username": u.username,
                "fullName": u.full_name,
                "role": u.role.value if hasattr(u.role, 'value') else u.role,
                "department": u.department,
                "controlledLevels": u.controlled_levels or [],
                "status": u.status.value if hasattr(u.status, 'value') else u.status,
                "isTwoPersonRequired": u.is_two_person_required,
                "updatedAt": u.updated_at.isoformat() if u.updated_at else None,
            }
            for u in users
        ],
        "orders": [_serialize_order_minimal(o) for o in orders],
    }


@router.post("/his/patient/{mrn}")
async def sync_patient_from_his(
    mrn: str,
    mrn_system: str = Query(default="http://hospital.example.com/mrn", description="MRN identifier system"),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Synchronize a patient from the Hospital Information System via FHIR.
    
    Fetches patient demographics and active medication orders from the HIS
    and creates/updates the patient record in the local database.
    """
    if not settings.his_enabled:
        raise HTTPException(
            status_code=503,
            detail="HIS integration is not enabled"
        )
    
    fhir_client = FHIRApiClient(
        base_url=settings.his_base_url,
        client_id=settings.his_api_key or "client_id",
        client_secret="client_secret",
        token_url=f"{settings.his_base_url}/oauth2/token"
    )
    
    try:
        sync_service = FhirSynchronizationService(fhir_client)
        patient = await sync_service.synchronize_patient(db, mrn_system, mrn)
        
        return {
            "status": "success",
            "patientId": patient.id,
            "mrn": patient.mrn,
            "name": patient.full_name,
            "syncedAt": datetime.utcnow().isoformat(),
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sync failed: {str(e)}")
    finally:
        await fhir_client.close()


@router.post("/his/patient/{mrn}/orders")
async def sync_patient_orders_from_his(
    mrn: str,
    mrn_system: str = Query(default="http://hospital.example.com/mrn", description="MRN identifier system"),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Synchronize active medication orders for a patient from the HIS via FHIR.
    
    Fetches active MedicationRequests from the HIS and creates local order records.
    """
    if not settings.his_enabled:
        raise HTTPException(
            status_code=503,
            detail="HIS integration is not enabled"
        )
    
    fhir_client = FHIRApiClient(
        base_url=settings.his_base_url,
        client_id=settings.his_api_key or "client_id",
        client_secret="client_secret",
        token_url=f"{settings.his_base_url}/oauth2/token"
    )
    
    try:
        sync_service = FhirSynchronizationService(fhir_client)
        
        patient = await sync_service.synchronize_patient(db, mrn_system, mrn)
        orders = await sync_service.synchronize_patient_orders(db, patient, mrn_system, mrn)
        
        return {
            "status": "success",
            "patientId": patient.id,
            "ordersCreated": len(orders),
            "orderIds": [o.id for o in orders],
            "syncedAt": datetime.utcnow().isoformat(),
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sync failed: {str(e)}")
    finally:
        await fhir_client.close()
