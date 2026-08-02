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
from app.his import FHIRApiClient, FhirSynchronizationService

router = APIRouter(prefix="/sync", tags=["Synchronization"])
settings = get_settings()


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
        last_sync = datetime.fromisoformat(since.replace('Z', '+00:00'))
    
    # Sync users
    user_query = db.query(User)
    if last_sync:
        user_query = user_query.filter(User.updated_at >= last_sync)
    users = user_query.all()
    
    # Sync orders for device
    order_query = db.query(MedicationOrder)
    if device_id:
        order_query = order_query.filter(MedicationOrder.device_id == device_id)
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
        "orders": [
            {
                "orderId": o.id,
                "patientId": o.patient_id,
                "patientName": o.patient_name,
                "medicationCode": o.drug_code,
                "medicationName": o.drug_name,
                "dosage": o.dosage,
                "route": o.route,
                "frequency": o.frequency,
                "prescribedBy": o.prescribed_by,
                "binId": o.bin_id,
                "quantityOrdered": o.quantity_ordered,
                "quantityDispensed": o.quantity_dispensed,
                "controlledLevel": o.controlled_level,
                "status": o.status.value if hasattr(o.status, 'value') else o.status,
                "instructions": o.instructions,
                "startTime": o.start_time.isoformat() if o.start_time else None,
                "endTime": o.end_time.isoformat() if o.end_time else None,
            }
            for o in orders
        ],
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
        last_sync = datetime.fromisoformat(since.replace('Z', '+00:00'))
    
    # Get updated users
    user_query = db.query(User)
    if last_sync:
        user_query = user_query.filter(User.updated_at >= last_sync)
    users = user_query.all()
    
    # Get updated orders
    order_query = db.query(MedicationOrder).filter(MedicationOrder.device_id == device_id)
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
                "controlledLevels": u.controlled_levels or [],
                "status": u.status.value if hasattr(u.status, 'value') else u.status,
                "isTwoPersonRequired": u.is_two_person_required,
                "updatedAt": u.updated_at.isoformat() if u.updated_at else None,
            }
            for u in users
        ],
        "orders": [
            {
                "orderId": o.id,
                "patientId": o.patient_id,
                "patientName": o.patient_name,
                "medicationCode": o.drug_code,
                "medicationName": o.drug_name,
                "quantityOrdered": o.quantity_ordered,
                "quantityDispensed": o.quantity_dispensed,
                "status": o.status.value if hasattr(o.status, 'value') else o.status,
            }
            for o in orders
        ],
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
