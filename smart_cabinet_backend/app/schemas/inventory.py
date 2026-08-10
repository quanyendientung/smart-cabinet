"""Inventory schemas for API validation."""

from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class InventoryBase(BaseModel):
    """Base inventory schema."""

    medication_id: str = Field(..., description="Medication ID")
    device_id: Optional[str] = Field(None, description="Device ID (cabinet)")
    quantity: int = Field(0, ge=0, description="Current quantity")
    minimum_quantity: int = Field(10, ge=0, description="Minimum stock level")
    maximum_quantity: Optional[int] = Field(None, ge=0, description="Maximum stock level")
    lot_number: Optional[str] = Field(None, description="Lot number", max_length=100)
    expiration_date: Optional[date] = Field(None, description="Expiration date")
    bin_location: Optional[str] = Field(None, description="Bin location in cabinet", max_length=50)
    unit_cost: Optional[float] = Field(0.0, ge=0, description="Unit cost")


class InventoryCreate(InventoryBase):
    """Schema for creating inventory entry."""

    pass


class InventoryUpdate(BaseModel):
    """Schema for updating inventory."""

    quantity: Optional[int] = Field(None, ge=0, description="Current quantity")
    minimum_quantity: Optional[int] = Field(None, ge=0, description="Minimum stock level")
    maximum_quantity: Optional[int] = Field(None, ge=0, description="Maximum stock level")
    lot_number: Optional[str] = Field(None, max_length=100)
    expiration_date: Optional[date] = None
    bin_location: Optional[str] = Field(None, max_length=50)
    unit_cost: Optional[float] = Field(None, ge=0)
    is_reserved: Optional[bool] = None


class InventoryAdjustRequest(BaseModel):
    """Schema for inventory adjustment (restock, return, waste)."""

    adjustment: int = Field(..., description="Quantity to add (positive) or remove (negative)")
    reason: str = Field(..., description="Reason for adjustment")
    lot_number: Optional[str] = Field(None, description="Lot number (for restocks)")
    expiration_date: Optional[date] = Field(None, description="Expiration date (for restocks)")
    notes: Optional[str] = Field(None, description="Additional notes")


class InventoryResponse(InventoryBase):
    """Schema for inventory response."""

    id: str
    medication_name: Optional[str] = Field(
        None, description="Drug name from the joined Medication row"
    )
    device_name: Optional[str] = Field(
        None, description="Device name from the joined Device row"
    )
    is_active: bool
    is_reserved: bool
    stock_status: str
    is_expiring_soon: bool
    days_until_expiry: Optional[int]
    created_at: datetime
    updated_at: datetime
    last_restocked_at: Optional[datetime]

    class Config:
        from_attributes = True


class InventoryBrief(BaseModel):
    """Brief inventory info."""

    id: str
    medication_id: str
    quantity: int
    stock_status: str
    bin_location: Optional[str]

    class Config:
        from_attributes = True


class InventoryListResponse(BaseModel):
    """Schema for inventory list response."""

    inventory: List[InventoryResponse]
    total: int
    low_stock_count: int
    expiring_count: int


class LowStockAlert(BaseModel):
    """Schema for low stock alert."""

    medication_id: str
    medication_name: str
    current_quantity: int
    minimum_quantity: int
    shortage: int
    reorder_quantity: int
    expiration_date: Optional[date]
    device_location: Optional[str]


class ExpirationAlert(BaseModel):
    """Schema for expiration alert."""

    medication_id: str
    medication_name: str
    lot_number: Optional[str]
    current_quantity: int
    expiration_date: date
    days_until_expiry: int
    device_location: Optional[str]
