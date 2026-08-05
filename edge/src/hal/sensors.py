"""
Environmental and RFID Sensors

Implements interfaces for:
- TMP102: I2C temperature sensor
- MFRC522: SPI RFID/NFC reader

Hardware Configuration:

TMP102 Temperature Sensor (I2C):
    ┌─────────────────┐
    │   Raspberry Pi  │
    │                 │
    │  SDA (GPIO 2) ──┼──► TMP102 SDA
    │  SCL (GPIO 3) ──┼──► TMP102 SCL
    │  3.3V ──────────┼──► TMP102 VCC
    │  GND ───────────┼──► TMP102 GND
    └─────────────────┘

MFRC522 RFID Reader (SPI):
    ┌─────────────────┐
    │   Raspberry Pi  │
    │                 │
    │  GPIO 8 (CE0) ──┼──► MFRC522 SDA
    │  GPIO 9 (MISO) ─┼──► MFRC522 MISO
    │  GPIO 10(MOSI) ─┼──► MFRC522 MOSI
    │  GPIO 11(SCLK) ─┼──► MFRC522 SCK
    │  GPIO 25 ───────┼──► MFRC522 RST
    │  3.3V ──────────┼──► MFRC522 3.3V
    │  GND ───────────┼──► MFRC522 GND
    └─────────────────┘
"""

import logging
import time

from .interfaces import IRfidReader, ITemperatureSensor

logger = logging.getLogger(__name__)


class SensorError(Exception):
    """Base exception for sensor operations."""


class I2CError(SensorError):
    """Raised when I2C communication fails."""


class SPIError(SensorError):
    """Raised when SPI communication fails."""


class TMP102Sensor(ITemperatureSensor):
    """
    Interacts with a TMP102 I2C digital temperature sensor.
    
    The TMP102 is a 12-bit digital temperature sensor with:
    - I2C interface (configurable address 0x48-0x4B)
    - ±0.5°C accuracy over temperature range
    - Low power consumption (10µA typical)
    
    Attributes:
        bus_number: I2C bus number (default: 1 for Raspberry Pi)
        address: I2C device address (default: 0x48)
    """
    
    def __init__(self, bus_number: int = 1, address: int = 0x48):
        self.bus_number = bus_number
        self.address = address
        self._bus = None
        self._last_reading: float | None = None
        self._error_count = 0
        
    def read_celsius(self) -> float:
        """
        Read the current temperature in Celsius.
        
        Returns:
            Temperature in degrees Celsius.
            
        Raises:
            I2CError: If the sensor read fails.
        """
        try:
            from smbus2 import SMBus
            
            with SMBus(self.bus_number) as bus:
                # Read 2 bytes from the temperature register (0x00)
                data = bus.read_i2c_block_data(self.address, 0x00, 2)
            
            # Convert the 12-bit data to Celsius
            # TMP102 returns 12-bit value in first register, upper 4 bits of second
            temp_raw = ((data[0] << 4) | (data[1] >> 4))
            
            # Handle negative temperatures (two's complement)
            if temp_raw > 0x7FF:
                temp_raw -= 0x1000
                
            temperature = temp_raw * 0.0625
            self._last_reading = temperature
            self._error_count = 0
            
            logger.debug(f"TMP102 reading: {temperature:.2f}°C")
            return temperature
            
        except ImportError:
            raise I2CError("smbus2 not installed. Install with: pip install smbus2")
        except FileNotFoundError:
            raise I2CError(f"I2C bus {self.bus_number} not found")
        except PermissionError:
            raise I2CError(f"Permission denied accessing I2C bus {self.bus_number}")
        except Exception as e:
            self._error_count += 1
            logger.error(f"I2C read failure on TMP102: {e}")
            raise I2CError(f"Temperature sensor read failed: {e}")
    
    def is_operational(self) -> bool:
        """
        Check if the sensor is functioning correctly.
        
        Returns:
            True if the sensor responds to health checks.
        """
        try:
            # Try reading configuration register
            from smbus2 import SMBus
            
            with SMBus(self.bus_number) as bus:
                config = bus.read_word_data(self.address, 0x01)
                # Check that we got a valid response (not all zeros or all ones)
                return 0 < config < 0xFFFF
        except Exception:
            return False
    
    @property
    def last_reading(self) -> float | None:
        """Get the last successful temperature reading."""
        return self._last_reading
    
    @property
    def error_count(self) -> int:
        """Get the number of consecutive read errors."""
        return self._error_count


class DHT22Sensor(ITemperatureSensor):
    """
    Interacts with a DHT22 (AM2302) temperature and humidity sensor.
    
    The DHT22 provides:
    - Temperature: -40°C to 80°C ±0.5°C
    - Humidity: 0-100% RH ±2%
    - Single-wire digital interface
    
    Note: This implementation uses the Adafruit DHT library.
    """
    
    def __init__(self, pin: int = 4):
        self.pin = pin
        self._last_reading: float | None = None
        self._error_count = 0
        
    def read_celsius(self) -> float:
        """
        Read the current temperature in Celsius.
        
        Returns:
            Temperature in degrees Celsius.
        """
        try:
            import Adafruit_DHT
            
            humidity, temperature = Adafruit_DHT.read_retry(
                Adafruit_DHT.DHT22,
                self.pin
            )
            
            if temperature is None:
                self._error_count += 1
                raise SensorError("DHT22 returned no data")
                
            self._last_reading = temperature
            self._error_count = 0
            return temperature
            
        except ImportError:
            raise SensorError("Adafruit_DHT not installed")
        except Exception as e:
            self._error_count += 1
            raise SensorError(f"DHT22 read failed: {e}")
    
    def is_operational(self) -> bool:
        """Check if the sensor is functioning."""
        return self._error_count < 3
    
    @property
    def read_humidity(self) -> float:
        """Read humidity from DHT22."""
        import Adafruit_DHT
        humidity, _ = Adafruit_DHT.read_retry(Adafruit_DHT.DHT22, self.pin)
        return humidity or 0.0


