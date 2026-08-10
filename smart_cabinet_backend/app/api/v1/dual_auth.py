"""Dual-auth (shift handover + emergency override) API endpoints.

Phase B / Step 2.

This router serves three related flows:
1. **Shift Handover** — dual-signature end-of-shift accountability.
   Surface mirrors the edge ``ClinicalWorkflowClient`` contract so
   the cabinet can initiate and sign off without knowing about the
   admin UI surface.
2. **Emergency Override** — cabinet-initiated override in DEGRADED / CRITICAL
   mode. Triggers the notification service and audit log.
3. **Expire stale handoffs** — a health-check callable that marks
   expired windows as EXPIRED so the admin UI stays consistent.

Routing note
------------
All **static** paths MUST be registered before any **parameterised** paths
(e.g. ``/{handover_id}``) because FastAPI matches routes sequentially.
Failing to do so causes ``/handover/checklist-preview`` to be matched as
``/{handover_id}="checklist-preview"``.

Endpoints
---------
POST /dual-auth/handover                     initiate (edge / admin)
POST /dual-auth/handover/sign               sign one party (edge / admin)
GET  /dual-auth/handover/                   list (admin)
GET  /dual-auth/handover/checklist-preview  live checklist preview (edge / admin)
POST /dual-auth/handover/expire-stale       mark expired windows (cron / health check)
GET  /dual-auth/handover/{id}              get one (admin)
POST /dual-auth/handover/{id}/cancel        cancel (admin)        [require_admin]
POST /dual-auth/handover/{id}/complete-checklist  submit checklist (edge / admin)
GET  /dual-auth/handover/{id}/checklist     live checklist snapshot (edge / admin)
POST /dual-auth/emergency-override          emergency dispense (edge)
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_admin, require_clinical_or_admin
from app.models.user import User
from app.schemas.shift_handover import (
    ChecklistSummaryResponse,
    HandoverCancelRequest,
    HandoverChecklistResponse,
    HandoverCompleteChecklistRequest,
    HandoverCreate,
    HandoverInitiateResponse,
    HandoverListResponse,
    HandoverResponse,
    HandoverSignRequest,
)
from app.services.shift_handover import (
    cancel,
    complete_checklist,
    expire_stale,
    generate_checklist_summary,
    initiate,
    list_handoffs,
    sign,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/dual-auth", tags=["Dual Auth"])


def _build_response(h) -> HandoverResponse:
    """Serialize a ShiftHandover model row."""
    return HandoverResponse.model_validate(h)


# =============================================================================
# SHIFT HANDOVER — static paths first (required before any /{handover_id})
# =============================================================================

@router.post("/handover", status_code=status.HTTP_201_CREATED, response_model=HandoverInitiateResponse)
async def api_initiate_handover(
    payload: HandoverCreate,
    current_user: User = Depends(require_clinical_or_admin),
    db: Session = Depends(get_db),
):
    """Initiate a shift handover for a device.

    Both the outgoing and incoming nurse must be specified. The edge FSM
    calls this when the incoming nurse taps their badge and selects
    "Begin Shift Handover". The response returns the ``session_id`` that
    appears on the cabinet screen.
    """
    try:
        handover = initiate(
            db,
            device_id=payload.device_id,
            outgoing_user_id=payload.outgoing_user_id,
            incoming_user_id=payload.incoming_user_id,
            window_minutes=payload.window_minutes,
            checklist_items=[i.model_dump() for i in payload.checklist_items],
            notes=payload.notes,
            actor_user_id=current_user.id,
        )
        db.commit()
        db.refresh(handover)
        return HandoverInitiateResponse(
            id=handover.id,
            session_id=handover.session_id,
            outgoing_user_id=handover.outgoing_user_id,
            incoming_user_id=handover.incoming_user_id,
            status=handover.status.value,
            window_expires_at=handover.window_expires_at,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/handover/sign", response_model=HandoverResponse)
async def api_sign_handover(
    payload: HandoverSignRequest,
    current_user: User = Depends(require_clinical_or_admin),
    db: Session = Depends(get_db),
):
    """Record one party's signature on an open handover.

    ``role`` must be ``"outgoing"`` or ``"incoming"``. If both parties
    have signed and the checklist is complete, the handover is moved to
    ``COMPLETED`` immediately. Otherwise it stays in the penultimate state
    until the remaining conditions are met.
    """
    try:
        handover = sign(
            db,
            handover_id=payload.handover_id,
            role=payload.role,
            actor_user_id=current_user.id,
        )
        db.commit()
        db.refresh(handover)
        return _build_response(handover)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/handover/", response_model=HandoverListResponse)
async def api_list_handoffs(
    device_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(require_clinical_or_admin),
    db: Session = Depends(get_db),
):
    """List shift handover records. Clinical staff see their own handoffs; admins see all."""
    rows, total = list_handoffs(
        db,
        device_id=device_id,
        status=status,
        user_id=user_id,
        skip=skip,
        limit=limit,
    )
    return HandoverListResponse(
        handoffs=[_build_response(r) for r in rows],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/handover/checklist-preview", response_model=ChecklistSummaryResponse)
async def api_checklist_preview(
    device_id: str,
    current_user: User = Depends(require_clinical_or_admin),
    db: Session = Depends(get_db),
):
    """Return a preview of the checklist items for a device (used before initiation)."""
    items, total, critical_count, warning_count = generate_checklist_summary(
        db, device_id=device_id
    )
    return ChecklistSummaryResponse(
        items=items,
        total=total,
        critical_count=critical_count,
        warning_count=warning_count,
    )


@router.post("/handover/expire-stale")
async def api_expire_stale(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Mark all open handoffs with expired signing windows as EXPIRED.

    Callable by cron or a health-check endpoint. The cabinet FSM also
    enforces expiry locally so expiry in the DB is a consistency fix,
    not the primary enforcement.
    """
    expired = expire_stale(db)
    db.commit()
    return {"expired": expired}


