"""
Audit System Tests
"""

import pytest
from datetime import datetime


class TestAuditRecord:
    """Tests for AuditRecord entity."""
    
    def test_audit_record_creation(self):
        """Test audit record creation."""
        from domain.entities.audit_record import AuditRecord
        
        record = AuditRecord(
            operator_id="user-001",
            action="TEST_ACTION",
            result="SUCCESS",
            details="Test details"
        )
        
        assert record.operator_id == "user-001"
        assert record.action == "TEST_ACTION"
        assert record.hash is not None
        assert len(record.hash) == 64  # SHA-256 hex
    
    def test_audit_record_hash_integrity(self):
        """Test hash integrity verification."""
        from domain.entities.audit_record import AuditRecord
        
        record = AuditRecord(
            operator_id="user-001",
            action="TEST_ACTION",
            result="SUCCESS"
        )
        
        assert record.verify_integrity() == True
    
    def test_genesis_record(self):
        """Test genesis record creation."""
        from domain.entities.audit_record import AuditRecord
        
        genesis = AuditRecord.create_genesis()
        
        assert genesis.log_id == 0
        assert genesis.action == "SYSTEM_INIT"
        assert genesis.previous_hash == "0" * 64


class TestAuditRepository:
    """Tests for audit repository."""
    
    def test_append_record(self, mock_db):
        """Test appending audit record."""
        from infrastructure.database.repositories.audit_repository_impl import AuditRepositoryImpl
        from domain.entities.audit_record import AuditRecord
        
        repo = AuditRepositoryImpl(mock_db)
        
        record = AuditRecord(
            operator_id="user-001",
            action="TEST_ACTION",
            result="SUCCESS"
        )
        
        repo.append(record)
        
        assert record.log_id is not None
        assert repo.count() == 2  # Genesis + our record
    
    def test_chain_integrity(self, mock_db):
        """Test hash chain integrity."""
        from infrastructure.database.repositories.audit_repository_impl import AuditRepositoryImpl
        from domain.entities.audit_record import AuditRecord
        
        repo = AuditRepositoryImpl(mock_db)
        
        # Create chain
        for i in range(5):
            record = AuditRecord(
                operator_id=f"user-{i}",
                action="TEST_ACTION",
                result="SUCCESS"
            )
            repo.append(record)
        
        # Verify chain
        assert repo.verify_integrity() == True
    
    def test_get_recent(self, mock_db):
        """Test getting recent records."""
        from infrastructure.database.repositories.audit_repository_impl import AuditRepositoryImpl
        from domain.entities.audit_record import AuditRecord
        
        repo = AuditRepositoryImpl(mock_db)
        
        # Add some records
        for i in range(10):
            record = AuditRecord(
                operator_id=f"user-{i}",
                action="TEST_ACTION",
                result="SUCCESS"
            )
            repo.append(record)
        
        recent = repo.get_recent(5)
        assert len(recent) == 5
