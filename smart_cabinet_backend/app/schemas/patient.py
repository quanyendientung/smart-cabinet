"""Patient schemas for API validation."""

from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field, EmailStr


class PatientBase(BaseModel):
    """Base patient schema."""

    mrn: str = Field(..., description="Medical Record Number", min_length=1, max_length=50)
    first_name: str = Field(..., description="Patient first name", min_length=1, max_length=100)
    last_name: str = Field(..., description="Patient last name", min_length=1, max_length=100)
    date_of_birth: date = Field(..., description="Date of birth")
    gender: Optional[str] = Field(None, description="Gender")
    address: Optional[str] = Field(None, description="Address")
    phone: Optional[str] = Field(None, description="Phone number", max_length=20)
    email: Optional[str] = Field(None, description="Email address")
    allergies: Optional[str] = Field(None, description="Known allergies (JSON)")
    medical_conditions: Optional[str] = Field(None, description="Medical conditions (JSON)")


class PatientCreate(PatientBase):
    """Schema for creating a patient."""

    pass


class PatientUpdate(BaseModel):
    """Schema for updating a patient."""

    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    gender: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = None
    allergies: Optional[str] = None
    medical_conditions: Optional[str] = None
    is_active: Optional[bool] = None


class PatientResponse(PatientBase):
    """Schema for patient response."""

    id: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PatientSearchResponse(BaseModel):
    """Schema for patient search results."""

    patients: List[PatientResponse]
    total: int


class PatientBrief(BaseModel):
    """Brief patient info for embedding in other responses."""

    id: str
    mrn: str
    full_name: str

    class Config:
        from_attributes = True
