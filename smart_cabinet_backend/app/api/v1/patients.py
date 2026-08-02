"""Patient management API endpoints."""

from typing import Optional, List
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.patient import Patient
from app.schemas.patient import (
    PatientCreate, PatientUpdate, PatientResponse, PatientSearchResponse
)

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.get("/", response_model=List[PatientResponse])
async def list_patients(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    search: Optional[str] = Query(None, description="Search by name or MRN"),
    is_active: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """List all patients with optional filtering and search."""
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

    patients = query.offset(skip).limit(limit).all()
    return patients


@router.get("/search", response_model=PatientSearchResponse)
async def search_patients(
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Search patients by name or MRN."""
    search_term = f"%{q}%"
    query = db.query(Patient).filter(
        Patient.is_active == True,
        (
            (Patient.first_name + " " + Patient.last_name).ilike(search_term) |
            Patient.mrn.ilike(search_term)
        )
    )

    total = query.count()
    patients = query.limit(limit).all()

    return PatientSearchResponse(patients=patients, total=total)


@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Get a specific patient by ID."""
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
    current_user_id: str = Depends(get_current_user_id),
):
    """Create a new patient."""
    # Check if MRN already exists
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
    current_user_id: str = Depends(get_current_user_id),
):
    """Update an existing patient."""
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
    current_user_id: str = Depends(get_current_user_id),
):
    """Soft delete a patient (set is_active to False)."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()

    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found"
        )

    patient.is_active = False
    db.commit()

    return None
