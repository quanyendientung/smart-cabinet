"""
Medication Bin Repository Implementation

SQLAlchemy-based bin repository.
"""

import logging
from typing import List, Optional
from datetime import datetime, date

from sqlalchemy import text

from domain.entities.medication_bin import MedicationBin
from domain.enums.bin_state import BinState
from domain.enums.controlled_level import ControlledLevel
from domain.repositories.bin_repository import IBinRepository
from infrastructure.database.connection import DatabaseConnection


logger = logging.getLogger(__name__)


class BinRepositoryImpl(IBinRepository):
    """
    SQLAlchemy implementation of medication bin repository.
    """
    
    def __init__(self, db: DatabaseConnection):
        """
        Initialize bin repository.
        
        Args:
            db: Database connection
        """
        self._db = db
    
    def _row_to_bin(self, row) -> MedicationBin:
        """Convert database row to MedicationBin entity."""
        exp_date = None
        if row.expiration_date:
            try:
                exp_date = date.fromisoformat(row.expiration_date)
            except ValueError:
                pass
        
        return MedicationBin(
            bin_id=row.bin_id,
            cabinet_id=row.cabinet_id,
            drug_code=row.drug_code,
            drug_name=row.drug_name,
            quantity=row.quantity,
            max_quantity=row.max_quantity,
            controlled_level=ControlledLevel[row.controlled_level],
            expiration_date=exp_date,
            lot_number=row.lot_number,
            lock_state=BinState[row.lock_state],
            relay_channel=row.relay_channel,
            min_quantity=row.min_quantity,
            manufacturer=row.manufacturer,
            storage_requirements=row.storage_requirements,
            created_at=datetime.fromisoformat(row.created_at),
            updated_at=datetime.fromisoformat(row.updated_at),
        )
    
    def find_by_id(self, bin_id: str) -> Optional[MedicationBin]:
        """Find bin by ID."""
        with self._db.session() as session:
            row = session.execute(
                text("SELECT * FROM medication_bins WHERE bin_id = :id"),
                {"id": bin_id}
            ).fetchone()
            
            if row:
                return self._row_to_bin(row)
            return None
    
    def find_by_cabinet(self, cabinet_id: str) -> List[MedicationBin]:
        """Get all bins in a cabinet."""
        with self._db.session() as session:
            rows = session.execute(
                text("""
                    SELECT * FROM medication_bins
                    WHERE cabinet_id = :cabinet
                    ORDER BY relay_channel
                """),
                {"cabinet": cabinet_id}
            ).fetchall()
            
            return [self._row_to_bin(row) for row in rows]
    
    def find_by_drug_code(self, drug_code: str) -> List[MedicationBin]:
        """Find bins by drug code."""
        with self._db.session() as session:
            rows = session.execute(
                text("""
                    SELECT * FROM medication_bins
                    WHERE drug_code = :code
                    ORDER BY expiration_date
                """),
                {"code": drug_code}
            ).fetchall()
            
            return [self._row_to_bin(row) for row in rows]
    
    def find_by_state(self, state: BinState) -> List[MedicationBin]:
        """Find bins by lock state."""
        with self._db.session() as session:
            rows = session.execute(
                text("""
                    SELECT * FROM medication_bins
                    WHERE lock_state = :state
                """),
                {"state": state.name}
            ).fetchall()
            
            return [self._row_to_bin(row) for row in rows]
    
    def find_low_stock(self) -> List[MedicationBin]:
        """Find bins with low stock."""
        with self._db.session() as session:
            rows = session.execute(
                text("""
                    SELECT * FROM medication_bins
                    WHERE quantity <= min_quantity
                    AND quantity > 0
                """)
            ).fetchall()
            
            return [self._row_to_bin(row) for row in rows]
    
    def find_expiring(self, within_days: int = 30) -> List[MedicationBin]:
        """Find bins with expiring medication."""
        from datetime import timedelta
        
        target_date = (date.today() + timedelta(days=within_days)).isoformat()
        
        with self._db.session() as session:
            rows = session.execute(
                text("""
                    SELECT * FROM medication_bins
                    WHERE expiration_date IS NOT NULL
                    AND expiration_date <= :target_date
                    AND expiration_date >= :today
                    ORDER BY expiration_date
                """),
                {
                    "target_date": target_date,
                    "today": date.today().isoformat(),
                }
            ).fetchall()
            
            return [self._row_to_bin(row) for row in rows]
    
    def find_expired(self) -> List[MedicationBin]:
        """Find bins with expired medication."""
        today = date.today().isoformat()
        
        with self._db.session() as session:
            rows = session.execute(
                text("""
                    SELECT * FROM medication_bins
                    WHERE expiration_date IS NOT NULL
                    AND expiration_date < :today
                    ORDER BY expiration_date
                """),
                {"today": today}
            ).fetchall()
            
            return [self._row_to_bin(row) for row in rows]
    
    def find_controlled(self) -> List[MedicationBin]:
        """Find controlled substance bins."""
        with self._db.session() as session:
            rows = session.execute(
                text("""
                    SELECT * FROM medication_bins
                    WHERE controlled_level != 'NONE'
                    ORDER BY controlled_level, drug_name
                """)
            ).fetchall()
            
            return [self._row_to_bin(row) for row in rows]
    
    def save(self, bin_entity: MedicationBin) -> None:
        """Save or update bin."""
        now = datetime.now().isoformat()
        exp_date = bin_entity.expiration_date.isoformat() if bin_entity.expiration_date else None
        
        with self._db.session() as session:
            exists = session.execute(
                text("SELECT 1 FROM medication_bins WHERE bin_id = :id"),
                {"id": bin_entity.bin_id}
            ).fetchone()
            
            if exists:
                session.execute(
                    text("""
                        UPDATE medication_bins SET
                            cabinet_id = :cabinet_id,
                            drug_code = :drug_code,
                            drug_name = :drug_name,
                            quantity = :quantity,
                            max_quantity = :max_quantity,
                            controlled_level = :controlled_level,
                            expiration_date = :expiration_date,
                            lot_number = :lot_number,
                            lock_state = :lock_state,
                            relay_channel = :relay_channel,
                            min_quantity = :min_quantity,
                            manufacturer = :manufacturer,
                            storage_requirements = :storage_requirements,
                            updated_at = :updated_at
                        WHERE bin_id = :bin_id
                    """),
                    {
                        "bin_id": bin_entity.bin_id,
                        "cabinet_id": bin_entity.cabinet_id,
                        "drug_code": bin_entity.drug_code,
                        "drug_name": bin_entity.drug_name,
                        "quantity": bin_entity.quantity,
                        "max_quantity": bin_entity.max_quantity,
                        "controlled_level": bin_entity.controlled_level.name,
                        "expiration_date": exp_date,
                        "lot_number": bin_entity.lot_number,
                        "lock_state": bin_entity.lock_state.name,
                        "relay_channel": bin_entity.relay_channel,
                        "min_quantity": bin_entity.min_quantity,
                        "manufacturer": bin_entity.manufacturer,
                        "storage_requirements": bin_entity.storage_requirements,
                        "updated_at": now,
                    }
                )
            else:
                session.execute(
                    text("""
                        INSERT INTO medication_bins (
                            bin_id, cabinet_id, drug_code, drug_name,
                            quantity, max_quantity, controlled_level,
                            expiration_date, lot_number, lock_state,
                            relay_channel, min_quantity, manufacturer,
                            storage_requirements, created_at, updated_at
                        ) VALUES (
                            :bin_id, :cabinet_id, :drug_code, :drug_name,
                            :quantity, :max_quantity, :controlled_level,
                            :expiration_date, :lot_number, :lock_state,
                            :relay_channel, :min_quantity, :manufacturer,
                            :storage_requirements, :created_at, :updated_at
                        )
                    """),
                    {
                        "bin_id": bin_entity.bin_id,
                        "cabinet_id": bin_entity.cabinet_id,
                        "drug_code": bin_entity.drug_code,
                        "drug_name": bin_entity.drug_name,
                        "quantity": bin_entity.quantity,
                        "max_quantity": bin_entity.max_quantity,
                        "controlled_level": bin_entity.controlled_level.name,
                        "expiration_date": exp_date,
                        "lot_number": bin_entity.lot_number,
                        "lock_state": bin_entity.lock_state.name,
                        "relay_channel": bin_entity.relay_channel,
                        "min_quantity": bin_entity.min_quantity,
                        "manufacturer": bin_entity.manufacturer,
                        "storage_requirements": bin_entity.storage_requirements,
                        "created_at": bin_entity.created_at.isoformat(),
                        "updated_at": now,
                    }
                )
    
    def update_quantity(self, bin_id: str, quantity_change: int) -> None:
        """Update bin quantity."""
        now = datetime.now().isoformat()
        
        with self._db.session() as session:
            session.execute(
                text("""
                    UPDATE medication_bins SET
                        quantity = quantity + :change,
                        updated_at = :updated_at
                    WHERE bin_id = :bin_id
                """),
                {
                    "bin_id": bin_id,
                    "change": quantity_change,
                    "updated_at": now,
                }
            )
    
    def update_state(self, bin_id: str, state: BinState) -> None:
        """Update bin lock state."""
        now = datetime.now().isoformat()
        
        with self._db.session() as session:
            session.execute(
                text("""
                    UPDATE medication_bins SET
                        lock_state = :state,
                        updated_at = :updated_at
                    WHERE bin_id = :bin_id
                """),
                {
                    "bin_id": bin_id,
                    "state": state.name,
                    "updated_at": now,
                }
            )
    
    def get_all(self) -> List[MedicationBin]:
        """Get all bins."""
        with self._db.session() as session:
            rows = session.execute(
                text("SELECT * FROM medication_bins ORDER BY bin_id")
            ).fetchall()
            
            return [self._row_to_bin(row) for row in rows]
    
    def count(self) -> int:
        """Get total bin count."""
        with self._db.session() as session:
            return session.execute(
                text("SELECT COUNT(*) FROM medication_bins")
            ).scalar()
