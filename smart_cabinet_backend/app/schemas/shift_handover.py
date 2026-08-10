"""Pydantic schemas for the shift handover API.

Phase B / Step 2.

Mirrors the edge ``ClinicalWorkflowClient`` payload expectations so
the wire format is identical end-to-end.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


# ── Enums (re-exported from model) ───────────────────────────────────────────

class HandoverStatus(str):
    PENDING = "pending"
    OUTGOING_SIGNED = "outgoing_signed"
    INCOMING_SIGNED = "incoming_signed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


# ── Checklist items ────────────────────────────────────────────────────────────

class ChecklistItem(BaseModel):
    """One acknowledged item in the handover checklist."""

    type: str  # e.g. "inventory_low", "alert_active", "order_pending"
    description: str
    count: int = 0
    severity: Optional[str] = None  # "info", "warning", "critical"


# ── Request payloads ────────────────────────────────────────────────────────────

class HandoverCreate(BaseModel):
    """Payload for ``POST /dual-auth/handover``."""

    device_id: str = Field(..., min_length=1, max_length=36)
    outgoing_user_id: str = Field(..., min_length=1, max_length=36)
    incoming_user_id: str = Field(..., min_length=1, max_length=36)
    window_minutes: int = Field(default=15, ge=5, le=120)
    checklist_items: list[ChecklistItem] = Field(default_factory=list)
    notes: Optional[str] = Field(default=None, max_length=1000)


class HandoverSignRequest(BaseModel):
    """Payload for ``POST /dual-auth/handover/sign``."""

    handover_id: str = Field(..., min_length=1, max_length=36)
    role: str = Field(..., pattern=r"^(outgoing|incoming)$")


class HandoverCancelRequest(BaseModel):
    """Payload for ``POST /dual-auth/handover/{id}/cancel``."""

    reason: str = Field(..., min_length=1, max_length=500)


class HandoverCompleteChecklistRequest(BaseModel):
    """Payload for ``POST /dual-auth/handover/{id}/complete-checklist``."""

    checklist_items: list[ChecklistItem] = Field(default_factory=list)


# ── Response models ───────────────────────────────────────────────────────────

class HandoverResponse(BaseModel):
    """Wire representation of a ShiftHandover row."""

    id: str
    session_id: str
    device_id: str
    outgoing_user_id: str
    outgoing_signed_at: Optional[datetime]
    incoming_user_id: str
    incoming_signed_at: Optional[datetime]
    status: str
    checklist_completed: bool
    checklist_items: list[dict[str, Any]]
    notes: Optional[str]
    window_expires_at: datetime
    completed_at: Optional[datetime]
    cancelled_at: Optional[datetime]
    cancelled_by: Optional[str]
    cancel_reason: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HandoverInitiateResponse(BaseModel):
    """Response for ``POST /dual-auth/handover`` (edge client shape)."""

    id: str
    session_id: str
    outgoing_user_id: str
    incoming_user_id: str
    status: str
    window_expires_at: Optional[datetime] = None


class HandoverListResponse(BaseModel):
    """Paginated list of handover records."""

    handoffs: list[HandoverResponse]
    total: int
    skip: int
    limit: int


class ChecklistSummaryResponse(BaseModel):
    """Auto-generated checklist summary returned during initiation."""

    items: list[ChecklistItem]
    total: int
    critical_count: int
    warning_count: int


class HandoverChecklistResponse(BaseModel):
    """Live checklist snapshot for a specific handover."""

    handover_id: str
    items: list[dict[str, Any]]
    total: int
    critical_count: int
    warning_count: int
    updated_at: datetime
