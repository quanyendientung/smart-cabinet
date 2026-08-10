"""Shift Handover model for end-of-shift accountability.

Phase B / Step 2.

A shift handover is a dual-signature ritual that ensures the incoming
nurse takes formal ownership of the cabinet's state before the outgoing
nurse leaves. Both parties acknowledge:
* the current inventory levels
* active orders pending dispense
* any open anomalies / alerts

The model captures the identity of both parties, a checklist of
acknowledged items, and the expiry of the signing window so that a
cabinet that never receives both signatures stays locked.

Design notes
------------
* ``status`` transitions are enforced in the service layer, not the
  database, so the API can reject invalid transitions with a clear
  error rather than a silent no-op.
* ``session_id`` is a human-readable string (e.g. ``SHIFT-2026-0810-001``)
  that appears in audit logs and the admin UI. The ``id`` field is the
  UUID that all cross-references use.
* ``checklist_completed`` is ``False`` until both parties have confirmed
  the checklist; it gates the final transition to ``COMPLETED``.
* ``window_expires_at`` is the UTC deadline for both signatures. If the
  timer fires without both signatures the shift is ``EXPIRED`` and the
  cabinet remains locked.
"""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    JSON,
    String,
)
from sqlalchemy.orm import relationship

from app.core.database import Base
import enum


class HandoverStatus(str, enum.Enum):
    """Lifecycle of a shift handover record."""

    PENDING = "pending"          # Created; outgoing has not yet signed.
    OUTGOING_SIGNED = "outgoing_signed"  # Outgoing nurse signed; incoming has not.
    INCOMING_SIGNED = "incoming_signed"  # Incoming signed; outgoing has not.
    # No state for "both signed" — that is immediately -> COMPLETED.
    COMPLETED = "completed"      # Both parties signed; checklist cleared.
    CANCELLED = "cancelled"     # Cancelled before completion (admin override).
    EXPIRED = "expired"        # Signing window elapsed without both signatures.


class ShiftHandover(Base):
    """A dual-signature shift handover record."""

    __tablename__ = "shift_handovers"

    id = Column(String(36), primary_key=True, index=True)
    session_id = Column(String(50), unique=True, index=True, nullable=False)

    # The cabinet this handover applies to.
    device_id = Column(String(36), ForeignKey("devices.id"), nullable=False, index=True)

    # Outgoing (departing) nurse.
    outgoing_user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    outgoing_signed_at = Column(DateTime, nullable=True)
    outgoing_signature_hash = Column(String(255), nullable=True)

    # Incoming (arriving) nurse.
    incoming_user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    incoming_signed_at = Column(DateTime, nullable=True)
    incoming_signature_hash = Column(String(255), nullable=True)

    # Status and checklist.
    status = Column(
        Enum(HandoverStatus),
        nullable=False,
        default=HandoverStatus.PENDING,
        index=True,
    )
    checklist_completed = Column(Boolean, default=False, nullable=False)

    # Acknowledged items at the time of handover. A JSON array of objects
    # with shape { "type": "inventory_low", "description": "...", "count": N }
    checklist_items = Column(JSON, default=list, nullable=False)

    # Notes either party entered before signing.
    notes = Column(String(1000), nullable=True)

    # Signing window (enforced server-side; the edge FSM also enforces
    # it locally so the cabinet stays locked if the backend is unreachable).
    window_expires_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    cancelled_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    cancel_reason = Column(String(500), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships (back_populates defined by the referenced models).
    device = relationship("Device", foreign_keys=[device_id])
    outgoing_user = relationship("User", foreign_keys=[outgoing_user_id])
    incoming_user = relationship("User", foreign_keys=[incoming_user_id])
    cancelled_by_user = relationship("User", foreign_keys=[cancelled_by])

    __table_args__ = (
        Index(
            "ix_shift_handovers_device_status",
            "device_id", "status",
        ),
        Index(
            "ix_shift_handovers_outgoing_pending",
            "outgoing_user_id", "status",
        ),
    )

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<ShiftHandover {self.session_id} [{self.status.value}]>"

    @property
    def is_expired(self) -> bool:
        return (
            self.status not in (HandoverStatus.COMPLETED, HandoverStatus.CANCELLED, HandoverStatus.EXPIRED)
            and self.window_expires_at is not None
            and datetime.utcnow() > self.window_expires_at
        )

    def can_sign(self, user_id: str) -> bool:
        """Whether a user is allowed to sign this handover right now."""
        if self.status in (HandoverStatus.COMPLETED, HandoverStatus.CANCELLED, HandoverStatus.EXPIRED):
            return False
        if user_id not in (self.outgoing_user_id, self.incoming_user_id):
            return False
        if user_id == self.outgoing_user_id and self.outgoing_signed_at is not None:
            return False
        if user_id == self.incoming_user_id and self.incoming_signed_at is not None:
            return False
        return True

    def pending_role(self) -> str | None:
        """Return which signature is still needed, or None if complete."""
        if self.outgoing_signed_at is None:
            return "outgoing"
        if self.incoming_signed_at is None:
            return "incoming"
        return None  # both signed — COMPLETED should follow immediately