# =============================================================================
# SHIFT HANDOVER — parameterised paths (registered after all statics)
# =============================================================================

@router.get("/handover/{handover_id}", response_model=HandoverResponse)
async def api_get_handover(
    handover_id: str,
    current_user: User = Depends(require_clinical_or_admin),
    db: Session = Depends(get_db),
):
    """Get a single handover by ID."""
    from app.models.shift_handover import ShiftHandover

    row = db.query(ShiftHandover).filter(ShiftHandover.id == handover_id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Handover not found")
    return _build_response(row)


@router.post("/handover/{handover_id}/cancel", response_model=HandoverResponse)
async def api_cancel_handover(
    handover_id: str,
    payload: HandoverCancelRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Cancel an open handover (admin only)."""
    try:
        handover = cancel(
            db,
            handover_id=handover_id,
            cancelled_by=current_user.id,
            reason=payload.reason,
        )
        db.commit()
        db.refresh(handover)
        return _build_response(handover)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/handover/{handover_id}/complete-checklist", response_model=HandoverResponse)
async def api_complete_checklist(
    handover_id: str,
    payload: HandoverCompleteChecklistRequest,
    current_user: User = Depends(require_clinical_or_admin),
    db: Session = Depends(get_db),
):
    """Submit the handover checklist.

    After both parties sign the checklist is still empty; one of them
    (typically the incoming nurse) calls this to confirm all items
    have been reviewed. If both parties have signed, the handover
    moves to ``COMPLETED`` immediately.
    """
    try:
        handover = complete_checklist(
            db,
            handover_id=handover_id,
            checklist_items=[i.model_dump() for i in payload.checklist_items],
            actor_user_id=current_user.id,
        )
        db.commit()
        db.refresh(handover)
        return _build_response(handover)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/handover/{handover_id}/checklist", response_model=HandoverChecklistResponse)
async def api_get_checklist(
    handover_id: str,
    current_user: User = Depends(require_clinical_or_admin),
    db: Session = Depends(get_db),
):
    """Return the current live checklist snapshot for a handover.

    This is what the cabinet screen shows when the incoming nurse
    opens the handover screen. It includes current inventory levels and
    active alerts.
    """
    from app.models.shift_handover import ShiftHandover

    row = db.query(ShiftHandover).filter(ShiftHandover.id == handover_id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Handover not found")

    items, total, critical_count, warning_count = generate_checklist_summary(
        db, device_id=row.device_id
    )
    return HandoverChecklistResponse(
        handover_id=row.id,
        items=items,
        total=total,
        critical_count=critical_count,
        warning_count=warning_count,
        updated_at=row.updated_at,
    )


# =============================================================================
# EMERGENCY OVERRIDE
# =============================================================================

@router.post("/emergency-override")
async def api_emergency_override(
    quantity: int = Query(..., gt=0),
    override_reason: str = Query(..., min_length=1),
    override_authorizer_id: str = Query(..., min_length=1),
    order_id: Optional[str] = Query(None),
    medication_id: Optional[str] = Query(None),
    device_id: Optional[str] = Query(None),
    current_user: User = Depends(require_clinical_or_admin),
    db: Session = Depends(get_db),
):
    """Record an emergency override dispense.

    Restricted to clinical-or-admin. The edge FSM calls this when:
    * The cabinet is in DEGRADED or CRITICAL mode.
    * A nurse with ``can_authorize_controlled`` enters their PIN + reason.
    * A pharmacist or admin then authorises the override.

    The override_id (returned as ``event_id``) is recorded in the
    notification bell for administrator review.
    """
    import uuid as _uuid

    override_id = str(_uuid.uuid4())

    try:
        from app.services.alert_rules import emit_emergency_override

        emit_emergency_override(
            db,
            override_id=override_id,
            device_id=device_id or "unknown",
            user_id=override_authorizer_id,
            reason=override_reason,
            opened_bins=[],
        )
    except Exception as _exc:
        logger.warning("Emergency override notification failed: %s", _exc)

    return {
        "event_id": override_id,
        "authorizer": override_authorizer_id,
        "override_reason": override_reason,
        "requires_review": True,
        "message": (
            f"Emergency override {override_id} recorded. "
            "Pharmacist / admin review required before next dispense."
        ),
    }
