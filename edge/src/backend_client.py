"""
Edge Controller Backend Client

Asynchronous client for bidirectional communication between the edge hardware controller
and the centralized Smart Cabinet backend.

Features:
- JWT authentication with device credentials
- REST operations (dispense events, inventory)
- Self-healing WebSocket telemetry loop with exponential backoff
- Local event queuing for fault tolerance
"""

import asyncio
import json
import logging
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

import httpx
import websockets
from pydantic import BaseModel
from websockets.exceptions import ConnectionClosedError

logger = logging.getLogger(__name__)


class TelemetryPayload(BaseModel):
    """Schema for device telemetry data."""
    type: str = "heartbeat"
    device_id: str
    status: str = "OPERATIONAL"
    door_locked: bool = True
    temperature_c: float = 4.0
    humidity_pct: float | None = None
    power_status: str = "AC"
    network_strength: int | None = None
    timestamp: str | None = None


class CommandPayload(BaseModel):
    """Schema for backend commands received via WebSocket."""
    action: str
    params: dict[str, Any] | None = None


class EdgeBackendClient:
    """
    Asynchronous client governing the interface between the edge hardware controller
    and the centralized reporting/inventory backend.
    
    Attributes:
        base_http_url: Base URL for REST API calls
        base_ws_url: Base URL for WebSocket connections
        device_id: Unique identifier for this edge device
        is_authenticated: Boolean flag indicating auth state
    """

    def __init__(
        self, 
        base_http_url: str, 
        base_ws_url: str, 
        device_id: str,
        local_queue_size: int = 1000
    ):
        self.base_http_url = base_http_url.rstrip("/")
        self.base_ws_url = base_ws_url.rstrip("/")
        self.device_id = device_id
        
        self.jwt_token: str | None = None
        self.is_authenticated: bool = False
        
        # HTTP client with connection pooling
        self._http_client = httpx.AsyncClient(
            base_url=self.base_http_url,
            timeout=httpx.Timeout(
                timeout=10.0,
                connect=5.0,
                pool=httpx.Limits(max_keepalive_connections=20, max_connections=100)
            )
        )
        
        # WebSocket connection state
        self._ws_connection: websockets.ClientConnection | None = None
        self._telemetry_task: asyncio.Task | None = None
        self._command_handlers: dict[str, Callable] = {}
        
        # Local event queue for offline resilience
        self._event_queue: asyncio.Queue = asyncio.Queue(maxsize=local_queue_size)
        self._queue_processor_task: asyncio.Task | None = None
        
        # Heartbeat configuration
        self._heartbeat_interval: int = 30  # seconds
        
        # Connection state
        self._is_running: bool = False
        self._retry_delay: float = 1.0
        self._max_retry_delay: float = 60.0

    @property
    def _auth_headers(self) -> dict[str, str]:
        """Construct authorization headers with JWT token."""
        if not self.jwt_token:
            raise ValueError(
                "Client is unauthenticated. Invoke authenticate() prior to transacting."
            )
        return {"Authorization": f"Bearer {self.jwt_token}"}

    async def authenticate(self, device_secret: str) -> bool:
        """
        Authenticates the edge device against the backend to acquire a JWT session token.
        
        In production, device_secret should be derived from a TPM module or
        hardware security module (HSM) for cryptographic binding.
        
        Args:
            device_secret: Device provisioning secret
            
        Returns:
            True if authentication succeeded, False otherwise
        """
        try:
            payload = {
                "device_id": self.device_id,
                "secret": device_secret
            }
            
            response = await self._http_client.post(
                "/api/v1/auth/device",
                json=payload,
                timeout=httpx.Timeout(10.0)
            )
            response.raise_for_status()
            
            data = response.json()
            self.jwt_token = data.get("access_token")
            self.is_authenticated = True
            
            logger.info(f"Device {self.device_id} successfully authenticated.")
            return True
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Authentication failed with status {e.response.status_code}: {e}")
            return False
        except httpx.RequestError as e:
            logger.error(f"Authentication request failed: {e}")
            return False

    async def post_dispense_event(self, event_payload: dict[str, Any]) -> dict[str, Any] | None:
        """
        Transmits a validated dispensing event to the central repository.
        
        If transmission fails, the event is queued locally for later retry,
        ensuring no dispense events are lost during network partitions.
        
        Args:
            event_payload: Dictionary containing dispense event data
            
        Returns:
            Server response dictionary, or None if failed
        """
        try:
            response = await self._http_client.post(
                "/api/v1/dispense-events/upload",
                json=event_payload,
                headers=self._auth_headers
            )
            response.raise_for_status()
            
            logger.debug(f"Dispense event {event_payload.get('id')} synchronized successfully.")
            return response.json()
            
        except httpx.HTTPError as e:
            logger.warning(f"Failed to synchronize dispense event: {e}")
            # Queue for retry when connection is restored
            await self._queue_event("dispense_event", event_payload)
            return None

    async def fetch_patient_authorization(
        self, 
        rfid_uid: str, 
        face_vector: list,
        timeout: float = 5.0
    ) -> dict[str, Any]:
        """
        Validates dual-factor credentials (RFID + Biometric) against the backend.
        
        Args:
            rfid_uid: RFID badge identifier
            face_vector: Biometric embedding vector
            timeout: Request timeout in seconds
            
        Returns:
            Authorization result dictionary
        """
        try:
            payload = {
                "rfid_uid": rfid_uid,
                "biometric_vector": face_vector
            }
            
            response = await self._http_client.post(
                "/api/v1/auth/verify-nurse",
                json=payload,
                headers=self._auth_headers,
                timeout=httpx.Timeout(timeout)
            )
            response.raise_for_status()
            
            return response.json()
            
        except httpx.TimeoutException:
            logger.warning(f"Authorization request timed out for RFID {rfid_uid}")
            return {"verified": False, "error": "timeout"}
        except httpx.HTTPError as e:
            logger.error(f"Authorization request failed: {e}")
            return {"verified": False, "error": str(e)}

    async def update_inventory_status(
        self,
        inventory_data: dict[str, Any]
    ) -> dict[str, Any] | None:
        """
        Pushes inventory state changes to the backend.

        The backend's update endpoint is mounted at PUT /api/v1/inventory/{id}
        with `inventory_id` as a path parameter (not a body field). We pop
        it from the input dict and pass the rest through to the body; any
        keys not declared on the backend's InventoryUpdate schema are
        silently ignored by Pydantic v2.

        Args:
            inventory_data: Current inventory levels and status

        Returns:
            Server acknowledgment or None on failure
        """
        inventory_id = inventory_data.get("inventory_id")
        if not inventory_id:
            logger.warning("update_inventory_status called without inventory_id")
            return None

        body = {k: v for k, v in inventory_data.items() if k != "inventory_id"}

        try:
            response = await self._http_client.put(
                f"/api/v1/inventory/{inventory_id}",
                json=body,
                headers=self._auth_headers
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPError as e:
            logger.warning(f"Failed to update inventory status: {e}")
            return None

    def register_command_handler(self, action: str, handler: Callable) -> None:
        """
        Registers a callback handler for specific backend commands.
        
        Args:
            action: Command action identifier (e.g., "lock", "unlock")
            handler: Async callable that receives command parameters
        """
        self._command_handlers[action] = handler
        logger.debug(f"Registered command handler for action: {action}")

    async def start(self) -> None:
        """
        Initializes all background tasks for the edge client.
        
        Call this method once after successful authentication.
        """
        if not self.is_authenticated:
            raise RuntimeError("Client must be authenticated before starting.")
        
        self._is_running = True
        
        # Start queue processor for offline event buffering
        self._queue_processor_task = asyncio.create_task(
            self._process_event_queue()
        )
        
        # Start telemetry WebSocket loop
        self._telemetry_task = asyncio.create_task(
            self.start_telemetry_loop()
        )
        
        logger.info(f"Edge client started for device {self.device_id}")

    async def start_telemetry_loop(self) -> None:
        """
        Initiates a resilient WebSocket connection for real-time hardware telemetry.
        
        Implements exponential backoff for connection recovery, starting at 1 second
        and exponentially increasing up to 60 seconds maximum delay.
        """
        ws_endpoint = f"{self.base_ws_url}/api/v1/ws/devices?device_id={self.device_id}"
        
        while self._is_running:
            try:
                logger.info(f"Establishing telemetry channel: {ws_endpoint}")
                
                async with websockets.connect(
                    ws_endpoint,
                    extra_headers=self._auth_headers,
                    ping_interval=15,
                    ping_timeout=10
                ) as ws:
                    self._ws_connection = ws
                    self._retry_delay = 1.0  # Reset backoff on successful connection
                    
                    logger.info(f"Telemetry channel established for device {self.device_id}")
                    
                    # Run heartbeat and command listener concurrently
                    await asyncio.gather(
                        self._heartbeat_emitter(ws),
                        self._command_listener(ws),
                        return_exceptions=True
                    )
                    
            except ConnectionClosedError as e:
                logger.warning(
                    f"WebSocket connection closed (code={e.code}, reason={e.reason}). "
                    f"Reconnecting in {self._retry_delay}s..."
                )
            except OSError as e:
                if e.errno == 10061:  # Connection refused on Windows
                    logger.warning(
                        f"Connection refused by backend. Retrying in {self._retry_delay}s..."
                    )
                else:
                    logger.warning(
                        f"Network error: {e}. Retrying in {self._retry_delay}s..."
                    )
            except asyncio.TimeoutError:
                logger.warning(
                    f"WebSocket connection timed out. Retrying in {self._retry_delay}s..."
                )
            except OSError as e:
                logger.warning(
                    f"Network error: {e}. Retrying in {self._retry_delay}s..."
                )
            except Exception as e:
                logger.critical(f"Unexpected error in telemetry loop: {e}")
                break
            
            if self._is_running:
                self._ws_connection = None
                await asyncio.sleep(self._retry_delay)
                # Exponential backoff with jitter
                self._retry_delay = min(self._retry_delay * 2, self._max_retry_delay)
                self._retry_delay += asyncio.get_event_loop().time() % 1  # Add jitter

    async def _heartbeat_emitter(self, ws: websockets.ClientConnection) -> None:
        """
        Periodically transmits hardware state telemetry to the backend.
        
        Heartbeat includes:
        - Door lock status
        - Cabinet temperature
        - Power status
        - Network signal strength
        
        Note: In production, these values should be read from the Hardware Abstraction Layer (HAL).
        """
        while True:
            try:
                payload = TelemetryPayload(
                    type="heartbeat",
                    device_id=self.device_id,
                    status="OPERATIONAL",
                    door_locked=True,  # TODO: Read from hardware HAL
                    temperature_c=4.2,  # TODO: Read from temperature sensor HAL
                    humidity_pct=45.0,  # TODO: Read from humidity sensor
                    power_status="AC",  # TODO: Read from power monitoring
                    network_strength=-45,  # TODO: Read from network interface
                    timestamp=datetime.now(timezone.utc).isoformat()
                )
                
                await ws.send(payload.model_dump_json())
                logger.debug(f"Heartbeat sent: temp={payload.temperature_c}C, door={payload.door_locked}")
                await asyncio.sleep(self._heartbeat_interval)
                
            except (ConnectionClosedError, Exception):
                logger.info("Heartbeat emitter: connection closed")
                break
            except Exception as e:
                logger.error(f"Heartbeat emitter error: {e}")
                break

    async def _command_listener(self, ws: websockets.ClientConnection) -> None:
        """
        Asynchronously ingests commands from the central backend.
        
        Supported commands:
        - lock: Remotely lock the cabinet
        - unlock: Remotely unlock the cabinet
        - sync_inventory: Request inventory state sync
        - update_config: Push configuration changes
        
        Commands are routed to registered handlers or logged if no handler exists.
        """
        async for message in ws:
            try:
                command = json.loads(message)
                action = command.get("action")
                params = command.get("params", {})
                
                logger.info(f"Received backend directive: {action} with params {params}")
                
                if action in self._command_handlers:
                    handler = self._command_handlers[action]
                    try:
                        if asyncio.iscoroutinefunction(handler):
                            await handler(params)
                        else:
                            handler(params)
                    except Exception as e:
                        logger.error(f"Command handler error for {action}: {e}")
                else:
                    logger.warning(f"No handler registered for command: {action}")
                    
            except json.JSONDecodeError:
                logger.error("Received malformed telemetry payload")

    async def _queue_event(self, event_type: str, event_data: dict[str, Any]) -> None:
        """
        Adds an event to the local queue for later retry.
        
        Args:
            event_type: Type identifier for the event
            event_data: Event payload
        """
        queue_item = {
            "type": event_type,
            "data": event_data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "attempts": 0
        }
        
        try:
            self._event_queue.put_nowait(queue_item)
            logger.debug(f"Event queued: {event_type}")
        except asyncio.QueueFull:
            logger.error("Event queue is full! Event dropped.")

    async def _process_event_queue(self) -> None:
        """
        Background task that processes queued events when connection is restored.
        
        Attempts to flush queued events every 30 seconds, or immediately
        when a successful heartbeat is detected.
        """
        while self._is_running:
            await asyncio.sleep(30)
            
            if not self.is_authenticated:
                continue
                
            events_to_process = []
            while not self._event_queue.empty():
                try:
                    events_to_process.append(self._event_queue.get_nowait())
                except asyncio.QueueEmpty:
                    break
            
            for event in events_to_process:
                try:
                    if event["type"] == "dispense_event":
                        await self.post_dispense_event(event["data"])
                    # Add other event types as needed
                except Exception as e:
                    logger.error(f"Failed to process queued event: {e}")
                    event["attempts"] += 1
                    if event["attempts"] < 3:
                        await self._queue_event(event["type"], event["data"])

    async def send_telemetry(self, telemetry_data: dict[str, Any]) -> bool:
        """
        Sends telemetry data through the WebSocket connection.
        
        Args:
            telemetry_data: Dictionary containing telemetry measurements
            
        Returns:
            True if sent successfully, False otherwise
        """
        if not self._ws_connection:
            logger.warning("Cannot send telemetry: WebSocket not connected")
            return False
            
        try:
            payload = {
                "type": "telemetry",
                "device_id": self.device_id,
                "data": telemetry_data,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            await self._ws_connection.send(json.dumps(payload))
            return True
        except Exception as e:
            logger.error(f"Failed to send telemetry: {e}")
            return False

    async def close(self) -> None:
        """
        Gracefully terminates all asynchronous sessions and background tasks.
        
        This method should be called during application shutdown.
        """
        logger.info(f"Shutting down edge client for device {self.device_id}")
        
        self._is_running = False
        
        # Cancel background tasks
        if self._telemetry_task:
            self._telemetry_task.cancel()
            try:
                await self._telemetry_task
            except asyncio.CancelledError:
                pass
        
        if self._queue_processor_task:
            self._queue_processor_task.cancel()
            try:
                await self._queue_processor_task
            except asyncio.CancelledError:
                pass
        
        # Close WebSocket if still open
        if self._ws_connection:
            try:
                await self._ws_connection.close()
            except Exception:
                pass
        
        # Close HTTP client
        await self._http_client.aclose()
        
        logger.info("Edge client shutdown complete")

    def __repr__(self) -> str:
        return (
            f"EdgeBackendClient(device_id={self.device_id}, "
            f"authenticated={self.is_authenticated}, "
            f"ws_connected={self._ws_connection is not None})"
        )
