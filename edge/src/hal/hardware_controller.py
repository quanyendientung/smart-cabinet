"""
Hardware Controller - Unified HAL Interface

Orchestrates all hardware components into a single controller
for the edge application. Provides fallback to mock implementations
when real hardware is unavailable.

Usage:
    from hal import HardwareController
    
    async with HardwareController() as hw:
        # Read temperature
        temp = hw.read_temperature()
        
        # Unlock door for authorized user
        if authorized:
            hw.unlock_door()
        
        # Wait for RFID scan
        uid = hw.scan_rfid(timeout=10)
"""

import logging
from contextlib import contextmanager
from typing import Optional

from .interfaces import (
    IDoorController,
    ITemperatureSensor,
    IRfidReader,
)
from .gpio_controller import MagneticLockController, MockDoorController, HardwareNotAvailableError
from .sensors import (
    TMP102Sensor,
    SpiRfidReader,
    MockTemperatureSensor,
    MockRfidReader,
    SensorError,
)

logger = logging.getLogger(__name__)


class HardwareController:
    """
    Unified hardware controller for Smart Cabinet edge device.
    
    Manages lifecycle of all hardware components and provides
    a simplified interface for the application layer.
    
    Automatically falls back to mock implementations when
    real hardware is not available (development/testing).
    """
    
    def __init__(
        self,
        use_real_hardware: bool = True,
        # Door lock config
        relay_pin: int = 17,
        door_sensor_pin: int = 27,
        buzzer_pin: Optional[int] = None,
        # Temperature sensor config
        temp_bus: int = 1,
        temp_address: int = 0x48,
        # RFID config
        rfid_spi_path: str = "/dev/spidev0.0",
        rfid_reset_pin: int = 25,
    ):
        self.use_real_hardware = use_real_hardware
        
        # Configuration
        self.relay_pin = relay_pin
        self.door_sensor_pin = door_sensor_pin
        self.buzzer_pin = buzzer_pin
        self.temp_bus = temp_bus
        self.temp_address = temp_address
        self.rfid_spi_path = rfid_spi_path
        self.rfid_reset_pin = rfid_reset_pin
        
        # Hardware instances
        self._door: Optional[IDoorController] = None
        self._temp_sensor: Optional[ITemperatureSensor] = None
        self._rfid_reader: Optional[IRfidReader] = None
        
        self._initialized = False
    
    def initialize(self) -> bool:
        """
        Initialize all hardware components.
        
        Returns:
            True if initialization succeeded, False otherwise.
        """
        if self._initialized:
            logger.warning("Hardware already initialized")
            return True
            
        logger.info("Initializing hardware components...")
        
        success = True
        
        # Initialize door lock
        if not self._init_door():
            success = False
            
        # Initialize temperature sensor
        if not self._init_temperature():
            success = False
            
        # Initialize RFID reader
        if not self._init_rfid():
            success = False
        
        self._initialized = success
        return success
    
    def _init_door(self) -> bool:
        """Initialize door lock controller."""
        try:
            if self.use_real_hardware:
                self._door = MagneticLockController(
                    relay_pin=self.relay_pin,
                    sensor_pin=self.door_sensor_pin,
                    buzzer_pin=self.buzzer_pin,
                )
                logger.info("Door lock initialized (real hardware)")
            else:
                self._door = MockDoorController()
                logger.info("Door lock initialized (mock)")
            return True
            
        except HardwareNotAvailableError as e:
            logger.warning(f"Door hardware unavailable: {e}")
            self._door = MockDoorController()
            logger.info("Door lock initialized (fallback to mock)")
            return True  # Not a failure, just fallback
        except Exception as e:
            logger.error(f"Failed to initialize door: {e}")
            return False
    
    def _init_temperature(self) -> bool:
        """Initialize temperature sensor."""
        try:
            if self.use_real_hardware:
                self._temp_sensor = TMP102Sensor(
                    bus_number=self.temp_bus,
                    address=self.temp_address,
                )
                # Verify sensor is working
                _ = self._temp_sensor.read_celsius()
                logger.info("Temperature sensor initialized (real hardware)")
            else:
                self._temp_sensor = MockTemperatureSensor()
                logger.info("Temperature sensor initialized (mock)")
            return True
            
        except SensorError as e:
            logger.warning(f"Temperature hardware unavailable: {e}")
            self._temp_sensor = MockTemperatureSensor()
            logger.info("Temperature sensor initialized (fallback to mock)")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize temperature sensor: {e}")
            return False
    
    def _init_rfid(self) -> bool:
        """Initialize RFID reader."""
        try:
            if self.use_real_hardware:
                self._rfid_reader = SpiRfidReader(
                    spidev_path=self.rfid_spi_path,
                    reset_pin=self.rfid_reset_pin,
                )
                logger.info("RFID reader initialized (real hardware)")
            else:
                self._rfid_reader = MockRfidReader()
                logger.info("RFID reader initialized (mock)")
            return True
            
        except SensorError as e:
            logger.warning(f"RFID hardware unavailable: {e}")
            self._rfid_reader = MockRfidReader()
            logger.info("RFID reader initialized (fallback to mock)")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize RFID reader: {e}")
            return False
    
    # Door Control
    
    def unlock_door(self) -> None:
        """Unlock the cabinet door."""
        if self._door is None:
            raise RuntimeError("Door not initialized")
        self._door.unlock()
    
    def lock_door(self) -> None:
        """Lock the cabinet door."""
        if self._door is None:
            raise RuntimeError("Door not initialized")
        self._door.lock()
    
    def is_door_closed(self) -> bool:
        """Check if door is closed."""
        if self._door is None:
            raise RuntimeError("Door not initialized")
        return self._door.is_closed()
    
    def is_door_locked(self) -> bool:
        """Check if door is locked."""
        if self._door is None:
            raise RuntimeError("Door not initialized")
        return self._door.is_locked()
    
    # Temperature Reading
    
    def read_temperature(self) -> float:
        """Read current temperature in Celsius."""
        if self._temp_sensor is None:
            raise RuntimeError("Temperature sensor not initialized")
        return self._temp_sensor.read_celsius()
    
    def is_temp_sensor_operational(self) -> bool:
        """Check if temperature sensor is working."""
        if self._temp_sensor is None:
            return False
        return self._temp_sensor.is_operational()
    
    # RFID Scanning
    
    def scan_rfid(self, timeout: int = 5) -> Optional[str]:
        """
        Scan for RFID badge.
        
        Args:
            timeout: Seconds to wait for a badge.
            
        Returns:
            Badge UID or None if timeout.
        """
        if self._rfid_reader is None:
            raise RuntimeError("RFID reader not initialized")
        return self._rfid_reader.scan_uid(timeout=timeout)
    
    def cancel_rfid_scan(self) -> None:
        """Cancel any pending RFID scan."""
        if self._rfid_reader:
            self._rfid_reader.cancel_scan()
    
    # Sensor Status
    
    def get_hardware_status(self) -> dict:
        """
        Get status of all hardware components.
        
        Returns:
            Dictionary with component status.
        """
        return {
            "door": {
                "initialized": self._door is not None,
                "closed": self._door.is_closed() if self._door else None,
                "locked": self._door.is_locked() if self._door else None,
                "real_hardware": isinstance(self._door, MagneticLockController),
            },
            "temperature": {
                "initialized": self._temp_sensor is not None,
                "operational": self._temp_sensor.is_operational() if self._temp_sensor else None,
                "value": self._temp_sensor.last_reading if self._temp_sensor else None,
                "real_hardware": isinstance(self._temp_sensor, TMP102Sensor),
            },
            "rfid": {
                "initialized": self._rfid_reader is not None,
                "real_hardware": isinstance(self._rfid_reader, SpiRfidReader),
            },
        }
    
    def close(self) -> None:
        """Release all hardware resources."""
        logger.info("Releasing hardware resources")
        
        if self._door and hasattr(self._door, 'close'):
            self._door.close()
            self._door = None
            
        if self._rfid_reader and hasattr(self._rfid_reader, 'close'):
            self._rfid_reader.close()
            self._rfid_reader = None
        
        self._initialized = False
    
    def __enter__(self) -> "HardwareController":
        """Context manager entry."""
        self.initialize()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        self.close()


@contextmanager
def get_hardware_controller(use_real_hardware: bool = True):
    """
    Context manager for HardwareController.
    
    Usage:
        with get_hardware_controller() as hw:
            temp = hw.read_temperature()
    """
    controller = HardwareController(use_real_hardware=use_real_hardware)
    try:
        controller.initialize()
        yield controller
    finally:
        controller.close()
