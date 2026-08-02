"""User schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class UserBase(BaseModel):
    employee_code: str
    username: str
    email: Optional[EmailStr] = None
    full_name: str
    role: str = "nurse"
    department: Optional[str] = None
    phone: Optional[str] = None
    is_two_person_required: bool = False
    can_authorize_controlled: bool = False
    controlled_levels: list[str] = []
    rfid_uid: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[str] = None
    is_two_person_required: Optional[bool] = None
    can_authorize_controlled: Optional[bool] = None
    controlled_levels: Optional[list[str]] = None


class UserResponse(UserBase):
    id: str
    status: str
    face_template_ids: list[str] = []
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserLogin(BaseModel):
    username: str
    password: str
