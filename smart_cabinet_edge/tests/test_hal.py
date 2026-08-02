"""
HAL Tests
"""

import pytest
import numpy as np


class TestMockCamera:
    """Tests for mock camera."""
    
    def test_camera_open_close(self):
        """Test camera open/close."""
        from hardware.camera.mock_camera import MockCamera
        
        camera = MockCamera()
        
        assert camera.open() == True
        assert camera.is_open() == True
        
        camera.close()
        assert camera.is_open() == False
    
    def test_camera_read_frame(self):
        """Test reading frames."""
        from hardware.camera.mock_camera import MockCamera
        
        camera = MockCamera()
        camera.open()
        
        frame = camera.read_frame()
        
        assert frame is not None
        assert isinstance(frame, np.ndarray)
        assert frame.shape[2] == 3  # RGB


class TestMockRFID:
    """Tests for mock RFID."""
    
    def test_rfid_connect(self):
        """Test RFID connection."""
        from hardware.rfid.mock_rfid import MockRFID
        
        rfid = MockRFID()
        
        assert rfid.connect() == True
        assert rfid.is_connected() == True
    
    def test_rfid_simulate_card(self):
        """Test simulating card read."""
        from hardware.rfid.mock_rfid import MockRFID
        
        rfid = MockRFID()
        rfid.connect()
        
        rfid.simulate_card_read("TEST123")
        
        uid = rfid.read_uid()
        assert uid == "TEST123"


class TestMockRelay:
    """Tests for mock relay."""
    
    def test_relay_initialize(self):
        """Test relay initialization."""
        from hardware.relay.mock_relay import MockRelay
        
        relay = MockRelay(num_channels=8)
        
        assert relay.initialize() == True
        assert relay.get_num_channels() == 8
    
    def test_relay_unlock(self):
        """Test relay unlock."""
        from hardware.relay.mock_relay import MockRelay
        from hardware.interfaces import RelayStatus
        
        relay = MockRelay(num_channels=8)
        relay.initialize()
        
        assert relay.unlock(0, 1.0) == True
        assert relay.get_status(0) == RelayStatus.UNLOCKED
    
    def test_relay_lock_all(self):
        """Test locking all relays."""
        from hardware.relay.mock_relay import MockRelay
        from hardware.interfaces import RelayStatus
        
        relay = MockRelay(num_channels=8)
        relay.initialize()
        
        relay.unlock(0, 10)
        relay.lock_all()
        
        assert relay.get_status(0) == RelayStatus.LOCKED


class TestHALManager:
    """Tests for HAL Manager."""
    
    def test_hal_manager_mock_mode(self):
        """Test HAL manager in mock mode."""
        from hardware.hal_manager import HALManager
        
        hal = HALManager(mock_mode=True)
        
        assert hal.mock_mode == True
        
        result = hal.initialize()
        assert result == True
        
        # Check components exist
        assert hal.camera is not None
        assert hal.rfid is not None
        assert hal.relay is not None
        
        hal.shutdown()
    
    def test_hal_health_check(self):
        """Test health check."""
        from hardware.hal_manager import HALManager
        
        hal = HALManager(mock_mode=True)
        hal.initialize()
        
        health = hal.health_check()
        
        assert "camera" in health
        assert "rfid" in health
        assert "relay" in health
        
        hal.shutdown()
