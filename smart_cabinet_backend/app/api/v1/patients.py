"""Patient management API endpoints.

Phase A / Step 5 changes
------------------------
* All read endpoints now require a clinical-or-admin caller (patients
  are PHI - Audit 4 / HIPAA).
* All write endpoints now require a clinical-or-admin caller.
* ``/{patient_mrn}/sync-his`` is now admin-only because it triggers
  an external FHIR pipeline (heavy operation, can leak MRN to the
  external HIS, and is not a routine clinician flow).
"""

from typing import Optional, List, Dict, Any
import uuid
import logging

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import Pagination, pagination_params_phi
from app.core.permissions import (
    require_admin,
    require_clinical_or_admin,
)
from app.models.patient import Patient
from app.models.user import User
from app.schemas.patient import (
    PatientBrief,
    PatientCreate,
    PatientListResponse,
    PatientUpdate,
    PatientResponse,
    PatientSearchResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/patients", tags=["Patients"])


# ============================================================================
# HIS Sync Endpoint (FHIR R4)
# ============================================================================

from app.core.config import get_settings

settings = get_settings()


def get_fhir_sync_service():
    """
    Dependency injector for the HIS Synchronization Service.

    Returns None if FHIR settings are not configured - the endpoint
    will return 503 in that case.
    """
    if not all([
        getattr(settings, "fhir_base_url", ""),
        getattr(settings, "fhir_client_id", ""),
        getattr(settings, "fhir_client_secret", ""),
        getattr(settings, "fhir_token_url", ""),
    ]):
        return None

    from app.his.fhir_client_extended import FHIRApiClient
    from app.his.fhir_sync_service import FhirSynchronizationService

    client = FHIRApiClient(
        base_url=settings.fhir_base_url,
        client_id=settings.fhir_client_id,
        client_secret=settings.fhir_client_secret,
        token_url=settings.fhir_token_url,
    )
    return FhirSynchronizationService(fhir_client=client)


@router.post("/{patient_mrn}/sync-his", status_code=status.HTTP_200_OK)
async def synchronize_patient_records(
    patient_mrn: str,
    db: Session = Depends(get_db),
    sync_service=Depends(get_fhir_sync_service),
    _admin: User = Depends(require_admin),
) -> Dict[str, Any]:
    """
    Forces an immediate, synchronous data reconciliation between the internal
    repository and the external Hospital Information System (HIS) via FHIR R4.

    Pulls:
    - Patient demographics
    - Active MedicationRequest resources

    Admin-only (Phase A / Step 5): heavy operation, triggers external
    FHIR calls, and is not a routine clinician flow.
    """
    if sync_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="FHIR HIS integration is not configured on this deployment",
        )

    try:
        # 1. Synchronize demographic vectors
        patient = await sync_service.synchronize_patient(
            db,
            mrn_system="urn:oid:1.2.36.146.595.217.0.1",
            mrn_value=patient_mrn,
        )

        # 2. Synchronize active dispensing requests
        orders = await sync_service.synchronize_medication_requests(db, patient)

        return {
            "status": "success",
            "patient_synchronized": patient.full_name if hasattr(patient, "full_name") else f"{patient.first_name} {patient.last_name}",
            "patient_mrn": patient.mrn,
            "active_orders_synced": len(orders),
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"HIS sync failed for MRN {patient_mrn}: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"HIS Interoperability Failure: {str(e)}",
        )


@router.get("/", response_model=PatientListResponse)
async def list_patients(
    page: Pagination = Depends(pagination_params_phi),
    search: Optional[str] = Query(None, description="Search by name or MRN"),
    is_active: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_clinical_or_admin),
):
    """List patients with optional filtering and search.

    Phase A / Step 6: returns :class:`PatientBrief` rows (no address,
    phone, email, allergies, or medical_conditions) so a single
    list call cannot exfiltrate the full PHI set. Use the
    per-id endpoint to fetch a full record once you have narrowed
    the result.

    Default cap is 100 rows; the server rejects ``limit`` values
    above 100 with a 422.
    """
    query = db.query(Patient)

    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (Patient.first_name.ilike(search_term)) |
            (Patient.last_name.ilike(search_term)) |
            (Patient.mrn.ilike(search_term))
        )

    if is_active is not None:
        query = query.filter(Patient.is_active == is_active)

    total = query.count()
    patients = (
        query.order_by(Patient.last_name.asc(), Patient.first_name.asc())
        .offset(page.skip)
        .limit(page.limit)
        .all()
    )
    return PatientListResponse(
        patients=[PatientBrief.model_validate(p) for p in patients],
        total=total,
        skip=page.skip,
        limit=page.limit,
    )


@router.get("/search", response_model=PatientSearchResponse)
async def search_patients(
    q: str = Query(..., min_length=2, description="Search query"),
    page: Pagination = Depends(pagination_params_phi),
    db: Session = Depends(get_db),
    _user: User = Depends(require_clinical_or_admin),
):
    """Search patients by name or MRN. Clinical-or-admin only.

    Phase A / Step 6: returns :class:`PatientBrief` rows only.
    """
    search_term = f"%{q}%"
    query = db.query(Patient).filter(
        Patient.is_active == True,
        (
            (Patient.first_name + " " + Patient.last_name).ilike(search_term) |
            Patient.mrn.ilike(search_term)
        )
    )

    total = query.count()
    patients = (
        query.order_by(Patient.last_name.asc(), Patient.first_name.asc())
        .offset(page.skip)
        .limit(page.limit)
        .all()
    )

    return PatientSearchResponse(
        patients=[PatientBrief.model_validate(p) for p in patients],
        total=total,
    )


@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(
    patient_id: str,
    db: Session = Depends(get_db),
    _user: User = Depends(require_clinical_or_admin),
):
    """Get a specific patient by ID. Clinical-or-admin only."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()

    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found"
        )

    return patient


@router.post("/", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
async def create_patient(
    patient_data: PatientCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_clinical_or_admin),
):
    """Create a new patient. Clinical-or-admin only."""
    existing = db.query(Patient).filter(Patient.mrn == patient_data.mrn).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Patient with this MRN already exists"
        )

    patient = Patient(
        id=str(uuid.uuid4()),
        mrn=patient_data.mrn,
        first_name=patient_data.first_name,
        last_name=patient_data.last_name,
        date_of_birth=patient_data.date_of_birth,
        gender=patient_data.gender,
        address=patient_data.address,
        phone=patient_data.phone,
        email=patient_data.email,
        allergies=patient_data.allergies,
        medical_conditions=patient_data.medical_conditions,
    )

    db.add(patient)
    db.commit()
    db.refresh(patient)

    return patient


@router.put("/{patient_id}", response_model=PatientResponse)
async def update_patient(
    patient_id: str,
    patient_data: PatientUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_clinical_or_admin),
):
    """Update an existing patient. Clinical-or-admin only."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()

    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found"
        )

    update_data = patient_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(patient, field, value)

    db.commit()
    db.refresh(patient)

    return patient


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_patient(
    patient_id: str,
    db: Session = Depends(get_db),
    _user: User = Depends(require_clinical_or_admin),
):
    """Soft delete a patient (set is_active to False). Clinical-or-admin only."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()

    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found"
        )

    patient.is_active = False
    db.commit()

    return None
