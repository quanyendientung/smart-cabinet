"""
Audit Repository Implementation

SQLAlchemy-based audit repository with hash chain verification.
"""

import logging
from typing import List, Optional
from datetime import datetime

from sqlalchemy import text

from domain.entities.audit_record import AuditRecord, AuditAction
from domain.repositories.audit_repository import IAuditRepository
from infrastructure.database.connection import DatabaseConnection


logger = logging.getLogger(__name__)


class AuditRepositoryImpl(IAuditRepository):
    """
    SQLAlchemy implementation of audit repository.
    
    Maintains SHA-256 hash chain for tamper detection.
    """
    
    GENESIS_HASH = "0" * 64
    
    def __init__(self, db: DatabaseConnection):
        """
        Initialize audit repository.
        
        Args:
            db: Database connection
        """
        self._db = db
        self._ensure_genesis()
    
    def _ensure_genesis(self) -> None:
        """Ensure genesis record exists."""
        with self._db.session() as session:
            # Check if any records exist
            count = session.execute(
                text("SELECT COUNT(*) FROM audit_log")
            ).scalar()
            
            if count == 0:
                # Insert genesis record
                genesis = AuditRecord.create_genesis()
                session.execute(
                    text("""
                        INSERT INTO audit_log (
                            log_id, timestamp, operator_id, action, result,
                            details, previous_hash, hash
                        ) VALUES (
                            :log_id, :timestamp, :operator_id, :action, :result,
                            :details, :previous_hash, :hash
                        )
                    """),
                    {
                        "log_id": genesis.log_id,
                        "timestamp": genesis.timestamp.isoformat(),
                        "operator_id": genesis.operator_id,
                        "action": genesis.action,
                        "result": genesis.result,
                        "details": genesis.details,
                        "previous_hash": genesis.previous_hash,
                        "hash": genesis.hash,
                    }
                )
                logger.info("Genesis audit record created")
    
    def append(self, record: AuditRecord) -> None:
        """
        Append a new audit record.
        
        This is the only allowed write operation on audit records.
        """
        # Get last record for chain linking
        last = self.get_last_record()
        
        if last:
            record.previous_hash = last.hash
        else:
            record.previous_hash = self.GENESIS_HASH
        
        # Calculate hash
        record.calculate_hash()
        
        with self._db.session() as session:
            session.execute(
                text("""
                    INSERT INTO audit_log (
                        timestamp, operator_id, action, result,
                        details, previous_hash, hash
                    ) VALUES (
                        :timestamp, :operator_id, :action, :result,
                        :details, :previous_hash, :hash
                    )
                """),
                {
                    "timestamp": record.timestamp.isoformat(),
                    "operator_id": record.operator_id,
                    "action": record.action,
                    "result": record.result,
                    "details": record.details,
                    "previous_hash": record.previous_hash,
                    "hash": record.hash,
                }
            )
            
            # Get the auto-generated log_id
            log_id = session.execute(
                text("SELECT last_insert_rowid()")
            ).scalar()
            
            record.log_id = log_id
    
    def _row_to_record(self, row) -> AuditRecord:
        """Convert database row to AuditRecord."""
        return AuditRecord(
            log_id=row.log_id,
            timestamp=datetime.fromisoformat(row.timestamp),
            operator_id=row.operator_id,
            action=row.action,
            result=row.result,
            details=row.details,
            previous_hash=row.previous_hash,
            hash=row.hash,
        )
    
    def get_all(self) -> List[AuditRecord]:
        """Get all audit records in chronological order."""
        with self._db.session() as session:
            rows = session.execute(
                text("SELECT * FROM audit_log ORDER BY log_id")
            ).fetchall()
            
            return [self._row_to_record(row) for row in rows]
    
    def get_by_id(self, log_id: int) -> Optional[AuditRecord]:
        """Get audit record by ID."""
        with self._db.session() as session:
            row = session.execute(
                text("SELECT * FROM audit_log WHERE log_id = :id"),
                {"id": log_id}
            ).fetchone()
            
            if row:
                return self._row_to_record(row)
            return None
    
    def get_by_operator(self, operator_id: str) -> List[AuditRecord]:
        """Get records by operator."""
        with self._db.session() as session:
            rows = session.execute(
                text("""
                    SELECT * FROM audit_log
                    WHERE operator_id = :operator
                    ORDER BY log_id
                """),
                {"operator": operator_id}
            ).fetchall()
            
            return [self._row_to_record(row) for row in rows]
    
    def get_by_action(self, action: str) -> List[AuditRecord]:
        """Get records by action type."""
        with self._db.session() as session:
            rows = session.execute(
                text("""
                    SELECT * FROM audit_log
                    WHERE action = :action
                    ORDER BY log_id
                """),
                {"action": action}
            ).fetchall()
            
            return [self._row_to_record(row) for row in rows]
    
    def get_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[AuditRecord]:
        """Get records within date range."""
        with self._db.session() as session:
            rows = session.execute(
                text("""
                    SELECT * FROM audit_log
                    WHERE timestamp BETWEEN :start AND :end
                    ORDER BY log_id
                """),
                {
                    "start": start_date.isoformat(),
                    "end": end_date.isoformat(),
                }
            ).fetchall()
            
            return [self._row_to_record(row) for row in rows]
    
    def get_recent(self, limit: int = 100) -> List[AuditRecord]:
        """Get recent audit records."""
        with self._db.session() as session:
            rows = session.execute(
                text("""
                    SELECT * FROM audit_log
                    ORDER BY log_id DESC
                    LIMIT :limit
                """),
                {"limit": limit}
            ).fetchall()
            
            # Reverse to get chronological order
            return [self._row_to_record(row) for row in reversed(rows)]
    
    def verify_integrity(self) -> bool:
        """
        Verify the integrity of the entire audit chain.
        
        Returns:
            True if hash chain is valid
        """
        records = self.get_all()
        
        if not records:
            return True
        
        previous_hash = self.GENESIS_HASH if records[0].log_id != 0 else None
        
        for record in records:
            # Skip genesis record
            if record.log_id == 0:
                previous_hash = record.hash
                continue
            
            # Verify this record's hash
            if not record.verify_integrity():
                logger.error(f"Hash verification failed at log_id {record.log_id}")
                return False
            
            # Verify chain link
            if record.previous_hash != previous_hash:
                logger.error(
                    f"Chain broken at log_id {record.log_id}: "
                    f"expected {previous_hash}, got {record.previous_hash}"
                )
                return False
            
            previous_hash = record.hash
        
        logger.info("Audit chain integrity verified")
        return True
    
    def get_genesis_hash(self) -> str:
        """Get genesis hash."""
        return self.GENESIS_HASH
    
    def get_last_record(self) -> Optional[AuditRecord]:
        """Get the most recent audit record."""
        with self._db.session() as session:
            row = session.execute(
                text("""
                    SELECT * FROM audit_log
                    ORDER BY log_id DESC
                    LIMIT 1
                """)
            ).fetchone()
            
            if row:
                return self._row_to_record(row)
            return None
    
    def count(self) -> int:
        """Get total audit record count."""
        with self._db.session() as session:
            return session.execute(
                text("SELECT COUNT(*) FROM audit_log")
            ).scalar()
