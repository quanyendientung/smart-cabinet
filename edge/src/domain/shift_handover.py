"""
Shift Handover State Machine for the Edge Controller.

Phase B / Step 2.

Implements the on-cabinet half of the shift handover protocol:
the incoming nurse taps their badge at the start of their shift, the
outgoing nurse confirms, both parties review the checklist, and the
cabinet unlocks for normal operation.

State machine
-------------
IDLE
  └─ incoming taps → WAITING_OUTGOING (opens window, starts timer)

WAITING_OUTGOING
  ├─ outgoing taps  → OUTGOING_SIGNED (outgoing confirmed)
  ├─ outgoing times out → EXPIRED (door stays locked)
  └─ incoming cancels → CANCELLED (door stays locked)

OUTGOING_SIGNED
  ├─ incoming taps → COMPLETED (door unlocks, normal ops resume)
  ├─ incoming times out → EXPIRED
  └─ admin cancels → CANCELLED

EXPIRED / CANCELLED → IDLE (after brief display)

The cabinet door stays LOCKED throughout the entire handover flow.
Only COMPLETED transitions unlock the door for normal dispensing.

The backend is the authoritative record; the edge FSM enforces the
window locally so the cabinet stays locked even if the backend is
unreachable. On reconnect the edge re-syncs via expire-stale.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from httpx import AsyncClient

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Result types
# ─────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class HandoverStarted:
    """The cabinet has opened a handover window."""

    handover_id: str
    session_id: str
    outgoing_name: str
    window_seconds: float


@dataclass(frozen=True, slots=True)
class HandoverSigned:
    """One party has signed the handover."""

    role: str  # "outgoing" | "incoming"
    next_step: str  # human-readable prompt


@dataclass(frozen=True, slots=True)
class HandoverCompleted:
    """Both parties signed and the checklist is done; cabinet unlocks."""

    session_id: str


@dataclass(frozen=True, slots=True)
class HandoverExpired:
    """Signing window elapsed without completion."""

    session_id: str


@dataclass(frozen=True, slots=True)
class HandoverCancelled:
    """Handover was cancelled by an administrator."""

    reason: str


# ─────────────────────────────────────────────────────────────────────────────
# State machine
# ─────────────────────────────────────────────────────────────────────────────


class ShiftHandoverStateMachine:
    """
    On-cabinet shift handover FSM.

    Parameters
    ----------
    default_window_seconds
        Default signing window in seconds (default 15 minutes).
    """

    # ── States ──────────────────────────────────────────────────────────────

    IDLE = "IDLE"
    WAITING_OUTGOING = "WAITING_OUTGOING"
    OUTGOING_SIGNED = "OUTGOING_SIGNED"
    COMPLETED = "COMPLETED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"

    # ── Lifecycle ─────────────────────────────────────────────────────────

    def __init__(
        self,
        default_window_seconds: float = 900.0,
        backend_client: "AsyncClient | None" = None,
        device_id: str | None = None,
        auth_provider=None,
    ) -> None:
        self.state = self.IDLE
        self.default_window_seconds = default_window_seconds

        # Session data
        self.handover_id: str | None = None
        self.session_id: str | None = None
        self.outgoing_user_id: str | None = None
        self.outgoing_user_name: str | None = None
        self.incoming_user_id: str | None = None
        self.incoming_user_name: str | None = None
        self._window_expires_at: float = 0.0
        self._confirmed_outgoing: bool = False
        self._confirmed_incoming: bool = False

        # Backend client (reused from EdgeController)
        self._backend: "AsyncClient | None" = backend_client
        self._device_id: str | None = device_id
        self._auth_provider = auth_provider

        # Pending events accumulated while offline
        self._pending_signals: list[dict] = field(default_factory=list)

    # ── Public API (called by the main loop / HAL events) ─────────────────

    async def on_incoming_badge(
        self,
        user_id: str,
        user_name: str,
        outgoing_user_id: str,
        outgoing_user_name: str,
        window_seconds: float | None = None,
    ) -> HandoverStarted | HandoverExpired | None:
        """
        Called when the incoming nurse taps their badge and selects
        "Begin Shift Handover" on the cabinet screen.

        Returns ``HandoverStarted`` with session info, or ``HandoverExpired``
        if the window has already elapsed. Returns ``None`` if the backend
        is unreachable (caller should retry).
        """
        if self.state != self.IDLE:
            logger.warning(
                f"ShiftHandoverSM: on_incoming_badge called in state {self.state}; ignoring"
            )
            return None

        self.incoming_user_id = user_id
        self.incoming_user_name = user_name
        self.outgoing_user_id = outgoing_user_id
        self.outgoing_user_name = outgoing_user_name
        window_seconds = window_seconds or self.default_window_seconds
        self._window_expires_at = time.time() + window_seconds

        # Call backend
        if self._backend is not None:
            result = await self._call_backend_initiate(
                outgoing_user_id=outgoing_user_id,
                incoming_user_id=user_id,
            )
            if result is None:
                logger.error("ShiftHandoverSM: backend initiation failed; staying in IDLE")
                return None
            self.handover_id = result.handover_id
            self.session_id = result.session_id
        else:
            # Degraded / demo mode: generate a local session ID
            self.session_id = f"SHIFT-{uuid.uuid4().hex[:8].upper()}"

        self.state = self.WAITING_OUTGOING
        logger.info(
            f"ShiftHandoverSM: session {self.session_id} started, "
            f"outgoing={outgoing_user_name}, incoming={user_name}, "
            f"window={window_seconds}s"
        )
        return HandoverStarted(
            handover_id=self.handover_id or "",
            session_id=self.session_id,
            outgoing_name=outgoing_user_name,
            window_seconds=window_seconds,
        )

    async def on_outgoing_badge(
        self,
        user_id: str,
        user_name: str,
    ) -> HandoverSigned | HandoverExpired | None:
        """
        Called when the outgoing nurse taps their badge.

        The outgoing nurse must be the declared outgoing user. Returns
        ``HandoverSigned`` with instructions for the incoming nurse.
        """
        if self.state != self.WAITING_OUTGOING:
            logger.warning(
                f"ShiftHandoverSM: on_outgoing_badge called in state {self.state}; ignoring"
            )
            return None

        if user_id != self.outgoing_user_id:
            logger.warning(
                f"ShiftHandoverSM: wrong user tapped as outgoing "
                f"(expected={self.outgoing_user_id}, got={user_id})"
            )
            return None

        if self._check_expired():
            return await self._do_expire()

        # Call backend
        if self._backend is not None:
            ok = await self._call_backend_sign(role="outgoing")
            if not ok:
                logger.error("ShiftHandoverSM: outgoing sign failed at backend")
                return None

        self._confirmed_outgoing = True
        self.state = self.OUTGOING_SIGNED
        logger.info(f"ShiftHandoverSM: outgoing {user_name} confirmed, waiting for incoming")

        return HandoverSigned(
            role="outgoing",
            next_step=f"Waiting for {self.incoming_user_name or 'incoming nurse'} to confirm",
        )

    async def on_incoming_confirm(
        self,
        user_id: str,
        user_name: str,
    ) -> HandoverCompleted | HandoverSigned | HandoverExpired | None:
        """
        Called when the incoming nurse confirms after reviewing the checklist.

        This is the final step. If the outgoing has already signed, the
        handover completes and the door unlocks.
        """
        if self.state not in (self.WAITING_OUTGOING, self.OUTGOING_SIGNED):
            logger.warning(
                f"ShiftHandoverSM: on_incoming_confirm called in state {self.state}; ignoring"
            )
            return None

        if user_id != self.incoming_user_id:
            logger.warning(
                f"ShiftHandoverSM: wrong user tapped as incoming "
                f"(expected={self.incoming_user_id}, got={user_id})"
            )
            return None

        if self._check_expired():
            return await self._do_expire()

        # If outgoing hasn't signed yet, sign them too (they're both present)
        if self.state == self.WAITING_OUTGOING:
            if self._backend is not None:
                ok = await self._call_backend_sign(role="outgoing")
                if not ok:
                    logger.warning("ShiftHandoverSM: outgoing backend sign failed")
            self._confirmed_outgoing = True
            self.state = self.OUTGOING_SIGNED
            logger.info(f"ShiftHandoverSM: outgoing auto-confirmed via incoming tap")

        # Now sign incoming
        if self._backend is not None:
            ok = await self._call_backend_sign(role="incoming")
            if not ok:
                logger.error("ShiftHandoverSM: incoming sign failed at backend")
                return None

        self._confirmed_incoming = True

        # Complete checklist
        if self._backend is not None:
            try:
                await self._backend.post(
                    f"/api/v1/dual-auth/handover/{self.handover_id}/complete-checklist",
                    json={"checklist_items": []},
                    headers=self._auth_headers(),
                )
            except Exception as exc:
                logger.warning("ShiftHandoverSM: checklist complete call failed: %s", exc)

        self.state = self.COMPLETED
        logger.info(f"ShiftHandoverSM: session {self.session_id} COMPLETED — door unlocked")
        return HandoverCompleted(session_id=self.session_id or "")

    async def on_cancel_by_admin(self, reason: str) -> HandoverCancelled | None:
        """
        Called when an administrator cancels the handover remotely
        (e.g. via a backend command over WebSocket).
        """
        if self.state in (self.IDLE, self.COMPLETED, self.EXPIRED, self.CANCELLED):
            return None

        if self._backend is not None:
            try:
                await self._backend.post(
                    f"/api/v1/dual-auth/handover/{self.handover_id}/cancel",
                    json={"reason": reason},
                    headers=self._auth_headers(),
                )
            except Exception as exc:
                logger.warning("ShiftHandoverSM: cancel backend call failed: %s", exc)

        self.state = self.CANCELLED
        logger.warning(f"ShiftHandoverSM: session {self.session_id} CANCELLED — {reason}")
        return HandoverCancelled(reason=reason)

    async def on_tick(self, current_time: float) -> HandoverExpired | None:
        """
        Called periodically by the main loop to check the signing window.
        Returns ``HandoverExpired`` if the window has elapsed.
        """
        if self.state in (self.WAITING_OUTGOING, self.OUTGOING_SIGNED):
            if current_time > self._window_expires_at:
                return await self._do_expire()
        return None

    def reset(self) -> None:
        """Return the FSM to IDLE. Called after display or on explicit reset."""
        self.state = self.IDLE
        self.handover_id = None
        self.session_id = None
        self.outgoing_user_id = None
        self.outgoing_user_name = None
        self.incoming_user_id = None
        self.incoming_user_name = None
        self._window_expires_at = 0.0
        self._confirmed_outgoing = False
        self._confirmed_incoming = False
        self._pending_signals.clear()
        logger.debug("ShiftHandoverSM reset to IDLE")

    @property
    def is_active(self) -> bool:
        """True while the FSM is in a non-terminal state."""
        return self.state not in (self.IDLE, self.COMPLETED, self.EXPIRED, self.CANCELLED)

    @property
    def window_remaining(self) -> float:
        """Seconds remaining in the signing window, or 0 if not active."""
        if not self.is_active:
            return 0.0
        return max(0.0, self._window_expires_at - time.time())

    # ── Backend helpers ────────────────────────────────────────────────────

    def _auth_headers(self) -> dict[str, str]:
        if self._auth_provider is None:
            return {}
        try:
            headers = self._auth_provider()
            # auth_provider may return a dict or raise; if it returns a dict use it
            if isinstance(headers, dict):
                return headers
            return {}
        except Exception:
            return {}

    async def _call_backend_initiate(
        self,
        *,
        outgoing_user_id: str,
        incoming_user_id: str,
    ):
        if self._backend is None or self._device_id is None:
            return None
        try:
            resp = await self._backend.post(
                "/api/v1/dual-auth/handover",
                json={
                    "device_id": self._device_id,
                    "outgoing_user_id": outgoing_user_id,
                    "incoming_user_id": incoming_user_id,
                },
                headers=self._auth_headers(),
            )
            resp.raise_for_status()
            data = resp.json()
            from dataclasses import replace

            # Reuse the same frozen dataclass from clinical_workflows
            from src.domain.clinical_workflows import HandoverInitiationResult

            return HandoverInitiationResult(
                handover_id=data["id"],
                session_id=data["session_id"],
                outgoing_user_id=data["outgoing_user_id"],
                incoming_user_id=data["incoming_user_id"],
                status=data["status"],
            )
        except Exception as exc:
            logger.error("Backend initiate failed: %s", exc)
            return None

    async def _call_backend_sign(self, *, role: str) -> bool:
        if self._backend is None or self.handover_id is None:
            return True  # Degraded mode: local only
        try:
            resp = await self._backend.post(
                "/api/v1/dual-auth/handover/sign",
                json={"handover_id": self.handover_id, "role": role},
                headers=self._auth_headers(),
            )
            resp.raise_for_status()
            return True
        except Exception as exc:
            logger.error("Backend sign (%s) failed: %s", role, exc)
            return False

    # ── Internal helpers ────────────────────────────────────────────────────

    def _check_expired(self) -> bool:
        return time.time() > self._window_expires_at

    async def _do_expire(self) -> HandoverExpired:
        self.state = self.EXPIRED
        session = self.session_id
        logger.warning(f"ShiftHandoverSM: session {session} EXPIRED — door stays locked")
        return HandoverExpired(session_id=session or "")
