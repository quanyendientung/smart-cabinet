"""
Domain Layer Tests
"""

import pytest
from datetime import date

from domain.entities.user import User
from domain.entities.medication_bin import MedicationBin
from domain.entities.authentication_session import AuthenticationSession
from domain.enums.user_role import UserRole
from domain.enums.entity_status import EntityStatus
from domain.enums.controlled_level import ControlledLevel
from domain.enums.bin_state import BinState


class TestUser:
    """Tests for User entity."""
    
    def test_user_creation(self):
        """Test basic user creation."""
        user = User(
            user_id="test-001",
            employee_code="EMP001",
            full_name="Test User",
            role=UserRole.NURSE
        )
        
        assert user.user_id == "test-001"
        assert user.employee_code == "EMP001"
        assert user.full_name == "Test User"
        assert user.role == UserRole.NURSE
        assert user.status == EntityStatus.ACTIVE
    
    def test_user_can_authenticate(self, mock_user):
        """Test user authentication eligibility."""
        assert mock_user.can_authenticate() == True
    
    def test_user_has_permission(self, mock_user):
        """Test user permission check."""
        assert mock_user.has_permission("dispense") == True
        assert mock_user.has_permission("manage_users") == False
    
    def test_pharmacist_can_authorize_controlled(self, mock_pharmacist):
        """Test pharmacist can authorize controlled substances."""
        assert mock_pharmacist.can_authorize_controlled == True


class TestMedicationBin:
    """Tests for MedicationBin entity."""
    
    def test_bin_creation(self):
        """Test basic bin creation."""
        bin_entity = MedicationBin(
            bin_id="BIN-001",
            cabinet_id="CAB-001",
            drug_code="DRUG001",
            drug_name="Test Med",
            quantity=50,
            max_quantity=100,
            relay_channel=1
        )
        
        assert bin_entity.quantity == 50
        assert bin_entity.is_low_stock() == False
    
    def test_bin_dispense(self, mock_bin):
        """Test dispensing from bin."""
        mock_bin.dispense(10)
        assert mock_bin.quantity == 40
    
    def test_bin_low_stock(self, mock_bin):
        """Test low stock detection."""
        mock_bin.quantity = 5  # Below min_quantity of 10
        assert mock_bin.is_low_stock() == True
    
    def test_bin_restock(self, mock_bin):
        """Test restocking bin."""
        mock_bin.restock(30)
        assert mock_bin.quantity == 80
    
    def test_controlled_requires_two_person(self, mock_controlled_bin):
        """Test controlled bin requires two-person rule."""
        assert mock_controlled_bin.requires_two_person_rule() == True


class TestAuthenticationSession:
    """Tests for AuthenticationSession entity."""
    
    def test_session_creation(self):
        """Test session creation."""
        session = AuthenticationSession()
        
        assert session.session_id is not None
        assert session.state == "pending"
        assert session.is_active() == True
    
    def test_session_completion(self):
        """Test session completion."""
        from domain.enums.auth_result import AuthResult
        
        session = AuthenticationSession()
        session.complete(AuthResult.SUCCESS)
        
        assert session.is_successful() == True
        assert session.state == "completed"


class TestRBACPolicy:
    """Tests for RBAC policy."""
    
    def test_can_dispense(self, mock_user, mock_bin):
        """Test dispense authorization."""
        from domain.services.rbac_policy import RBACPolicy
        
        allowed, reason = RBACPolicy.can_dispense(mock_user, mock_bin)
        
        assert allowed == True
    
    def test_cannot_dispense_controlled_without_auth(
        self, mock_user, mock_controlled_bin
    ):
        """Test controlled substance denial."""
        from domain.services.rbac_policy import RBACPolicy
        
        allowed, reason = RBACPolicy.can_dispense(mock_user, mock_controlled_bin)
        
        assert allowed == False
        assert "controlled" in reason.lower()
    
    def test_pharmacist_can_dispense_controlled(
        self, mock_pharmacist, mock_controlled_bin
    ):
        """Test pharmacist can dispense controlled."""
        from domain.services.rbac_policy import RBACPolicy
        
        allowed, reason = RBACPolicy.can_dispense(mock_pharmacist, mock_controlled_bin)
        
        assert allowed == True
