"""Edge domain layer — clinical-workflow orchestrators and state machines."""

from .clinical_workflows import (
    ClinicalWorkflowClient,
    EmergencyOverrideResult,
    HandoverInitiationResult,
)
from .shift_handover import (
    ShiftHandoverStateMachine,
    HandoverStarted,
    HandoverSigned,
    HandoverCompleted,
    HandoverExpired,
    HandoverCancelled,
)

__all__ = [
    "ClinicalWorkflowClient",
    "EmergencyOverrideResult",
    "HandoverInitiationResult",
    # Shift handover
    "ShiftHandoverStateMachine",
    "HandoverStarted",
    "HandoverSigned",
    "HandoverCompleted",
    "HandoverExpired",
    "HandoverCancelled",
]
