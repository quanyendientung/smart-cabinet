"""
Test Configuration

Pytest configuration and fixtures.
"""

import pytest
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


@pytest.fixture
def mock_hal():
    """Fixture providing mock hardware layer."""
    from hardware.hal_manager import HALManager
    
    hal = HALManager(mock_mode=True)
    hal.initialize()
    
    yield hal
    
    hal.shutdown()


@pytest.fixture
def mock_db(tmp_path):
    """Fixture providing mock database."""
    from infrastructure.database.connection import DatabaseConnection
    
    db_path = tmp_path / "test.db"
    db = DatabaseConnection(db_path=str(db_path))
    db.initialize()
    
    yield db
    
    db.shutdown()


@pytest.fixture
def mock_user():
    """Fixture providing a mock user."""
    from domain.entities.user import User
    from domain.enums.user_role import UserRole
    from domain.enums.entity_status import EntityStatus
    
    return User(
        user_id="test-001",
        employee_code="TEST001",
        full_name="Test User",
        role=UserRole.NURSE,
        status=EntityStatus.ACTIVE,
        can_authorize_controlled=False,
        rfid_uid="TESTRFID123"
    )


@pytest.fixture
def mock_pharmacist():
    """Fixture providing a pharmacist user."""
    from domain.entities.user import User
    from domain.enums.user_role import UserRole
    from domain.enums.entity_status import EntityStatus
    
    return User(
        user_id="pharm-001",
        employee_code="PHARM001",
        full_name="Test Pharmacist",
        role=UserRole.PHARMACIST,
        status=EntityStatus.ACTIVE,
        can_authorize_controlled=True,
        rfid_uid="PHARMRFID123"
    )


@pytest.fixture
def mock_bin():
    """Fixture providing a mock medication bin."""
    from domain.entities.medication_bin import MedicationBin
    from domain.enums.controlled_level import ControlledLevel
    from domain.enums.bin_state import BinState
    
    return MedicationBin(
        bin_id="BIN-001",
        cabinet_id="CABINET-001",
        drug_code="DRUG001",
        drug_name="Test Medication",
        quantity=50,
        max_quantity=100,
        controlled_level=ControlledLevel.NONE,
        relay_channel=1,
        min_quantity=10
    )


@pytest.fixture
def mock_controlled_bin():
    """Fixture providing a controlled substance bin."""
    from domain.entities.medication_bin import MedicationBin
    from domain.enums.controlled_level import ControlledLevel
    from domain.enums.bin_state import BinState
    
    return MedicationBin(
        bin_id="BIN-C001",
        cabinet_id="CABINET-001",
        drug_code="CTRL001",
        drug_name="Controlled Substance",
        quantity=20,
        max_quantity=50,
        controlled_level=ControlledLevel.SCHEDULE_II,
        relay_channel=16,
        min_quantity=5
    )
