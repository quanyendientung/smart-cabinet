"""
Degraded Mode Controller

Implements the fail-safe degraded-mode state machine for the Smart Cabinet edge
device. When hardware components fail, the cabinet transitions through defined
operational modes rather than failing silently.

Operational Modes
-----------------
NORMAL: All critical components operational. Full feature set available.

DEGRADED: One or more non-critical components have failed. Reduced feature
          set — controlled substances can still be dispensed with additional
          manual verification steps. Standard medications unaffected.

CRITICAL: One or more critical components have failed. Cabinet enters
          locked-down state. Only emergency override dispense is available,
          and only with pharmacist authorization. All other operations blocked.

Component Classification
-----------------------
CRITICAL:
  - Door lock (no dispense possible without lock)
  - Network connectivity (no audit sync possible)
  - Primary authentication (cannot identify users)

NON_CRITICAL:
  - Temperature sensor (environment monitoring only)
  - Secondary biometric (redundant authentication)
  - Camera (visual drug verification offline)
  - Weight sensor (inventory tracking offline)

Mode Transition Rules
--------------------
NORMAL  -> DEGRADED    : any non-critical component fails
NORMAL  -> CRITICAL    : any critical component fails
DEGRADED -> CRITICAL   : a critical component fails (while in degraded)
DEGRADED -> NORMAL    : all previously-failed non-critical components restored
CRITICAL -> DEGRADED   : non-critical failure clears; critical component still failed
CRITICAL -> NORMAL    : all critical components restored (and no non-critical failures)
"""

import logging
import time
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger("edge.degraded")


class ComponentCategory(str, Enum):
    """Classification of hardware components by operational impact."""

    CRITICAL = "critical"
    NON_CRITICAL = "non_critical"


class OperationalMode(str, Enum):
    """Cabinet operational mode determined by component health."""

    NORMAL = "normal"
    DEGRADED = "degraded"
    CRITICAL = "critical"