class SpiRfidReader(IRfidReader):
    """
    Interacts with an MFRC522 RFID module over the SPI bus.
    
    The MFRC522 supports:
    - MIFARE Classic (1K, 4K)
    - MIFARE Ultralight
    - ISO/IEC 14443A
    - SPI interface up to 10 Mbps
    
    Attributes:
        spidev_path: Path to SPI device (default: /dev/spidev0.0)
        reset_pin: BCM GPIO pin for RST (default: 25)
    """
    
    def __init__(self, spidev_path: str = "/dev/spidev0.0", reset_pin: int = 25):
        self.spidev_path = spidev_path
        self.reset_pin = reset_pin
        self._reader = None
        self._scanning = False
        self._initialize_reader()
    
    def _initialize_reader(self) -> None:
        """Initialize the MFRC522 reader."""
        try:
            from mfrc522 import SimpleMFRC522
            self._reader = SimpleMFRC522()
            logger.info("MFRC522 RFID reader initialized")
        except ImportError:
            raise SensorError("mfrc522 not installed. Install with: pip install mfrc522")
        except Exception as e:
            raise SPIError(f"Failed to initialize MFRC522: {e}")
    
    def scan_uid(self, timeout: int = 5) -> str | None:
        """
        Scan for an RFID badge within the specified timeout.
        
        Args:
            timeout: Maximum seconds to wait for a badge.
            
        Returns:
            The UID of the detected badge as a string,
            or None if no badge was detected.
        """
        if self._reader is None:
            logger.warning("RFID reader not initialized")
            return None
            
        self._scanning = True
        start_time = time.time()
        logger.debug(f"Hardware HAL: Polling RFID for {timeout} seconds...")
        
        try:
            while self._scanning and (time.time() - start_time) < timeout:
                # read_id_no_block returns None if no tag is present
                uid = self._reader.read_id_no_block()
                
                if uid:
                    uid_str = str(uid)
                    logger.info(f"Hardware HAL: RFID tag detected [{uid_str}]")
                    return uid_str
                    
                time.sleep(0.1)
                
            logger.debug("RFID scan timeout - no tag detected")
            return None
            
        except Exception as e:
            logger.error(f"RFID scan error: {e}")
            return None
    
    def cancel_scan(self) -> None:
        """Cancel any pending scan operation."""
        self._scanning = False
        logger.debug("RFID scan cancelled")
    
    def read_block(self, block_num: int = 4) -> bytes | None:
        """
        Read a data block from the currently detected tag.
        
        Args:
            block_num: Block number to read (0-63 for 1K, 0-255 for 4K)
            
        Returns:
            16 bytes of block data, or None if read fails.
        """
        if self._reader is None:
            return None
            
        try:
            _, text = self._reader.read_block(block_num)
            return text.encode() if text else None
        except Exception as e:
            logger.error(f"RFID block read error: {e}")
            return None
    
    def close(self) -> None:
        """Release RFID reader resources."""
        self._scanning = False
        self._reader = None


class MockTemperatureSensor(ITemperatureSensor):
    """
    Mock temperature sensor for testing without hardware.
    
    Returns simulated temperature values with configurable
    variance for realistic testing.
    """
    
    def __init__(self, base_temp: float = 4.0):
        self._base_temp = base_temp
        self._read_count = 0
        self._last_reading: float | None = None
        
    def read_celsius(self) -> float:
        """Return a simulated temperature."""
        import random
        self._read_count += 1
        # Add small random variance
        variance = random.uniform(-0.5, 0.5)
        reading = round(self._base_temp + variance, 2)
        self._last_reading = reading
        return reading
    
    def is_operational(self) -> bool:
        """Always returns True for mock."""
        return True
    
    @property
    def last_reading(self) -> float | None:
        """Return the most recent simulated reading (mirrors TMP102Sensor)."""
        return self._last_reading
    
    @property
    def read_count(self) -> int:
        return self._read_count


class MockRfidReader(IRfidReader):
    """
    Mock RFID reader for testing without hardware.
    
    Returns pre-configured UIDs or reads from a queue
    for deterministic test scenarios.
    """
    
    def __init__(self, mock_uids: list[str] | None = None):
        self._mock_uids = mock_uids or []
        self._uid_queue: list[str] = []
        self._scan_count = 0
        
    def scan_uid(self, timeout: int = 5) -> str | None:
        """Return next UID from queue or mock list."""
        self._scan_count += 1
        
        if self._uid_queue:
            return self._uid_queue.pop(0)
        elif self._mock_uids:
            # Rotate through mock UIDs
            return self._mock_uids[self._scan_count % len(self._mock_uids)]
        else:
            return None
    
    def cancel_scan(self) -> None:
        """No-op for mock."""
    
    def queue_uid(self, uid: str) -> None:
        """Add a UID to the scan queue for next scan."""
        self._uid_queue.append(uid)
    
    @property
    def scan_count(self) -> int:
        return self._scan_count
