"""
HIS Integration API Endpoints

REST API endpoints for HIS integration (HL7/FHIR).
"""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.his.hl7_parser import HL7Parser
from app.his.order_sync import OrderSynchronizer, SyncResult

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/his", tags=["HIS Integration"])


@router.post("/hl7/orders")
async def receive_hl7_order(
    hl7_message: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    device_id: str = Query(..., description="Device ID for order routing")
):
    """
    Receive HL7 order message (ORM, RDE).
    
    Processes incoming HL7 v2.x messages and creates medication orders.
    Returns an ACK message indicating success or failure.
    """
    parser = HL7Parser()
    synchronizer = OrderSynchronizer(db, device_id, parser)
    
    try:
        # Validate message
        if not hl7_message.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Empty HL7 message"
            )
        
        # Parse and sync
        result = synchronizer.sync_from_hl7(hl7_message)
        
        # Create ACK
        ack = parser.create_ack_message(
            message_id=datetime.now().strftime("%Y%m%d%H%M%S"),
            ack_code="AA" if result.success else "AE"
        )
        
        return {
            "status": "success" if result.success else "partial",
            "orders_created": result.orders_created,
            "orders_failed": result.orders_failed,
            "errors": result.errors,
            "ack_message": ack
        }
        
    except ValueError as e:
        logger.error(f"Invalid HL7 message: {e}")
        ack = parser.create_ack_message(
            message_id=datetime.now().strftime("%Y%m%d%H%M%S"),
            ack_code="AR"
        )
        return {
            "status": "rejected",
            "error": str(e),
            "ack_message": ack
        }


@router.post("/hl7/batch")
async def receive_hl7_batch(
    messages: list[str],
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    device_id: str = Query(..., description="Device ID for order routing")
):
    """
    Receive batch of HL7 order messages.
    
    Processes multiple HL7 messages and returns aggregated results.
    """
    parser = HL7Parser()
    synchronizer = OrderSynchronizer(db, device_id, parser)
    
    results = []
    total_created = 0
    total_failed = 0
    all_errors = []
    
    for hl7_message in messages:
        try:
            result = synchronizer.sync_from_hl7(hl7_message)
            total_created += result.orders_created
            total_failed += result.orders_failed
            all_errors.extend(result.errors)
            results.append({
                "status": "success" if result.success else "partial",
                "orders": result.orders_created
            })
        except Exception as e:
            results.append({
                "status": "error",
                "error": str(e)
            })
            total_failed += 1
    
    return {
        "total_messages": len(messages),
        "orders_created": total_created,
        "orders_failed": total_failed,
        "results": results,
        "all_errors": all_errors
    }


@router.post("/fhir/sync")
async def sync_fhir_orders(
    patient_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
    device_id: str = Query(..., description="Device ID for order routing"),
    fhir_base_url: str = Query(..., description="FHIR server base URL"),
    fhir_api_key: Optional[str] = Query(None, description="FHIR API key")
):
    """
    Synchronize medication orders from FHIR server.
    
    Fetches active MedicationRequest resources and creates orders.
    """
    from app.his.fhir_client import FHIRClient
    
    try:
        async with FHIRClient(fhir_base_url, fhir_api_key) as client:
            synchronizer = OrderSynchronizer(db, device_id)
            result = await synchronizer.sync_from_fhir(client, patient_id)
            
            return {
                "status": "success" if result.success else "partial",
                "orders_created": result.orders_created,
                "orders_failed": result.orders_failed,
                "errors": result.errors
            }
            
    except Exception as e:
        logger.error(f"FHIR sync failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"FHIR sync failed: {str(e)}"
        )


@router.post("/orders/batch")
async def create_orders_batch(
    orders: list[dict],
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
    device_id: str = Query(..., description="Device ID for order routing"),
    source: str = Query("manual", description="Order source")
):
    """
    Create multiple orders from batch data.
    
    Used for manual order entry or bulk import from external systems.
    """
    synchronizer = OrderSynchronizer(db, device_id)
    result = synchronizer.sync_batch(orders, source)
    
    return {
        "status": "success" if result.success else "partial",
        "orders_created": result.orders_created,
        "orders_failed": result.orders_failed,
        "errors": result.errors
    }


@router.get("/medication/lookup")
async def lookup_medication(
    code: str = Query(..., description="Medication code"),
    code_system: str = Query("rxnorm", description="Code system (rxnorm, ndc)"),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Look up medication information by code.
    
    Returns medication details including controlled substance classification.
    """
    from app.his.medication_lookup import MedicationLookupService
    
    try:
        service = MedicationLookupService()
        result = await service.lookup_by_code(code, code_system)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Medication not found: {code}"
            )
        
        return {
            "code": result.code,
            "name": result.name,
            "generic_name": result.generic_name,
            "manufacturer": result.manufacturer,
            "strength": result.strength,
            "dosage_form": result.dosage_form,
            "controlled_level": result.controlled_level,
            "requires_two_person_verification": service.requires_two_person_verification(result.name),
            "is_controlled": service.is_controlled(result.name)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Medication lookup failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/medication/search")
async def search_medications(
    query: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(10, ge=1, le=50),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Search for medications by name.
    
    Returns list of matching medications with controlled status.
    """
    from app.his.medication_lookup import MedicationLookupService
    
    try:
        service = MedicationLookupService()
        results = await service.search_medications(query, limit)
        
        return {
            "query": query,
            "count": len(results),
            "results": [
                {
                    "code": med.code,
                    "name": med.name,
                    "controlled_level": med.controlled_level,
                    "is_controlled": service.is_controlled(med.name),
                    "requires_two_person": service.requires_two_person_verification(med.name)
                }
                for med in results
            ]
        }
        
    except Exception as e:
        logger.error(f"Medication search failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/validate/controlled")
async def validate_controlled_medication(
    drug_name: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Validate controlled substance status.
    
    Checks if a medication is controlled and returns the schedule level.
    """
    from app.his.medication_lookup import MedicationLookupService
    
    service = MedicationLookupService()
    controlled_level = service.detect_controlled(drug_name)
    
    return {
        "drug_name": drug_name,
        "is_controlled": controlled_level != "none",
        "controlled_level": controlled_level,
        "requires_two_person_verification": service.requires_two_person_verification(drug_name),
        "schedule_name": _get_schedule_name(controlled_level)
    }


def _get_schedule_name(level: str) -> str:
    """Get human-readable schedule name."""
    names = {
        "none": "Not Controlled",
        "schedule_1": "Schedule I",
        "schedule_2": "Schedule II",
        "schedule_3": "Schedule III",
        "schedule_4": "Schedule IV",
        "schedule_5": "Schedule V"
    }
    return names.get(level, level)
