"""Edge clinical workflow orchestrators.

These orchestrators wrap backend calls for safety-critical clinical flows
that the edge controller initiates locally when two-factor authentication
completes on-device. They isolate the HTTP shape of the backend behind a
small, typed surface that the rest of the edge runtime can call.

Currently supports:
- Shift handover initiation and dual-signature progression.
- Emergency override recording for cabinets in DEGRADED or CRITICAL mode.

All network errors are non-fatal at the orchestrator level — callers decide
whether a failure should halt dispense or simply be queued for later audit.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import httpx

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class HandoverInitiationResult:
    """Outcome of starting a shift handover at the cabinet."""

    handover_id: str
    session_id: str
    outgoing_user_id: str
    incoming_user_id: str
    status: str
    window_expires_at: str | None = None


@dataclass(frozen=True, slots=True)
class EmergencyOverrideResult:
    """Outcome of an emergency override invocation."""

    event_id: str
    authorizer: str
    override_reason: str
    requires_review: bool
    message: str


class ClinicalWorkflowClient:
    """Thin async wrapper around clinical-workflow backend endpoints.

    Designed to be constructed once per cabinet session and reused for
    every handover/override event the cabinet participates in.
    """

    def __init__(
        self,
        http_client: httpx.AsyncClient,
        device_id: str,
        auth_header_provider: Any,
    ) -> None:
        self._client = http_client
        self._device_id = device_id
        self._auth = auth_header_provider

    def _headers(self) -> dict[str, str]:
        try:
            return self._auth()
        except (ValueError, RuntimeError, AttributeError):
            logger.warning("Auth header provider raised; using empty headers")
            return {}

    async def initiate_shift_handover(
        self,
        outgoing_user_id: str,
        incoming_user_id: str,
    ) -> HandoverInitiationResult | None:
        """Open a shift handover window for the cabinet.

        Returns ``None`` when the backend rejects the request or is offline;
        the caller (edge FSM) should keep the door locked in that case.
        """
        payload = {
            "device_id": self._device_id,
            "outgoing_user_id": outgoing_user_id,
            "incoming_user_id": incoming_user_id,
        }
        try:
            response = await self._client.post(
                "/api/v1/dual-auth/handover",
                json=payload,
                headers=self._headers(),
            )
            response.raise_for_status()
            data = response.json()
            return HandoverInitiationResult(
                handover_id=data["id"],
                session_id=data["session_id"],
                outgoing_user_id=data["outgoing_user_id"],
                incoming_user_id=data["incoming_user_id"],
                status=data["status"],
            )
        except httpx.HTTPError as exc:
            logger.error("Shift handover initiation failed: %s", exc)
            return None

    async def sign_shift_handover(
        self,
        handover_id: str,
        role: str,
    ) -> bool:
        """Record an outgoing/incoming sign-off against an open handover.

        ``role`` must be either ``"outgoing"`` or ``"incoming"``. The backend
        enforces that the signing user matches the handover's declared user.
        """
        if role not in {"outgoing", "incoming"}:
            raise ValueError(f"Invalid role for handover sign-off: {role!r}")
        payload = {"handover_id": handover_id, "role": role}
        try:
            response = await self._client.post(
                "/api/v1/dual-auth/handover/sign",
                json=payload,
                headers=self._headers(),
            )
            response.raise_for_status()
            return True
        except httpx.HTTPError as exc:
            logger.error("Handover sign-off failed (%s): %s", role, exc)
            return False

    async def record_emergency_override(
        self,
        *,
        quantity: int,
        override_reason: str,
        override_authorizer_id: str,
        order_id: str | None = None,
        medication_id: str | None = None,
    ) -> EmergencyOverrideResult | None:
        """Record an emergency override dispense.

        The backend requires that:
          - The authorizer has ``can_authorize_controlled`` permission.
          - The cabinet is in DEGRADED or CRITICAL mode (returns 409 otherwise).

        Returns ``None`` if the backend rejected the call. The event is *not*
        considered complete from a regulatory standpoint until the backend
        persists it, so callers must not skip the post-incident review.
        """
        if quantity <= 0:
            raise ValueError("quantity must be a positive integer")
        if not override_reason:
            raise ValueError("override_reason is required for emergency override")
        if not override_authorizer_id:
            raise ValueError("override_authorizer_id is required for emergency override")

        payload: dict[str, Any] = {
            "quantity": quantity,
            "override_reason": override_reason,
            "override_authorizer_id": override_authorizer_id,
            "device_id": self._device_id,
        }
        if order_id is not None:
            payload["order_id"] = order_id
        if medication_id is not None:
            payload["medication_id"] = medication_id

        try:
            response = await self._client.post(
                "/api/v1/dual-auth/emergency-override",
                json=payload,
                headers=self._headers(),
            )
            response.raise_for_status()
            data = response.json()
            return EmergencyOverrideResult(
                event_id=data["event_id"],
                authorizer=data["authorizer"],
                override_reason=data["override_reason"],
                requires_review=bool(data.get("requires_review", True)),
                message=data.get("message", ""),
            )
        except httpx.HTTPError as exc:
            logger.error("Emergency override request failed: %s", exc)
            return None


__all__ = [
    "ClinicalWorkflowClient",
    "EmergencyOverrideResult",
    "HandoverInitiationResult",
]