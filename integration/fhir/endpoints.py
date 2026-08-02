"""
FHIR Integration API Endpoints
Exposes FHIR R4 endpoints for external system integration
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Header
from pydantic import BaseModel

from .his_service import HISIntegrationService, MappingConfig

router = APIRouter(prefix="/fhir", tags=["FHIR"])

# Pydantic models for request/response
class PatientCreate(BaseModel):
    patient_id: str
    patient_name: str
    date_of_birth: Optional[str] = None
    gender: str = "U"
    address: Optional[str] = None
    phone: Optional[str] = None


class MedicationRequestCreate(BaseModel):
    order_number: str
    patient_id: str
    drug_code: str
    drug_name: str
    quantity_ordered: int
    controlled_level: str = "none"
    priority: str = "normal"
    instructions: Optional[str] = None
    prescriber: Optional[str] = None
    device_id: Optional[str] = None


class DispenseCreate(BaseModel):
    order_id: str
    dispense_event_id: str
    patient_id: str
    actual_quantity: int
    two_person_verified: bool = False
    second_verifier_id: Optional[str] = None
    notes: Optional[str] = None


# FHIR Bundle Response
class FHIRBundleEntry(BaseModel):
    resource: Dict[str, Any]
    fullUrl: Optional[str] = None
    search: Optional[Dict[str, str]] = None


class FHIRBundleResponse(BaseModel):
    resourceType: str = "Bundle"
    type: str = "searchset"
    total: int
    entry: List[FHIRBundleEntry] = []


class FHIROperationOutcome(BaseModel):
    resourceType: str = "OperationOutcome"
    issue: List[Dict[str, Any]]


# Dependency to get HIS service
_his_service: Optional[HISIntegrationService] = None


def get_his_service() -> HISIntegrationService:
    if _his_service is None:
        raise HTTPException(status_code=503, detail="HIS Integration not configured")
    return _his_service


def set_his_service(service: HISIntegrationService):
    global _his_service
    _his_service = service


# ========================================
# FHIR Capability Statement
# ========================================

@router.get("/metadata")
async def get_capability_statement():
    """
    Get FHIR Capability Statement (metadata)
    """
    return {
        "resourceType": "CapabilityStatement",
        "status": "active",
        "date": datetime.utcnow().isoformat(),
        "kind": "instance",
        "fhirVersion": "4.0.1",
        "format": ["application/fhir+json"],
        "rest": [{
            "mode": "server",
            "resource": [
                {"type": "Patient", "interaction": [{"code": "read"}, {"code": "search-type"}]},
                {"type": "MedicationRequest", "interaction": [{"code": "read"}, {"code": "search-type"}, {"code": "create"}]},
                {"type": "MedicationDispense", "interaction": [{"code": "read"}, {"code": "search-type"}, {"code": "create"}]},
            ]
        }]
    }


# ========================================
# Patient Endpoints
# ========================================

@router.get("/Patient")
async def search_patients(
    identifier: Optional[str] = Query(None, description="Patient identifier"),
    name: Optional[str] = Query(None, description="Patient name"),
    birthdate: Optional[str] = Query(None, description="Birth date"),
    gender: Optional[str] = Query(None, description="Gender"),
    _count: int = Query(50, ge=1, le=500, description="Number of results"),
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Search for patients
    """
    try:
        bundle = await service.fhir_client.search_patients(
            identifier=identifier,
            name=name,
            birthdate=birthdate,
            gender=gender,
            _count=_count,
        )
        
        return FHIRBundleResponse(
            type="searchset",
            total=bundle.total,
            entry=[
                FHIRBundleEntry(resource=resource)
                for resource in bundle.resources
            ]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/Patient/{patient_id}")
async def get_patient(
    patient_id: str,
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Get patient by ID
    """
    try:
        patient = await service.fhir_client.get_patient(patient_id)
        return patient
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Patient not found: {e}")


@router.post("/Patient")
async def create_patient(
    patient: Dict[str, Any],
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Create new patient
    """
    try:
        from .fhir.models.fhir_models import Patient
        fhir_patient = Patient(**patient)
        created = await service.fhir_client.create_patient(fhir_patient)
        return created
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ========================================
# MedicationRequest Endpoints
# ========================================

@router.get("/MedicationRequest")
async def search_medication_requests(
    patient: Optional[str] = Query(None, description="Patient reference"),
    status: Optional[str] = Query(None, description="Status filter"),
    authoredafter: Optional[str] = Query(None, alias="authoredafter", description="Orders after date"),
    authoredbefore: Optional[str] = Query(None, alias="authoredbefore", description="Orders before date"),
    _count: int = Query(50, ge=1, le=500),
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Search medication requests (orders)
    """
    try:
        authored_after = datetime.fromisoformat(authoredafter) if authoredafter else None
        authored_before = datetime.fromisoformat(authoredbefore) if authoredbefore else None
        
        bundle = await service.fhir_client.search_medication_requests(
            patient_id=patient,
            status=status,
            authored_after=authored_after,
            authored_before=authored_before,
            _count=_count,
        )
        
        return FHIRBundleResponse(
            type="searchset",
            total=bundle.total,
            entry=[
                FHIRBundleEntry(resource=resource)
                for resource in bundle.resources
            ]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/MedicationRequest/{request_id}")
async def get_medication_request(
    request_id: str,
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Get medication request by ID
    """
    try:
        request = await service.fhir_client.get_medication_request(request_id)
        return request
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Request not found: {e}")


@router.post("/MedicationRequest")
async def create_medication_request(
    request_data: Dict[str, Any],
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Create new medication request
    """
    try:
        from .fhir.models.fhir_models import MedicationRequest
        fhir_request = MedicationRequest(**request_data)
        created = await service.fhir_client.create_medication_request(fhir_request)
        return created
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/MedicationRequest/{request_id}")
async def update_medication_request_status(
    request_id: str,
    status: str = Query(..., description="New status"),
    reason: Optional[str] = Query(None, description="Status change reason"),
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Update medication request status
    """
    try:
        updated = await service.fhir_client.update_medication_request_status(
            request_id,
            status,
            reason,
        )
        return updated
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ========================================
# MedicationDispense Endpoints
# ========================================

@router.get("/MedicationDispense")
async def search_dispenses(
    patient: Optional[str] = Query(None, description="Patient reference"),
    prescription: Optional[str] = Query(None, description="Prescription reference"),
    status: Optional[str] = Query(None, description="Status filter"),
    whenhandedoverafter: Optional[str] = Query(None, alias="whenhandedoverafter"),
    _count: int = Query(50, ge=1, le=500),
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Search medication dispense records
    """
    try:
        bundle = await service.fhir_client.search_dispenses(
            patient_id=patient,
            prescription_id=prescription,
            status=status,
            when_handed_over_after=whenhandedoverafter,
            _count=_count,
        )
        
        return FHIRBundleResponse(
            type="searchset",
            total=bundle.total,
            entry=[
                FHIRBundleEntry(resource=resource)
                for resource in bundle.resources
            ]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/MedicationDispense")
async def create_dispense(
    dispense_data: Dict[str, Any],
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Create medication dispense record
    """
    try:
        from .fhir.models.fhir_models import MedicationDispense
        dispense = MedicationDispense(**dispense_data)
        created = await service.fhir_client.create_dispense(dispense)
        return created
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ========================================
# Subscription Endpoints
# ========================================

@router.get("/Subscription")
async def list_subscriptions(service: HISIntegrationService = Depends(get_his_service)):
    """
    List active subscriptions
    """
    return {
        "resourceType": "Bundle",
        "type": "searchset",
        "total": 0,
        "entry": []
    }


@router.post("/Subscription")
async def create_subscription(
    criteria: str = Query(..., description="FHIR search criteria"),
    channel_type: str = Query("rest-hook", description="Channel type"),
    endpoint: Optional[str] = Query(None, description="Webhook endpoint"),
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Create subscription for real-time updates
    """
    try:
        subscription = await service.fhir_client.create_subscription(
            criteria=criteria,
            channel_type=channel_type,
            endpoint=endpoint,
        )
        return subscription
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/Subscription/{subscription_id}")
async def delete_subscription(
    subscription_id: str,
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Delete subscription
    """
    try:
        await service.fhir_client.delete_subscription(subscription_id)
        return {"status": "deleted"}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


# ========================================
# Sync Management Endpoints
# ========================================

@router.post("/sync/patients")
async def sync_patients(
    since: Optional[str] = Query(None, description="Sync patients modified after this time"),
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Manually trigger patient synchronization
    """
    try:
        since_dt = datetime.fromisoformat(since) if since else None
        result = await service.sync_patients(since=since_dt)
        return result.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync/orders")
async def sync_orders(
    since: Optional[str] = Query(None),
    patient_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Manually trigger order synchronization
    """
    try:
        since_dt = datetime.fromisoformat(since) if since else None
        result = await service.sync_orders(
            since=since_dt,
            patient_id=patient_id,
            status=status,
        )
        return result.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sync/status")
async def get_sync_status(
    service: HISIntegrationService = Depends(get_his_service),
):
    """
    Get synchronization status
    """
    return {
        "last_patient_sync": service.last_patient_sync.isoformat() if service.last_patient_sync else None,
        "last_order_sync": service.last_order_sync.isoformat() if service.last_order_sync else None,
        "last_medication_sync": service.last_medication_sync.isoformat() if service.last_medication_sync else None,
    }
