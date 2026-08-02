"""
Edge Controller Main Entry Point

Smart Cabinet IoT Edge Controller with Two-Person Rule enforcement
for controlled substance dispensing workflows.

Security Features:
- Hardware Root of Trust via TPM 2.0
- Device secrets sealed to TPM boundary
- No plaintext secrets stored on disk

Clinical Protocol:
- Two-Person Rule for controlled substances
- Dual-factor authentication (RFID + Biometric)
- Temporal window enforcement (30 seconds)
- Asynchronous AI inference without event loop blocking
"""

import asyncio
import logging
import os
import signal
import sys
import time
from typing import Optional, List

from src.backend_client import EdgeBackendClient
from src.hal import (
    TpmKeyManager,
    TpmError,
    MagneticLockController,
    TMP102Sensor,
    SpiRfidReader,
    MockDoorController,
    MockRfidReader,
    MockTemperatureSensor,
    get_hardware_controller,
)
from src.ai import (
    USBCameraSource,
    OnnxFaceRecognizer,
    OnnxDrugVerifier,
    MockVideoSource,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("edge.main")


class TwoPersonRuleStateMachine:
    """
    State machine enforcing the clinical Two-Person Rule for controlled substance dispensing.
    
    States:
    - IDLE: Waiting for first authorized user
    - PRIMARY_AUTHENTICATED: First user verified, awaiting second user
    - TWO_PERSON_SATISFIED: Both users verified, door unlocked
    
    Transitions:
    - IDLE + valid_auth -> PRIMARY_AUTHENTICATED (starts 30s window)
    - PRIMARY_AUTHENTICATED + same_user -> anti_spoofing_warning
    - PRIMARY_AUTHENTICATED + timeout -> IDLE
    - PRIMARY_AUTHENTICATED + different_valid_user -> TWO_PERSON_SATISFIED
    - TWO_PERSON_SATISFIED + door_closed -> IDLE
    """
    
    IDLE = "IDLE"
    PRIMARY_AUTHENTICATED = "PRIMARY_AUTHENTICATED"
    TWO_PERSON_SATISFIED = "TWO_PERSON_SATISFIED"
    
    def __init__(self, auth_timeout_seconds: float = 30.0):
        self.state = self.IDLE
        self.auth_timeout_seconds = auth_timeout_seconds
        self.auth_timeout: float = 0.0
        self.primary_user_rfid: Optional[str] = None
        self.primary_user_id: Optional[str] = None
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
        
        Args:
            rfid_uid: RFID badge identifier
            user_id: Backend-verified user ID
            current_time: Current timestamp
            
        Returns:
            Tuple of (new_state, should_unlock)
        """
        # Check for timeout
        if self.check_timeout(current_time):
            self.reset()
        
        if self.state == self.IDLE:
            # Primary authentication
            self.primary_user_rfid = rfid_uid
            self.primary_user_id = user_id
            self.authenticated_users.add(user_id)
            self.auth_timeout = current_time + self.auth_timeout_seconds
            self.state = self.PRIMARY_AUTHENTICATED
            logger.info(f"Primary authorization successful for user {user_id}. Awaiting secondary witness...")
            return self.state, False
        
        elif self.state == self.PRIMARY_AUTHENTICATED:
            # Check for same-user anti-spoofing
            if rfid_uid == self.primary_user_rfid:
                logger.warning("Anti-spoofing: Secondary witness must be a different authorized staff member")
                return self.state, False
            
            # Different user - check if already authenticated
            if user_id in self.authenticated_users:
                logger.warning("User already authenticated in this session")
                return self.state, False
            
            # Secondary authentication success
            self.authenticated_users.add(user_id)
            self.state = self.TWO_PERSON_SATISFIED
            logger.info(f"Two-Person Rule satisfied. Users: {self.authenticated_users}")
            return self.state, True
        
        elif self.state == self.TWO_PERSON_SATISFIED:
            # Already satisfied, door should be unlocked
            return self.state, True
        
        return self.state, False
    
    @property
    def time_remaining(self) -> float:
        """Get remaining time in current authentication window."""
        if self.state != self.PRIMARY_AUTHENTICATED:
            return 0.0
        return max(0.0, self.auth_timeout - time.time())


async def capture_and_extract_face(
    camera, 
    recognizer: OnnxFaceRecognizer
) -> Optional[List[float]]:
    """
    Offloads synchronous camera I/O and neural network inference to a worker thread.
    
    Prevents the AI pipeline from stalling the edge telemetry heartbeat.
    """
    def _execute_pipeline():
        frame = camera.capture_frame()
        if frame is not None:
            return recognizer.extract_biometric_vector(frame)
        return None
        
    return await asyncio.to_thread(_execute_pipeline)


async def hardware_polling_loop(
    client: EdgeBackendClient,
    rfid_reader,
    camera,
    face_recognizer: OnnxFaceRecognizer,
    door_controller,
    two_person_fsm: TwoPersonRuleStateMachine
) -> None:
    """
    Main hardware orchestration loop enforcing the clinical Two-Person Rule.
    
    Requires two distinct, authorized credentials within a 30-second window.
    """
    logger.info("Hardware and AI polling loop initialized")
    
    while True:
        try:
            # Offload blocking SPI read to thread pool
            uid = await asyncio.to_thread(rfid_reader.scan_uid, timeout=2)
            current_time = time.time()
            
            if uid:
                logger.info(f"RFID tag detected: [{uid}]. Capturing biometric payload...")
                
                # Execute AI Vision Pipeline (offloaded to prevent event loop blocking)
                face_vector = await capture_and_extract_face(camera, face_recognizer)
                
                if not face_vector:
                    logger.error("Biometric extraction failed (No face detected in FOV)")
                    await asyncio.sleep(2)
                    continue
                
                # Transmit credentials to backend for cryptographic validation
                auth_result = await client.fetch_patient_authorization(
                    rfid_uid=uid,
                    face_vector=face_vector
                )
                
                if not auth_result.get("verified", False):
                    logger.warning(f"Backend rejected credentials for UID: {uid}")
                    await asyncio.sleep(2)
                    continue
                
                user_id = auth_result.get("user_id", uid)
                
                # Process through Two-Person Rule state machine
                new_state, should_unlock = two_person_fsm.process_authentication(
                    rfid_uid=uid,
                    user_id=user_id,
                    current_time=current_time
                )
                
                if should_unlock:
                    logger.info("Two-Person Rule satisfied. Engaging hardware actuation.")
                    door_controller.unlock()
                    
                    # Schedule automatic re-engagement (fail-safe)
                    asyncio.create_task(_auto_lock(door_controller, delay=15))
                    
                    # Reset state after actuation
                    two_person_fsm.reset()
            
            # Prevent CPU starvation
            await asyncio.sleep(0.5)
            
        except Exception as e:
            logger.error(f"Error in hardware polling loop: {e}")
            await asyncio.sleep(1)


async def _auto_lock(door_controller, delay: float) -> None:
    """Schedule automatic door re-lock after dispensing."""
    await asyncio.sleep(delay)
    try:
        door_controller.lock()
        logger.info(f"Door automatically re-locked after {delay}s")
    except Exception as e:
        logger.error(f"Failed to auto-lock door: {e}")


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
        
        self.client: Optional[EdgeBackendClient] = None
        self.tpm: Optional[TpmKeyManager] = None
        self.door_controller = None
        self.temp_sensor = None
        self.rfid_reader = None
        self.camera = None
        self.face_recognizer = None
        self.drug_verifier = None
        self.two_person_fsm = TwoPersonRuleStateMachine()
        
        self._is_initialized = False
        self._device_secret: Optional[str] = None
        self._tasks: list = []
    
    async def initialize(self) -> bool:
        """
        Initialize the edge controller and authenticate with backend.
        
        Initializes:
        - Hardware Abstraction Layer (HAL)
        - AI Inference Pipelines
        - TPM cryptographic operations
        - Backend WebSocket/HTTP client
        
        Returns:
            True if initialization succeeded, False otherwise
        """
        logger.info(f"Initializing edge controller for device: {self.device_id}")
        
        # Step 1: Initialize Hardware Abstraction Layer
        if not await self._initialize_hal():
            return False
        
        # Step 2: Initialize AI Pipelines
        if self.use_ai:
            if not await self._initialize_ai():
                logger.warning("AI initialization failed, continuing without AI features")
        
        # Step 3: Acquire device secret (TPM or environment)
        if not await self._acquire_secret():
            return False
        
        # Step 4: Initialize backend client
        http_url = self.backend_url.replace("ws://", "http://").replace("wss://", "https://")
        ws_url = self.backend_url.replace("http://", "ws://").replace("https://", "wss://")
        
        self.client = EdgeBackendClient(
            base_http_url=http_url,
            base_ws_url=ws_url,
            device_id=self.device_id
        )
        
        self._register_command_handlers()
        
        # Step 5: Authenticate with backend
        auth_success = await self.client.authenticate(self._device_secret)
        self._purge_secret()
        
        if not auth_success:
            logger.error("Failed to authenticate with backend")
            return False
        
        # Step 6: Start background tasks
        await self.client.start()
        
        self._is_initialized = True
        logger.info("Edge controller initialized successfully")
        return True
    
    async def _initialize_hal(self) -> bool:
        """Initialize hardware abstraction layer."""
        try:
            # Initialize door controller
            try:
                self.door_controller = MagneticLockController(relay_pin=17, sensor_pin=27)
            except Exception:
                logger.warning("Physical door controller unavailable, using mock")
                self.door_controller = MockDoorController()
            
            # Initialize temperature sensor
            try:
                self.temp_sensor = TMP102Sensor()
            except Exception:
                logger.warning("Temperature sensor unavailable, using mock")
                self.temp_sensor = MockTemperatureSensor()
            
            # Initialize RFID reader
            try:
                self.rfid_reader = SpiRfidReader()
            except Exception:
                logger.warning("RFID reader unavailable, using mock")
                self.rfid_reader = MockRfidReader()
            
            logger.info("HAL initialized successfully")
            return True
            
        except Exception as e:
            logger.critical(f"HAL initialization failed: {e}")
            return False
    
    async def _initialize_ai(self) -> bool:
        """Initialize AI inference pipelines."""
        try:
            # Initialize camera
            try:
                self.camera = USBCameraSource(device_index=0)
            except Exception:
                logger.warning("USB camera unavailable, using mock video source")
                self.camera = MockVideoSource()
            
            # Initialize face recognizer
            try:
                model_path = os.environ.get(
                    "FACE_MODEL_PATH", 
                    "/opt/smart_cabinet/models/mobilefacenet.onnx"
                )
                self.face_recognizer = OnnxFaceRecognizer(model_path=model_path)
            except Exception as e:
                logger.warning(f"Face recognizer model load failed: {e}, using mock")
                self.face_recognizer = OnnxFaceRecognizer(model_path="nonexistent.onnx")
            
            # Initialize drug verifier (optional)
            try:
                drug_model_path = os.environ.get(
                    "DRUG_MODEL_PATH",
                    "/opt/smart_cabinet/models/drug_net_v1.onnx"
                )
                self.drug_verifier = OnnxDrugVerifier(model_path=drug_model_path)
            except Exception as e:
                logger.warning(f"Drug verifier model load failed: {e}")
                self.drug_verifier = None
            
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
            logger.info("Run: python -m scripts.provision_tpm <secret>")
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
            logger.error("DEVICE_SECRET environment variable required when TPM unavailable")
            return False
        
        logger.warning("SECRET FROM ENVIRONMENT - NOT TPM PROTECTED (dev only)")
        return True
    
    def _purge_secret(self) -> None:
        """Securely purge device secret from memory."""
        if self._device_secret:
            self._device_secret = "\x00" * len(self._device_secret)
            self._device_secret = None
            logger.debug("Device secret purged from memory")
    
    def _register_command_handlers(self) -> None:
        """Register handlers for backend commands."""
        
        async def handle_lock(params: dict) -> None:
            logger.info(f"LOCK command: {params}")
            self.door_controller.lock()
            self.two_person_fsm.reset()
        
        async def handle_unlock(params: dict) -> None:
            logger.info(f"UNLOCK command: {params}")
            self.door_controller.unlock()
            asyncio.create_task(_auto_lock(self.door_controller, delay=15))
        
        async def handle_sync_inventory(params: dict) -> None:
            logger.info("SYNC_INVENTORY command")
            # await self._sync_inventory()
        
        async def handle_update_config(params: dict) -> None:
            logger.info(f"UPDATE_CONFIG: {params}")
            # Apply configuration changes
        
        self.client.register_command_handler("lock", handle_lock)
        self.client.register_command_handler("unlock", handle_unlock)
        self.client.register_command_handler("sync_inventory", handle_sync_inventory)
        self.client.register_command_handler("update_config", handle_update_config)
    
    async def run(self) -> None:
        """Main execution loop with concurrent telemetry and hardware polling."""
        logger.info("Starting main control loop")
        
        # Ensure fail-safe initial state
        self.door_controller.lock()
        
        # Start concurrent tasks
        telemetry_task = asyncio.create_task(self._telemetry_loop())
        hardware_task = asyncio.create_task(
            hardware_polling_loop(
                self.client,
                self.rfid_reader,
                self.camera,
                self.face_recognizer,
                self.door_controller,
                self.two_person_fsm
            )
        )
        
        self._tasks = [telemetry_task, hardware_task]
        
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
                        "two_person_state": self.two_person_fsm.state,
                        "auth_window_remaining": self.two_person_fsm.time_remaining,
                        "door_locked": self.door_controller.is_locked(),
                        "temperature_c": self.temp_sensor.read_temperature(),
                    }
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
        
        # Cancel all tasks
        for task in self._tasks:
            if not task.done():
                task.cancel()
        
        # Close client
        if self.client:
            await self.client.close()
        
        # Release hardware
        if self.camera:
            self.camera.release()
        
        # Fail-safe lock
        if self.door_controller:
            self.door_controller.lock()
        
        logger.info("Edge controller shutdown complete")


# Global controller instance
_controller: Optional[EdgeController] = None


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
