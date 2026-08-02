"""
Edge Controller Main Entry Point

Initializes the Smart Cabinet edge controller, establishing bidirectional
communication with the centralized backend.

Security Features:
- Hardware Root of Trust via TPM 2.0
- Device secrets sealed to TPM boundary
- No plaintext secrets stored on disk

Features:
- Device authentication and session management
- Real-time telemetry streaming via WebSocket
- Local event queuing for network resilience
- Command routing from backend to hardware HAL
"""

import asyncio
import logging
import os
import signal
import sys
from typing import Optional

from src.backend_client import EdgeBackendClient
from src.hal import TpmKeyManager, TpmError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("edge.main")


class EdgeController:
    """
    Main edge controller orchestrator.
    
    Manages the lifecycle of the edge client, TPM operations,
    and interfaces with the hardware abstraction layer (HAL).
    """
    
    def __init__(self, device_id: str, backend_url: str, use_tpm: bool = True):
        self.device_id = device_id
        self.backend_url = backend_url
        self.use_tpm = use_tpm
        
        self.client: Optional[EdgeBackendClient] = None
        self.tpm: Optional[TpmKeyManager] = None
        self._is_initialized = False
        self._device_secret: Optional[str] = None
    
    async def initialize(self) -> bool:
        """
        Initialize the edge controller and authenticate with backend.
        
        Returns:
            True if initialization succeeded, False otherwise
        """
        logger.info(f"Initializing edge controller for device: {self.device_id}")
        
        # Step 1: Acquire device secret
        if not await self._acquire_secret():
            return False
        
        # Step 2: Parse HTTP and WS URLs
        http_url = self.backend_url.replace("ws://", "http://").replace("wss://", "https://")
        ws_url = self.backend_url.replace("http://", "ws://").replace("https://", "wss://")
        
        # Step 3: Initialize backend client
        self.client = EdgeBackendClient(
            base_http_url=http_url,
            base_ws_url=ws_url,
            device_id=self.device_id
        )
        
        # Register hardware command handlers
        self._register_command_handlers()
        
        # Step 4: Authenticate with backend
        auth_success = await self.client.authenticate(self._device_secret)
        
        # Security: Purge secret from memory immediately after use
        self._purge_secret()
        
        if not auth_success:
            logger.error("Failed to authenticate with backend. Aborting initialization.")
            return False
        
        logger.info("Device authentication successful")
        
        # Step 5: Start background tasks
        await self.client.start()
        
        self._is_initialized = True
        logger.info("Edge controller initialized successfully")
        return True
    
    async def _acquire_secret(self) -> bool:
        """
        Acquires the device secret from TPM or fallback source.
        
        Returns:
            True if secret was acquired, False otherwise
        """
        if self.use_tpm:
            return await self._acquire_from_tpm()
        else:
            return self._acquire_from_env()
    
    async def _acquire_from_tpm(self) -> bool:
        """
        Extracts the device secret from the TPM hardware boundary.
        
        Returns:
            True if secret was extracted successfully
        """
        logger.info("Acquiring secret from TPM Hardware Root of Trust...")
        
        try:
            self.tpm = TpmKeyManager()
            
            # Verify TPM presence
            if not self.tpm._check_tpm_presence():
                logger.warning("TPM not detected. Falling back to environment secret.")
                return self._acquire_from_env()
            
            # Unseal secret from TPM
            self._device_secret = self.tpm.get_unsealed_secret()
            
            if not self._device_secret:
                logger.error("TPM returned empty secret")
                return False
            
            logger.info("Secret successfully extracted from TPM")
            return True
            
        except FileNotFoundError as e:
            logger.error(f"TPM provisioning not found: {e}")
            logger.info("To provision device, run: python -m scripts.provision_tpm <secret>")
            return False
            
        except TpmError as e:
            logger.critical(f"TPM Hardware Root of Trust validation failed: {e}")
            return False
            
        except Exception as e:
            logger.critical(f"Unexpected error accessing TPM: {e}")
            return False
    
    def _acquire_from_env(self) -> bool:
        """
        Falls back to environment variable for device secret.
        
        WARNING: This should only be used in development/testing.
        Production deployments MUST use TPM.
        
        Returns:
            True if environment variable is set
        """
        self._device_secret = os.getenv("DEVICE_SECRET", "")
        
        if not self._device_secret:
            logger.error(
                "DEVICE_SECRET environment variable is required when TPM is unavailable"
            )
            return False
        
        logger.warning(
            "SECRET ACQUIRED FROM ENVIRONMENT - NOT TPM PROTECTED\n"
            "This mode is for DEVELOPMENT ONLY"
        )
        return True
    
    def _purge_secret(self) -> None:
        """
        Securely purge the device secret from memory.
        
        Note: Python's memory management may not guarantee immediate
        overwriting, but this signals the secret is no longer needed.
        """
        if self._device_secret:
            # Overwrite with zeros (best effort in Python)
            self._device_secret = "\x00" * len(self._device_secret)
            self._device_secret = None
            logger.debug("Device secret purged from memory")
    
    def _register_command_handlers(self) -> None:
        """Register handlers for backend commands."""
        
        async def handle_lock(params: dict) -> None:
            """Handle cabinet lock command."""
            logger.info(f"Executing LOCK command with params: {params}")
            # TODO: Integrate with physical lock HAL
            # await self.hal.lock_cabinet()
        
        async def handle_unlock(params: dict) -> None:
            """Handle cabinet unlock command."""
            logger.info(f"Executing UNLOCK command with params: {params}")
            # TODO: Integrate with physical lock HAL
            # await self.hal.unlock_cabinet()
        
        async def handle_sync_inventory(params: dict) -> None:
            """Handle inventory sync request."""
            logger.info("Executing SYNC_INVENTORY command")
            # TODO: Pull current inventory from HAL and sync
            # inventory_state = await self.hal.get_inventory_state()
            # await self.client.update_inventory_status(inventory_state)
        
        async def handle_update_config(params: dict) -> None:
            """Handle configuration update."""
            logger.info(f"Updating configuration: {params}")
            # TODO: Apply new configuration to HAL
        
        # Register handlers
        self.client.register_command_handler("lock", handle_lock)
        self.client.register_command_handler("unlock", handle_unlock)
        self.client.register_command_handler("sync_inventory", handle_sync_inventory)
        self.client.register_command_handler("update_config", handle_update_config)
    
    async def run(self) -> None:
        """
        Main execution loop for the edge controller.
        
        This loop handles:
        - Hardware state polling
        - Periodic inventory checks
        - System health monitoring
        """
        logger.info("Starting main control loop")
        
        while self._is_initialized and self.client and self.client._is_running:
            try:
                # Hardware interface logic goes here...
                # These would be replaced with actual HAL calls
                
                # Poll hardware sensors (example)
                # temperature = await self.hal.read_temperature()
                # door_status = await self.hal.get_door_status()
                
                # Send periodic telemetry if WebSocket is connected
                if self.client._ws_connection:
                    telemetry = {
                        "sensors": {
                            "temperature_c": 4.2,  # TODO: Read from HAL
                            "humidity_pct": 45.0,
                            "door_open": False,
                            "power_status": "AC"
                        },
                        "inventory_checksum": "abc123"  # TODO: Compute from actual inventory
                    }
                    await self.client.send_telemetry(telemetry)
                
                await asyncio.sleep(5)  # Main loop interval
                
            except asyncio.CancelledError:
                logger.info("Main loop cancelled")
                break
            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                await asyncio.sleep(1)
    
    async def shutdown(self) -> None:
        """Gracefully shutdown the edge controller."""
        logger.info("Initiating edge controller shutdown")
        
        self._is_initialized = False
        
        # Purge any remaining secrets
        self._purge_secret()
        
        if self.client:
            await self.client.close()
        
        logger.info("Edge controller shutdown complete")