class ComponentHealthStatus(str, Enum):
    """Health status of an individual component."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"   # Intermittent failures
    FAILED = "failed"       # Complete failure


# Default component definitions — defined after enums to avoid forward-reference errors
_DEFAULT_COMPONENTS: dict[str, ComponentCategory] = {
    "door_lock": ComponentCategory.CRITICAL,
    "rfid_reader": ComponentCategory.CRITICAL,
    "network": ComponentCategory.CRITICAL,
    "temperature_sensor": ComponentCategory.NON_CRITICAL,
    "biometric_camera": ComponentCategory.NON_CRITICAL,
    "weight_sensor": ComponentCategory.NON_CRITICAL,
    "led_indicator": ComponentCategory.NON_CRITICAL,
}


@dataclass
class ComponentHealth:
    """Health record for a single hardware component."""

    name: str
    category: ComponentCategory
    status: ComponentHealthStatus = ComponentHealthStatus.HEALTHY
    failure_count: int = 0
    last_failure_at: float | None = None
    consecutive_successes: int = 0
    recovery_threshold: int = 3  # Successful reads before marking recovered

    def record_success(self) -> None:
        """Record a successful operation."""
        if self.status != ComponentHealthStatus.HEALTHY:
            self.consecutive_successes += 1
            if self.consecutive_successes >= self.recovery_threshold:
                logger.info(f"Component {self.name} recovered to HEALTHY")
                self.status = ComponentHealthStatus.HEALTHY
                self.consecutive_successes = 0
                self.failure_count = 0

    def record_failure(self) -> None:
        """Record a failed operation."""
        self.failure_count += 1
        self.consecutive_successes = 0
        self.last_failure_at = time.time()
        if self.status != ComponentHealthStatus.FAILED:
            if self.failure_count >= 3:
                self.status = ComponentHealthStatus.FAILED
                logger.warning(f"Component {self.name} transitioned to FAILED")

    @property
    def is_critical_failed(self) -> bool:
        return (
            self.category == ComponentCategory.CRITICAL
            and self.status == ComponentHealthStatus.FAILED
        )

    @property
    def is_non_critical_failed(self) -> bool:
        return (
            self.category == ComponentCategory.NON_CRITICAL
            and self.status == ComponentHealthStatus.FAILED
        )


class DegradedModeController:
    """
    Manages cabinet operational mode based on component health.

    Implements the fail-safe state machine described in the module docstring.
    All component checks route through this controller so mode transitions
    are always deliberate and auditable.
    """

    def __init__(self) -> None:
        self._components: dict[str, ComponentHealth] = {}
        for name, category in _DEFAULT_COMPONENTS.items():
            self._components[name] = ComponentHealth(name=name, category=category)

        self._mode: OperationalMode = OperationalMode.NORMAL
        self._mode_since: float = time.time()
        self._on_mode_change: list[callable] = []

        logger.info("Degraded Mode Controller initialized in NORMAL mode")

    # ── Mode queries ────────────────────────────────────────────────────────

    @property
    def mode(self) -> OperationalMode:
        return self._mode

    @property
    def mode_since(self) -> float:
        return self._mode_since

    def get_component_health(self, name: str) -> ComponentHealth | None:
        return self._components.get(name)

    def get_all_health(self) -> dict[str, dict]:
        return {
            name: {
                "status": comp.status.value,
                "category": comp.category.value,
                "failure_count": comp.failure_count,
                "last_failure_at": comp.last_failure_at,
                "is_failed": comp.status == ComponentHealthStatus.FAILED,
            }
            for name, comp in self._components.items()
        }

    def is_operation_allowed(self, operation: str) -> tuple[bool, str]:
        """
        Check if an operation is permitted in the current mode.

        Args:
            operation: One of the OPERATION constants below.

        Returns:
            Tuple of (allowed, reason_if_blocked).
        """
        if self._mode == OperationalMode.CRITICAL:
            allowed = operation in (
                OPERATION.EMERGENCY_DISPENSE,
                OPERATION.LOCK,
                OPERATION.STATUS_READ,
            )
            if not allowed:
                return False, (
                    "Cabinet is in CRITICAL mode. Only emergency dispense, "
                    "lock, and status-read operations are permitted."
                )

        if self._mode == OperationalMode.DEGRADED:
            if operation == OPERATION.VISUAL_DRUG_VERIFICATION:
                return False, (
                    "Biometric camera is offline. Visual drug verification "
                    "is unavailable. Proceed with manual verification."
                )
            if operation == OPERATION.WEIGHT_BASED_DISPENSE:
                return False, (
                    "Weight sensor is offline. Weight-based dispense tracking "
                    "is unavailable. Record quantity manually."
                )

        return True, ""

    # ── Component health updates ────────────────────────────────────────────

    def record_success(self, component: str) -> None:
        """Record a successful operation for a component."""
        if component not in self._components:
            logger.warning(f"Unknown component: {component}")
            return
        self._components[component].record_success()
        self._recalculate_mode()

    def record_failure(self, component: str) -> None:
        """Record a failed operation for a component."""
        if component not in self._components:
            logger.warning(f"Unknown component: {component}")
            return
        self._components[component].record_failure()
        self._recalculate_mode()

    def mark_component_offline(self, component: str) -> None:
        """Force a component to FAILED status (e.g., init failure)."""
        if component not in self._components:
            logger.warning(f"Unknown component: {component}")
            return
        comp = self._components[component]
        comp.status = ComponentHealthStatus.FAILED
        logger.warning(f"Component {component} marked offline as {comp.category.value}")
        self._recalculate_mode()

    # ── Mode transition ─────────────────────────────────────────────────────

    def _recalculate_mode(self) -> None:
        """Recalculate the operational mode based on component health."""
        critical_failed = any(
            c.is_critical_failed for c in self._components.values()
        )
        non_critical_failed = any(
            c.is_non_critical_failed for c in self._components.values()
        )

        if critical_failed:
            new_mode = OperationalMode.CRITICAL
        elif non_critical_failed:
            new_mode = OperationalMode.DEGRADED
        else:
            new_mode = OperationalMode.NORMAL

        if new_mode != self._mode:
            old_mode = self._mode
            self._mode = new_mode
            self._mode_since = time.time()
            logger.warning(
                f"Mode transition: {old_mode.value.upper()} -> {new_mode.value.upper()}"
            )
            self._notify_mode_change(old_mode, new_mode)

    def _notify_mode_change(
        self, old_mode: OperationalMode, new_mode: OperationalMode
    ) -> None:
        for callback in self._on_mode_change:
            try:
                callback(old_mode, new_mode)
            except Exception as e:
                logger.error(f"Mode-change callback error: {e}")

    def register_mode_change_callback(self, callback: callable) -> None:
        """Register a callback to be called on mode transitions."""
        self._on_mode_change.append(callback)

    # ── Telemetry payload ────────────────────────────────────────────────────

    def get_telemetry_payload(self) -> dict:
        """Return the degraded-mode portion of the telemetry payload."""
        return {
            "operational_mode": self._mode.value,
            "mode_since_seconds": time.time() - self._mode_since,
            "component_health": self.get_all_health(),
            "critical_failed": any(c.is_critical_failed for c in self._components.values()),
            "non_critical_failed": any(c.is_non_critical_failed for c in self._components.values()),
        }


class Operation(str, Enum):
    """Operations that may be gated by degraded mode."""

    STANDARD_DISPENSE = "standard_dispense"
    CONTROLLED_DISPENSE = "controlled_dispense"
    VISUAL_DRUG_VERIFICATION = "visual_drug_verification"
    WEIGHT_BASED_DISPENSE = "weight_based_dispense"
    RFID_SCAN = "rfid_scan"
    FACE_RECOGNITION = "face_recognition"
    BIOMETRIC_FALLBACK = "biometric_fallback"
    INVENTORY_VERIFICATION = "inventory_verification"
    SHIFT_HANDOVER = "shift_handover"
    EMERGENCY_DISPENSE = "emergency_dispense"
    LOCK = "lock"
    STATUS_READ = "status_read"


OPERATION = Operation  # Alias for cleaner external use
