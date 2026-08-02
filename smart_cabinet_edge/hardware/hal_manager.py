"""
HAL Manager

Manages all hardware devices and provides a unified interface.
"""

from typing import Optional, Type
import logging

from hardware.interfaces import (
    ICamera,
    IRFIDReader,
    IRelayController,
    IBuzzer,
    IEmergencyHandler,
    DeviceStatus,
)


logger = logging.getLogger(__name__)


class HALManager:
    """
    Hardware Abstraction Layer Manager.
    
    Manages lifecycle and access to all hardware devices.
    Provides factory methods for creating adapters.
    """
    
    def __init__(self, mock_mode: bool = False):
        """
        Initialize the HAL manager.
        
        Args:
            mock_mode: If True, use mock devices
        """
        self._mock_mode = mock_mode
        self._camera: Optional[ICamera] = None
        self._rfid: Optional[IRFIDReader] = None
        self._relay: Optional[IRelayController] = None
        self._buzzer: Optional[IBuzzer] = None
        self._emergency: Optional[IEmergencyHandler] = None
        self._initialized = False
    
    @property
    def mock_mode(self) -> bool:
        """Check if running in mock mode."""
        return self._mock_mode
    
    def initialize(self) -> bool:
        """
        Initialize all hardware devices.
        
        Returns:
            True if all devices initialized successfully
        """
        if self._initialized:
            logger.warning("HAL already initialized")
            return True
        
        logger.info("Initializing HAL...")
        
        try:
            # Initialize camera
            self._camera = self._create_camera()
            if not self._camera.open():
                logger.error("Failed to initialize camera")
                return False
            
            # Initialize RFID
            self._rfid = self._create_rfid()
            if not self._rfid.connect():
                logger.error("Failed to initialize RFID")
                return False
            
            # Initialize relay
            self._relay = self._create_relay()
            if not self._relay.initialize():
                logger.error("Failed to initialize relay")
                return False
            
            # Initialize buzzer
            self._buzzer = self._create_buzzer()
            if not self._buzzer.initialize():
                logger.error("Failed to initialize buzzer")
                # Buzzer failure is not critical
                
            # Initialize emergency handler
            self._emergency = self._create_emergency()
            if not self._emergency.initialize():
                logger.error("Failed to initialize emergency handler")
                return False
            
            self._initialized = True
            logger.info("HAL initialized successfully")
            return True
            
        except Exception as e:
            logger.exception(f"HAL initialization failed: {e}")
            self.shutdown()
            return False
    
    def shutdown(self) -> None:
        """Shutdown all hardware devices."""
        logger.info("Shutting down HAL...")
        
        if self._camera:
            self._camera.close()
            self._camera = None
        
        if self._rfid:
            self._rfid.disconnect()
            self._rfid = None
        
        if self._relay:
            self._relay.lock_all()
            self._relay.shutdown()
            self._relay = None
        
        if self._buzzer:
            self._buzzer.stop()
            self._buzzer = None
        
        if self._emergency:
            self._emergency = None
        
        self._initialized = False
        logger.info("HAL shutdown complete")
    
    def _create_camera(self) -> ICamera:
        """Create the appropriate camera adapter."""
        if self._mock_mode:
            from hardware.camera.mock_camera import MockCamera
            logger.info("Using MockCamera")
            return MockCamera()
        
        import platform
        if platform.system() == "Linux":
            from hardware.camera.opencv_camera import OpenCVCamera
            logger.info("Using OpenCVCamera (Linux)")
            return OpenCVCamera()
        elif platform.system() == "Windows":
            from hardware.camera.opencv_camera import OpenCVCamera
            logger.info("Using OpenCVCamera (Windows)")
            return OpenCVCamera()
        else:
            from hardware.camera.mock_camera import MockCamera
            logger.warning("Unknown platform, using MockCamera")
            return MockCamera()
    
    def _create_rfid(self) -> IRFIDReader:
        """Create the appropriate RFID reader adapter."""
        if self._mock_mode:
            from hardware.rfid.mock_rfid import MockRFID
            logger.info("Using MockRFID")
            return MockRFID()
        
        # Try USB HID first
        try:
            from hardware.rfid.usb_rfid_adapter import USBRFIDAdapter
            return USBRFIDAdapter()
        except ImportError:
            pass
        
        # Fall back to mock
        from hardware.rfid.mock_rfid import MockRFID
        logger.warning("USB RFID not available, using MockRFID")
        return MockRFID()
    
    def _create_relay(self) -> IRelayController:
        """Create the appropriate relay controller adapter."""
        if self._mock_mode:
            from hardware.relay.mock_relay import MockRelay
            logger.info("Using MockRelay")
            return MockRelay()
        
        import platform
        if platform.system() == "Linux":
            try:
                from hardware.relay.linux_gpio_relay import LinuxGPIORelay
                logger.info("Using LinuxGPIORelay")
                return LinuxGPIORelay()
            except ImportError:
                pass
        
        # Windows relay (using USB or serial)
        try:
            from hardware.relay.windows_relay_adapter import WindowsRelayAdapter
            logger.info("Using WindowsRelayAdapter")
            return WindowsRelayAdapter()
        except ImportError:
            pass
        
        from hardware.relay.mock_relay import MockRelay
        logger.warning("No relay available, using MockRelay")
        return MockRelay()
    
    def _create_buzzer(self) -> IBuzzer:
        """Create the appropriate buzzer adapter."""
        if self._mock_mode:
            from hardware.buzzer.mock_buzzer import MockBuzzer
            return MockBuzzer()
        
        import platform
        if platform.system() == "Linux":
            try:
                from hardware.buzzer.linux_buzzer import LinuxBuzzer
                return LinuxBuzzer()
            except ImportError:
                pass
        
        from hardware.buzzer.mock_buzzer import MockBuzzer
        return MockBuzzer()
    
    def _create_emergency(self) -> IEmergencyHandler:
        """Create the emergency handler."""
        if self._mock_mode:
            from hardware.emergency.mock_emergency import MockEmergencyHandler
            return MockEmergencyHandler()
        
        from hardware.emergency.emergency_handler import EmergencyHandler
        return EmergencyHandler(self._relay)
    
    @property
    def camera(self) -> Optional[ICamera]:
        """Get the camera interface."""
        return self._camera
    
    @property
    def rfid(self) -> Optional[IRFIDReader]:
        """Get the RFID reader interface."""
        return self._rfid
    
    @property
    def relay(self) -> Optional[IRelayController]:
        """Get the relay controller interface."""
        return self._relay
    
    @property
    def buzzer(self) -> Optional[IBuzzer]:
        """Get the buzzer interface."""
        return self._buzzer
    
    @property
    def emergency(self) -> Optional[IEmergencyHandler]:
        """Get the emergency handler interface."""
        return self._emergency
    
    def health_check(self) -> dict:
        """
        Perform health check on all devices.
        
        Returns:
            Dictionary with health status of each device
        """
        return {
            "camera": self._camera.get_status().value if self._camera else "not_initialized",
            "rfid": self._rfid.get_status().value if self._rfid else "not_initialized",
            "relay": "ok" if self._relay else "not_initialized",
            "buzzer": self._buzzer.get_status().value if self._buzzer else "not_initialized",
            "emergency": self._emergency.get_status().value if self._emergency else "not_initialized",
        }
    
    def unlock_bin(self, channel: int, duration: float = 3.0) -> bool:
        """
        Unlock a medication bin relay.
        
        Args:
            channel: Relay channel
            duration: Unlock duration in seconds
            
        Returns:
            True if successful
        """
        if not self._relay:
            logger.error("Relay controller not available")
            return False
        
        # Play unlock sound
        if self._buzzer:
            self._buzzer.beep(100)
        
        return self._relay.unlock(channel, duration)
    
    def lock_bin(self, channel: int) -> bool:
        """
        Lock a medication bin relay.
        
        Args:
            channel: Relay channel
            
        Returns:
            True if successful
        """
        if not self._relay:
            logger.error("Relay controller not available")
            return False
        
        return self._relay.lock(channel)