# Global controller instance
_controller: Optional[EdgeController] = None


async def main() -> None:
    """
    Main entry point for the edge controller.
    
    Configuration via environment variables:
    - DEVICE_ID: Unique device identifier (default: CABINET_001)
    - BACKEND_URL: Backend API URL (default: http://localhost:8000)
    - USE_TPM: Set to "false" to disable TPM (default: "true")
    """
    # Configuration from environment
    device_id = os.getenv("DEVICE_ID", "CABINET_001")
    backend_url = os.getenv("BACKEND_URL", "http://localhost:8000")
    use_tpm = os.getenv("USE_TPM", "true").lower() != "false"
    
    logger.info(f"Starting Smart Cabinet Edge Controller")
    logger.info(f"Device ID: {device_id}")
    logger.info(f"Backend URL: {backend_url}")
    logger.info(f"TPM Mode: {'ENABLED' if use_tpm else 'DISABLED (development only)'}")
    
    # Create controller
    controller = EdgeController(
        device_id=device_id,
        backend_url=backend_url,
        use_tpm=use_tpm
    )
    
    global _controller
    _controller = controller
    
    # Setup signal handlers for graceful shutdown
    loop = asyncio.get_running_loop()
    
    def signal_handler() -> None:
        logger.info("Received shutdown signal")
        asyncio.create_task(shutdown_handler())
    
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, signal_handler)
        except NotImplementedError:
            # Windows doesn't support add_signal_handler
            pass
    
    try:
        # Initialize
        if not await controller.initialize():
            logger.error("Initialization failed")
            sys.exit(1)
        
        # Run main loop
        await controller.run()
        
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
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
