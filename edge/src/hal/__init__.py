"""
Hardware Abstraction Layer (HAL) for Smart Cabinet Edge Controller.

Provides platform-specific implementations for:
- TPM 2.0 cryptographic operations
- Physical hardware control (door locks, sensors)

Main Components:
- TpmKeyManager: Device credential sealing/unsealing
- MagneticLockController: Electromagnetic door lock control
- TMP102Sensor: I2C temperature sensor
- SpiRfidReader: MFRC522 RFID badge reader
- HardwareController: Unified hardware orchestration
"""

from .degraded_mode import (
    OPERATION,
    ComponentCategory,
    ComponentHealth,
    ComponentHealthStatus,
    DegradedModeController,
    Operation,
    OperationalMode,
)
from .gpio_controller import (
    HardwareNotAvailableError,
    MagneticLockController,
    MockDoorController,
)
from .hardware_controller import HardwareController, get_hardware_controller
from .interfaces import (
    IDoorController,
    IHumiditySensor,
    IRfidReader,
    IScaleSensor,
    ITemperatureSensor,
)
from .sensors import (
    DHT22Sensor,
    I2CError,
    MockRfidReader,
    MockTemperatureSensor,
    SensorError,
    SPIError,
    SpiRfidReader,
    TMP102Sensor,
)
from .tpm_manager import TpmError, TpmKeyManager

__all__ = [
    # Interfaces
    "IDoorController",
    "ITemperatureSensor",
    "IRfidReader",
    "IHumiditySensor",
    "IScaleSensor",
    # TPM
    "TpmKeyManager",
    "TpmError",
    # Door Control
    "MagneticLockController",
    "MockDoorController",
    "HardwareNotAvailableError",
    # Sensors
    "TMP102Sensor",
    "DHT22Sensor",
    "SpiRfidReader",
    "MockTemperatureSensor",
    "MockRfidReader",
    "SensorError",
    "I2CError",
    "SPIError",
    # Unified Controller
    "HardwareController",
    "get_hardware_controller",
    # Degraded Mode
    "DegradedModeController",
    "OperationalMode",
    "ComponentHealth",
    "ComponentHealthStatus",
    "ComponentCategory",
    "Operation",
    "OPERATION",
]
