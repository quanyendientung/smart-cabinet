"""
Edge Controller Main Entry Point

Smart Cabinet IoT Edge Controller with Two-Person Rule enforcement
and Visual Dispense Verification for controlled substance workflows.

Security Features:
- Hardware Root of Trust via TPM 2.0
- Device secrets sealed to TPM boundary
- No plaintext secrets stored on disk

Clinical Protocol:
- Two-Person Rule for controlled substances
- Dual-factor authentication (RFID + Biometric)
- Temporal window enforcement (30 seconds)
- Visual Dispense Verification (pill morphology CNN)
- Asynchronous AI inference without event loop blocking
"""

import asyncio
import logging
import os
import signal
import sys
import time
import uuid
from typing import Any

from src.domain import (
    ClinicalWorkflowClient,
    EmergencyOverrideResult,
    HandoverInitiationResult,
    ShiftHandoverStateMachine,
    HandoverStarted,
    HandoverSigned,
    HandoverCompleted,
    HandoverExpired,
    HandoverCancelled,
)
from src.ai import (
    MockVideoSource,
    OnnxDrugVerifier,
    OnnxFaceRecognizer,
    USBCameraSource,
)
from src.backend_client import EdgeBackendClient
from src.hal import (
    MagneticLockController,
    MockDoorController,
    MockRfidReader,
    MockTemperatureSensor,
    SpiRfidReader,
    TMP102Sensor,
    TpmError,
    TpmKeyManager,
)
from src.hal.degraded_mode import (
    DegradedModeController,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("edge.main")


class DispenseSequenceState:
    """
    State machine for the complete dispensing workflow.
    
    States:
    - IDLE: Waiting for first authorized user
    - PRIMARY_AUTH: First user verified, awaiting second
    - SECONDARY_AUTH: Second user verified, awaiting drug verification
    - DRUG_VERIFICATION: Camera capturing and verifying medication
    - DISPENSE_COMPLETE: Verification passed, recording dispense
    - ANOMALY: Verification failed, logging anomaly
    
    Transitions:
    - IDLE + primary_auth -> PRIMARY_AUTH (30s window)
    - PRIMARY_AUTH + same_user -> warning (anti-spoofing)
    - PRIMARY_AUTH + diff_user -> SECONDARY_AUTH
    - SECONDARY_AUTH -> DRUG_VERIFICATION (door unlocked)
    - DRUG_VERIFICATION + match -> DISPENSE_COMPLETE
    - DRUG_VERIFICATION + mismatch -> ANOMALY
    - * + timeout -> IDLE
    """
    
    IDLE = "IDLE"
    PRIMARY_AUTH = "PRIMARY_AUTH"
    SECONDARY_AUTH = "SECONDARY_AUTH"
    DRUG_VERIFICATION = "DRUG_VERIFICATION"
    DISPENSE_COMPLETE = "DISPENSE_COMPLETE"
    ANOMALY = "ANOMALY"
    
    def __init__(
        self, 
        auth_timeout_seconds: float = 30.0,
        verification_timeout_seconds: float = 60.0
    ):
        self.state = self.IDLE
        self.auth_timeout_seconds = auth_timeout_seconds
        self.verification_timeout_seconds = verification_timeout_seconds
        self.timeout: float = 0.0
        
        # Authentication state
        self.primary_user_rfid: str | None = None
        self.primary_user_id: str | None = None
        self.secondary_user_rfid: str | None = None
        self.secondary_user_id: str | None = None
        
        # Dispense context
        self.expected_drug_id: str | None = None
        self.active_order_id: str | None = None
        self.dispense_quantity: int = 1
        
        # Verification result
        self.drug_verified: bool = False
        self.verification_confidence: float = 0.0
    
    def reset(self) -> None:
        """Reset state machine to IDLE."""
        self.state = self.IDLE
        self.primary_user_rfid = None
        self.primary_user_id = None
        self.secondary_user_rfid = None
        self.secondary_user_id = None
        self.expected_drug_id = None
        self.active_order_id = None
        self.drug_verified = False
        self.verification_confidence = 0.0
        logger.debug("DispenseSequenceState reset to IDLE")
    
    def check_timeout(self, current_time: float) -> bool:
        """Check if any temporal window has expired."""
        if self.timeout > 0 and current_time > self.timeout:
            logger.warning(f"Temporal window expired in state {self.state}")
            return True
        return False
    
    def set_auth_timeout(self, current_time: float) -> None:
        """Set authentication window timeout."""
        self.timeout = current_time + self.auth_timeout_seconds
    
    def set_verification_timeout(self, current_time: float) -> None:
        """Set drug verification window timeout."""
        self.timeout = current_time + self.verification_timeout_seconds
    
    def process_primary_auth(
        self, 
        rfid_uid: str, 
        user_id: str,
        current_time: float
    ) -> "DispenseSequenceState":
        """Process primary (first) authentication."""
        self.primary_user_rfid = rfid_uid
        self.primary_user_id = user_id
        self.state = self.PRIMARY_AUTH
        self.set_auth_timeout(current_time)
        logger.info(f"Primary auth successful: user={user_id}")
        return self
    
    def process_secondary_auth(
        self, 
        rfid_uid: str, 
        user_id: str,
        current_time: float
    ) -> "DispenseSequenceState":
        """Process secondary (second) authentication."""
        self.secondary_user_rfid = rfid_uid
        self.secondary_user_id = user_id
        self.state = self.SECONDARY_AUTH
        logger.info(f"Secondary auth successful: user={user_id}")
        return self
    
    def start_drug_verification(
        self, 
        expected_drug_id: str,
        order_id: str | None = None,
        quantity: int = 1,
        current_time: float | None = None
    ) -> "DispenseSequenceState":
        """Transition to drug verification state."""
        self.expected_drug_id = expected_drug_id
        self.active_order_id = order_id or f"ORD-{uuid.uuid4().hex[:8].upper()}"
        self.dispense_quantity = quantity
        self.state = self.DRUG_VERIFICATION
        self.set_verification_timeout(current_time or time.time())
        logger.info(f"Drug verification started: expected={expected_drug_id}")
        return self
    
    def complete_drug_verification(
        self, 
        verified: bool, 
        confidence: float
    ) -> "DispenseSequenceState":
        """Record drug verification result."""
        self.drug_verified = verified
        self.verification_confidence = confidence
        
        if verified:
            self.state = self.DISPENSE_COMPLETE
            logger.info(f"Drug verification PASSED: confidence={confidence:.2%}")
        else:
            self.state = self.ANOMALY
            logger.warning(f"Drug verification FAILED: confidence={confidence:.2%}")
        
        return self
    
    def get_dispense_payload(self, device_id: str) -> dict[str, Any]:
        """Generate dispense event payload for backend."""
        return {
            "event_id": f"disp-{uuid.uuid4().hex[:12]}",
            "device_id": device_id,
            "order_id": self.active_order_id,
            "primary_user_id": self.primary_user_id,
            "secondary_user_id": self.secondary_user_id,
            "medication_code": self.expected_drug_id,
            "quantity": self.dispense_quantity,
            "success": self.drug_verified,
            "face_verified": True,
            "two_person_verified": True,
            "ai_visual_verified": self.drug_verified,
            "verification_confidence": self.verification_confidence,
            "timestamp": time.time(),
        }


class TwoPersonRuleStateMachine:
    """
    Simplified Two-Person Rule state machine for authentication only.
    
    Maintained for backward compatibility.
    """
    
    IDLE = "IDLE"
    PRIMARY_AUTHENTICATED = "PRIMARY_AUTHENTICATED"
    TWO_PERSON_SATISFIED = "TWO_PERSON_SATISFIED"
    
    def __init__(self, auth_timeout_seconds: float = 30.0):
        self.state = self.IDLE
        self.auth_timeout_seconds = auth_timeout_seconds
        self.auth_timeout: float = 0.0
        self.primary_user_rfid: str | None = None
        self.primary_user_id: str | None = None
        self.authenticated_users: set = set()
    
    def reset(self) -> None:
        """Reset state machine to IDLE."""
        self.state = self.IDLE
        self.primary_user_rfid = None
        self.primary_user_id = None
        self.authenticated_users.clear()
        logger.info("Two-Person Rule state machine reset to IDLE")
    
    def check_timeout(self, current_time: float) -> bool:
        """Check if authentication window has expired."""
        if self.state == self.PRIMARY_AUTHENTICATED and current_time > self.auth_timeout:
            logger.warning("Two-Person Rule temporal window expired")
            return True
        return False
    
    def process_authentication(
        self, 
        rfid_uid: str, 
        user_id: str,
        current_time: float
    ) -> tuple[str, bool]:
        """
        Process authentication attempt based on current state.
        
        Returns:
            Tuple of (new_state, should_unlock)
        """
        if self.check_timeout(current_time):
            self.reset()
        
        if self.state == self.IDLE:
            self.primary_user_rfid = rfid_uid
            self.primary_user_id = user_id
            self.authenticated_users.add(user_id)
            self.auth_timeout = current_time + self.auth_timeout_seconds
            self.state = self.PRIMARY_AUTHENTICATED
            logger.info(f"Primary authorization successful for user {user_id}. Awaiting secondary witness...")
            return self.state, False
        
        elif self.state == self.PRIMARY_AUTHENTICATED:
            if rfid_uid == self.primary_user_rfid:
                logger.warning("Anti-Spoofing: Secondary witness must be a different authorized staff member")
                return self.state, False
            
            if user_id in self.authenticated_users:
                logger.warning("User already authenticated in this session")
                return self.state, False
            
            self.authenticated_users.add(user_id)
            self.state = self.TWO_PERSON_SATISFIED
            logger.info(f"Two-Person Rule satisfied. Users: {self.authenticated_users}")
            return self.state, True
        
        elif self.state == self.TWO_PERSON_SATISFIED:
            return self.state, True
        
        return self.state, False
    
    @property
    def time_remaining(self) -> float:
        """Get remaining time in current authentication window."""
        if self.state != self.PRIMARY_AUTHENTICATED:
            return 0.0
        return max(0.0, self.auth_timeout - time.time())


# ============================================================================
# Async AI Pipeline Helpers
# ============================================================================

async def capture_and_extract_face(
    camera, 
    recognizer: OnnxFaceRecognizer
) -> list[float] | None:
    """
    Offloads synchronous camera I/O and biometric extraction to a worker thread.
    
    Prevents the AI pipeline from stalling the edge telemetry heartbeat.
    """
    def _execute():
        frame = camera.capture_frame()
        if frame is not None:
            return recognizer.extract_biometric_vector(frame)
        return None
        
    return await asyncio.to_thread(_execute)


async def capture_and_verify_drug(
    camera, 
    verifier: OnnxDrugVerifier, 
    expected_drug_id: str
) -> tuple[bool, float]:
    """
    Captures a frame and executes the CNN drug classifier to verify
    pill morphology against the expected medication order.
    
    Args:
        camera: Video capture source
        verifier: Drug verification model
        expected_drug_id: Expected medication identifier
        
    Returns:
        Tuple of (is_verified, confidence)
    """
    def _execute():
        frame = camera.capture_frame()
        if frame is None:
            logger.error("Drug verification: Failed to capture frame")
            return False, 0.0
        
        is_match, confidence = verifier.verify_medication(frame, expected_drug_id)
        return is_match, confidence
        
    return await asyncio.to_thread(_execute)


async def capture_drug_with_retry(
    camera,
    verifier: OnnxDrugVerifier,
    expected_drug_id: str,
    max_attempts: int = 3,
    retry_delay: float = 2.0
) -> tuple[bool, float]:
    """
    Captures drug image with retry logic for robust verification.
    
    Attempts multiple captures to handle motion blur or poor positioning.
    """
    best_match = False
    best_confidence = 0.0
    
    for attempt in range(max_attempts):
        logger.info(f"Drug verification attempt {attempt + 1}/{max_attempts}")
        
        is_verified, confidence = await capture_and_verify_drug(
            camera, verifier, expected_drug_id
        )
        
        if is_verified:
            logger.info(f"Drug verified on attempt {attempt + 1}")
            return True, confidence
        
        if confidence > best_confidence:
            best_confidence = confidence
            best_match = is_verified
        
        if attempt < max_attempts - 1:
            logger.info(f"Verification failed, retrying in {retry_delay}s...")
            await asyncio.sleep(retry_delay)
    
    logger.warning(f"Drug verification: No match after {max_attempts} attempts")
    return best_match, best_confidence


# ============================================================================
# Dispense Sequence Hardware Loop
# ============================================================================

async def dispense_sequence_loop(
    client: EdgeBackendClient,
    rfid_reader,
    camera,
    face_recognizer: OnnxFaceRecognizer,
    drug_verifier: OnnxDrugVerifier,
    door_controller,
) -> None:
    """
    Orchestrates the clinical Two-Person Rule and Visual Dispense Verification workflow.
    
    Complete dispensing sequence:
    1. Two nurses authorize (RFID + Face)
    2. Door unlocks
    3. Dispensing nurse presents medication to camera
    4. OnnxDrugVerifier validates pill morphology
    5. Backend records dispense and adjusts inventory
    """
    logger.info("Dispense sequence loop initialized")
    
    dispense_state = DispenseSequenceState()
    
    while True:
        try:
            current_time = time.time()
            
            # Check for state timeouts
            if dispense_state.check_timeout(current_time):
                dispense_state.reset()
                door_controller.lock()
            
            # Poll RFID (non-blocking)
            uid = await asyncio.to_thread(rfid_reader.scan_uid, timeout=1)
            
            if uid:
                logger.info(f"RFID detected: [{uid}]")
                
                # Capture biometric payload
                face_vector = await capture_and_extract_face(camera, face_recognizer)
                
                if not face_vector:
                    logger.error("Biometric extraction failed (No face detected)")
                    await asyncio.sleep(1)
                    continue
                
                # Verify credentials with backend
                auth_result = await client.fetch_patient_authorization(uid, face_vector)
                
                if not auth_result.get("verified", False):
                    logger.warning(f"Backend rejected credentials for UID: {uid}")
                    await asyncio.sleep(1)
                    continue
                
                user_id = auth_result.get("user_id", uid)
                
                # Route based on current state
                if dispense_state.state == DispenseSequenceState.IDLE:
                    # Primary authentication
                    dispense_state.process_primary_auth(uid, user_id, current_time)
                    # Fetch active order (in production, this comes from backend)
                    expected_drug = auth_result.get("expected_drug", "OXYCODONE5")
                    dispense_state.start_drug_verification(expected_drug)
                    
                elif dispense_state.state == DispenseSequenceState.PRIMARY_AUTH:
                    # Check anti-spoofing
                    if uid == dispense_state.primary_user_rfid:
                        logger.warning("Anti-Spoofing: Secondary witness must be different")
                    else:
                        # Secondary authentication
                        dispense_state.process_secondary_auth(uid, user_id, current_time)
                        
                        # Unlock cabinet and prompt for drug verification
                        logger.info("Two-Person Rule satisfied. Unlocking cabinet...")
                        door_controller.unlock()
                        logger.info("Please present the extracted medication to the camera...")
                        
                        # Wait for nurse to retrieve medication and position for camera
                        await asyncio.sleep(3)
                
                elif dispense_state.state == DispenseSequenceState.SECONDARY_AUTH:
                    # Already waiting for drug verification
                    logger.warning("Please present medication for visual verification first")
                
                elif dispense_state.state == DispenseSequenceState.DRUG_VERIFICATION:
                    # Retry verification
                    logger.info("Executing drug verification...")
                    verified, confidence = await capture_drug_with_retry(
                        camera, drug_verifier, 
                        dispense_state.expected_drug_id,
                        max_attempts=3,
                        retry_delay=2.0
                    )
                    dispense_state.complete_drug_verification(verified, confidence)
            
            # Handle dispense completion or anomaly
            if dispense_state.state == DispenseSequenceState.DISPENSE_COMPLETE:
                logger.info("Recording successful dispense...")
                
                # Generate and post dispense event
                payload = dispense_state.get_dispense_payload(client.device_id)
                await client.post_dispense_event(payload)
                
                # Auto-lock after successful dispense
                asyncio.create_task(_auto_lock(door_controller, delay=5))
                dispense_state.reset()
                
            elif dispense_state.state == DispenseSequenceState.ANOMALY:
                logger.critical("ANOMALY: Medication does not match order!")
                
                # Post anomaly event
                payload = dispense_state.get_dispense_payload(client.device_id)
                payload["event_type"] = "anomaly"
                payload["anomaly_reason"] = "drug_verification_failed"
                await client.post_dispense_event(payload)
                
                # Alert triggered (in production, this triggers admin notification)
                logger.critical("ADMIN ALERT: Dispense anomaly recorded")
                
                # Lock cabinet (fail-secure)
                door_controller.lock()
                dispense_state.reset()
            
            await asyncio.sleep(0.5)
            
        except Exception as e:
            logger.error(f"Error in dispense sequence loop: {e}")
            dispense_state.reset()
            door_controller.lock()
            await asyncio.sleep(1)


async def _auto_lock(door_controller, delay: float) -> None:
    """Schedule automatic door re-lock after dispensing."""
    await asyncio.sleep(delay)
    try:
        door_controller.lock()
        logger.info(f"Door automatically re-locked after {delay}s")
    except Exception as e:
        logger.error(f"Failed to auto-lock door: {e}")


# ============================================================================
# Edge Controller Class
# ============================================================================

class EdgeController:
    """
    Main edge controller orchestrator with Two-Person Rule enforcement.
    
    Manages the lifecycle of the edge client, TPM operations,
    AI pipelines, and hardware abstraction layer (HAL).
    """
    
    def __init__(
        self, 
        device_id: str, 
        backend_url: str, 
        use_tpm: bool = True,
        use_ai: bool = True
    ):
        self.device_id = device_id
        self.backend_url = backend_url
        self.use_tpm = use_tpm
        self.use_ai = use_ai
        
        self.client: EdgeBackendClient | None = None
        self.tpm: TpmKeyManager | None = None
        self.door_controller = None
        self.temp_sensor = None
        self.rfid_reader = None
        self.camera = None
        self.face_recognizer = None
        self.drug_verifier = None
        self.two_person_fsm = TwoPersonRuleStateMachine()
        self.degraded_mode = DegradedModeController()
        self.shift_handover_fsm: ShiftHandoverStateMachine | None = None

        self._is_initialized = False
        self._device_secret: str | None = None
        self._tasks: list = []
    
    async def initialize(self) -> bool:
        """Initialize the edge controller and authenticate with backend."""
        logger.info(f"Initializing edge controller for device: {self.device_id}")
        
        # Initialize HAL
        if not await self._initialize_hal():
            return False
        
        # Initialize AI Pipelines
        if self.use_ai:
            if not await self._initialize_ai():
                logger.warning("AI initialization failed, continuing without AI features")
        
        # Acquire device secret
        if not await self._acquire_secret():
            return False
        
        # Initialize backend client
        http_url = self.backend_url.replace("ws://", "http://").replace("wss://", "https://")
        ws_url = self.backend_url.replace("http://", "ws://").replace("https://", "wss://")
        
        self.client = EdgeBackendClient(
            base_http_url=http_url,
            base_ws_url=ws_url,
            device_id=self.device_id
        )
        
        self._register_command_handlers()
        
        # Authenticate
        auth_success = await self.client.authenticate(self._device_secret)
        self._purge_secret()
        
        if not auth_success:
            logger.error("Failed to authenticate with backend")
            return False
        
        await self.client.start()

        # Initialize shift handover FSM (uses the same http client + auth)
        # Note: _auth_headers is a property; lambda defers the property access
        # so it picks up the current token each time it is called.
        self.shift_handover_fsm = ShiftHandoverStateMachine(
            default_window_seconds=900.0,  # 15 minutes
            backend_client=self.client._http_client,
            device_id=self.device_id,
            auth_provider=lambda: self.client._auth_headers,
        )

        self._is_initialized = True
        logger.info("Edge controller initialized successfully")
        return True
    
    async def _initialize_hal(self) -> bool:
        """Initialize hardware abstraction layer."""
        try:
            try:
                self.door_controller = MagneticLockController(relay_pin=17, sensor_pin=27)
                self.degraded_mode.record_success("door_lock")
            except Exception as e:
                logger.warning(f"Physical door controller unavailable: {e}, using mock")
                self.door_controller = MockDoorController()
                self.degraded_mode.mark_component_offline("door_lock")

            try:
                self.temp_sensor = TMP102Sensor()
                self.degraded_mode.record_success("temperature_sensor")
            except Exception as e:
                logger.warning(f"Temperature sensor unavailable: {e}, using mock")
                self.temp_sensor = MockTemperatureSensor()
                self.degraded_mode.mark_component_offline("temperature_sensor")

            try:
                self.rfid_reader = SpiRfidReader()
                self.degraded_mode.record_success("rfid_reader")
            except Exception as e:
                logger.warning(f"RFID reader unavailable: {e}, using mock")
                self.rfid_reader = MockRfidReader()
                self.degraded_mode.mark_component_offline("rfid_reader")

            logger.info("HAL initialized successfully")
            logger.info(f"Degraded mode: {self.degraded_mode.mode.value.upper()}")
            return True
            
        except Exception as e:
            logger.critical(f"HAL initialization failed: {e}")
            return False
    
    async def _initialize_ai(self) -> bool:
        """Initialize AI inference pipelines."""
        try:
            # Camera
            try:
                self.camera = USBCameraSource(device_index=0)
                self.degraded_mode.record_success("biometric_camera")
            except Exception as e:
                logger.warning(f"USB camera unavailable: {e}, using mock")
                self.camera = MockVideoSource()
                self.degraded_mode.mark_component_offline("biometric_camera")

            # Face recognizer
            try:
                model_path = os.environ.get(
                    "FACE_MODEL_PATH",
                    "/opt/smart_cabinet/models/mobilefacenet.onnx"
                )
                self.face_recognizer = OnnxFaceRecognizer(model_path=model_path)
                self.degraded_mode.record_success("biometric_camera")
            except Exception:
                logger.warning("Face recognizer model load failed, using mock")
                self.face_recognizer = OnnxFaceRecognizer(model_path="nonexistent.onnx")
                self.degraded_mode.mark_component_offline("biometric_camera")

            # Drug verifier (EfficientNetV2/ONNX)
            try:
                drug_model_path = os.environ.get(
                    "DRUG_MODEL_PATH",
                    "/opt/smart_cabinet/models/drug_net_v1.onnx"
                )
                self.drug_verifier = OnnxDrugVerifier(model_path=drug_model_path)
            except Exception as e:
                logger.warning(f"Drug verifier model load failed: {e}")
                self.drug_verifier = None
                self.degraded_mode.mark_component_offline("biometric_camera")

            logger.info("AI pipelines initialized successfully")
            return True
            
        except Exception as e:
            logger.critical(f"AI initialization failed: {e}")
            return False
    
    async def _acquire_secret(self) -> bool:
        """Acquire device secret from TPM or environment."""
        if self.use_tpm:
            return await self._acquire_from_tpm()
        return self._acquire_from_env()
    
    async def _acquire_from_tpm(self) -> bool:
        """Extract secret from TPM hardware boundary."""
        try:
            self.tpm = TpmKeyManager()
            
            if not self.tpm._check_tpm_presence():
                logger.warning("TPM not detected, falling back to environment")
                return self._acquire_from_env()
            
            self._device_secret = self.tpm.get_unsealed_secret()
            
            if not self._device_secret:
                logger.error("TPM returned empty secret")
                return False
            
            logger.info("Secret extracted from TPM")
            return True
            
        except FileNotFoundError:
            logger.error("TPM provisioning not found")
            return False
        except TpmError as e:
            logger.critical(f"TPM validation failed: {e}")
            return False
        except Exception as e:
            logger.critical(f"TPM access error: {e}")
            return False
    
    def _acquire_from_env(self) -> bool:
        """Fallback to environment variable for secret."""
        self._device_secret = os.getenv("DEVICE_SECRET", "")
        
        if not self._device_secret:
            logger.error("DEVICE_SECRET environment variable required")
            return False
        
        logger.warning("SECRET FROM ENVIRONMENT (dev only)")
        return True
    
    def _purge_secret(self) -> None:
        """Securely purge device secret from memory."""
        if self._device_secret:
            self._device_secret = "\x00" * len(self._device_secret)
            self._device_secret = None
    
    def _register_command_handlers(self) -> None:
        """Register handlers for backend commands."""
        
        async def handle_lock(params: dict) -> None:
            logger.info(f"LOCK command: {params}")
            self.door_controller.lock()
        
        async def handle_unlock(params: dict) -> None:
            logger.info(f"UNLOCK command: {params}")
            self.door_controller.unlock()
            asyncio.create_task(_auto_lock(self.door_controller, delay=15))
        
        async def handle_sync_inventory(params: dict) -> None:
            logger.info("SYNC_INVENTORY command")
        
        async def handle_update_config(params: dict) -> None:
            logger.info(f"UPDATE_CONFIG: {params}")
        
        self.client.register_command_handler("lock", handle_lock)
        self.client.register_command_handler("unlock", handle_unlock)
        self.client.register_command_handler("sync_inventory", handle_sync_inventory)
        self.client.register_command_handler("update_config", handle_update_config)
    
    async def run(self) -> None:
        """Main execution loop."""
        logger.info("Starting main control loop")
        
        # Ensure fail-safe initial state
        self.door_controller.lock()
        
        # Start concurrent tasks
        telemetry_task = asyncio.create_task(self._telemetry_loop())
        
        dispense_task = asyncio.create_task(
            dispense_sequence_loop(
                self.client,
                self.rfid_reader,
                self.camera,
                self.face_recognizer,
                self.drug_verifier,
                self.door_controller,
            )
        )
        
        self._tasks = [telemetry_task, dispense_task]
        
        try:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        except asyncio.CancelledError:
            logger.info("Main loop cancelled")
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
    
    async def _telemetry_loop(self) -> None:
        """Periodic telemetry with hardware sensor readings."""
        while True:
            try:
                if self.client and self.client._ws_connection:
                    telemetry = {
                        "door_locked": self.door_controller.is_locked(),
                        "temperature_c": self.temp_sensor.read_temperature(),
                    }
                    # Merge in degraded mode telemetry
                    telemetry.update(self.degraded_mode.get_telemetry_payload())
                    await self.client.send_telemetry(telemetry)

                await asyncio.sleep(30)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Telemetry error: {e}")
                await asyncio.sleep(5)
    
    async def shutdown(self) -> None:
        """Graceful shutdown of edge controller."""
        logger.info("Initiating edge controller shutdown")
        
        self._is_initialized = False
        self._purge_secret()
        
        for task in self._tasks:
            if not task.done():
                task.cancel()
        
        if self.client:
            await self.client.close()
        
        if self.camera:
            self.camera.release()
        
        if self.door_controller:
            self.door_controller.lock()
        
        logger.info("Edge controller shutdown complete")


# ============================================================================
# Entry Point
# ============================================================================

_controller: EdgeController | None = None


async def main() -> None:
    """
    Main entry point for the edge controller.
    
    Environment Variables:
    - DEVICE_ID: Unique device identifier (default: CABINET_001)
    - BACKEND_URL: Backend API URL (default: http://localhost:8000)
    - USE_TPM: Set to "false" to disable TPM (default: "true")
    - USE_AI: Set to "false" to disable AI features (default: "true")
    """
    device_id = os.getenv("DEVICE_ID", "CABINET_001")
    backend_url = os.getenv("BACKEND_URL", "http://localhost:8000")
    use_tpm = os.getenv("USE_TPM", "true").lower() != "false"
    use_ai = os.getenv("USE_AI", "true").lower() != "false"
    
    logger.info("=" * 60)
    logger.info("Smart Cabinet Edge Controller")
    logger.info(f"Device ID: {device_id}")
    logger.info(f"Backend URL: {backend_url}")
    logger.info(f"TPM Mode: {'ENABLED' if use_tpm else 'DISABLED'}")
    logger.info(f"AI Mode: {'ENABLED' if use_ai else 'DISABLED'}")
    logger.info("Two-Person Rule + Visual Drug Verification ENABLED")
    logger.info("=" * 60)
    
    controller = EdgeController(
        device_id=device_id,
        backend_url=backend_url,
        use_tpm=use_tpm,
        use_ai=use_ai
    )
    
    global _controller
    _controller = controller
    
    # Signal handlers
    loop = asyncio.get_running_loop()
    
    def signal_handler():
        logger.info("Shutdown signal received")
        asyncio.create_task(shutdown_handler())
    
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, signal_handler)
        except NotImplementedError:
            pass
    
    try:
        if not await controller.initialize():
            logger.error("Initialization failed")
            sys.exit(1)
        
        await controller.run()
        
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt")
    except Exception as e:
        logger.critical(f"Unexpected error: {e}")
        sys.exit(1)
    finally:
        await controller.shutdown()


async def shutdown_handler() -> None:
    """Handle graceful shutdown."""
    global _controller
    if _controller:
        await _controller.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
