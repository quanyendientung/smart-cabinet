"""
Hardware Abstraction Layer (HAL) Interfaces

Abstract base classes defining the contract for physical hardware components.
These interfaces enable:
- Mock testing in CI/CD pipelines
- Hardware substitution without code changes
- Clear separation between business logic and physical I/O

Interface Contracts:
- IDoorController: Electromagnetic lock and door state sensing
- ITemperatureSensor: Environmental temperature monitoring
- IRfidReader: NFC/RFID badge authentication
"""

from abc import ABC, abstractmethod
from typing import Optional


class IDoorController(ABC):
    """
    Controls physical door access mechanisms.
    
    Implementations manage electromagnetic locks, solenoid bolts,
    or motor-driven locking mechanisms.
    """
    
    @abstractmethod
    def unlock(self) -> None:
        """Disengage the locking mechanism to allow door opening."""
        pass
    
    @abstractmethod
    def lock(self) -> None:
        """Engage the locking mechanism to prevent door opening."""
        pass
    
    @abstractmethod
    def is_closed(self) -> bool:
        """
        Query the current door state.
        
        Returns:
            True if the door is closed (magnet aligned with sensor),
            False if the door is open.
        """
        pass


class ITemperatureSensor(ABC):
    """
    Reads temperature data from environmental sensors.
    
    Supports various temperature sensor types including:
    - TMP102 (I2C)
    - DHT22 (1-Wire)
    - DS18B20 (1-Wire)
    """
    
    @abstractmethod
    def read_celsius(self) -> float:
        """
        Read the current temperature in Celsius.
        
        Returns:
            Temperature in degrees Celsius.
            
        Raises:
            SensorError: If the sensor read fails.
        """
        pass
    
    @abstractmethod
    def is_operational(self) -> bool:
        """
        Check if the sensor is functioning correctly.
        
        Returns:
            True if the sensor responds to health checks.
        """
        pass


class IRfidReader(ABC):
    """
    Reads NFC/RFID badges for staff authentication.
    
    Supports common healthcare badge standards:
    - MIFARE Classic/Ultralight
    - ISO 14443A
    - ISO 15693
    """
    
    @abstractmethod
    def scan_uid(self, timeout: int = 5) -> Optional[str]:
        """
        Scan for an RFID badge within the specified timeout.
        
        Args:
            timeout: Maximum seconds to wait for a badge.
            
        Returns:
            The UID of the detected badge as a hex string,
            or None if no badge was detected.
        """
        pass
    
    @abstractmethod
    def cancel_scan(self) -> None:
        """Cancel any pending scan operation."""
        pass


class IHumiditySensor(ABC):
    """
    Reads relative humidity from environmental sensors.
    """
    
    @abstractmethod
    def read_humidity_percent(self) -> float:
        """
        Read the current relative humidity.
        
        Returns:
            Humidity as a percentage (0-100).
        """
        pass


class IScaleSensor(ABC):
    """
    Reads weight data from load cells.
    
    Used for inventory tracking when items are
    added or removed from the cabinet.
    """
    
    @abstractmethod
    def read_weight_grams(self) -> float:
        """
        Read the current weight.
        
        Returns:
            Weight in grams.
        """
        pass
    
    @abstractmethod
    def calibrate(self, known_weight_grams: float) -> None:
        """
        Calibrate the scale with a known weight.
        
        Args:
            known_weight_grams: Reference weight for calibration.
        """
        pass
