"""
User Repository Implementation

SQLAlchemy-based user repository.
"""

import logging
from typing import List, Optional
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from domain.entities.user import User
from domain.enums.user_role import UserRole
from domain.enums.entity_status import EntityStatus
from domain.repositories.user_repository import IUserRepository
from infrastructure.database.connection import DatabaseConnection


logger = logging.getLogger(__name__)


class UserRepositoryImpl(IUserRepository):
    """
    SQLAlchemy implementation of user repository.
    """
    
    def __init__(self, db: DatabaseConnection):
        """
        Initialize user repository.
        
        Args:
            db: Database connection
        """
        self._db = db
    
    def _row_to_user(self, row) -> User:
        """Convert database row to User entity."""
        return User(
            user_id=row.user_id,
            employee_code=row.employee_code,
            full_name=row.full_name,
            role=UserRole[row.role],
            rfid_uid=row.rfid_uid,
            embedding=row.embedding,
            password_hash=row.password_hash,
            status=EntityStatus[row.status],
            can_authorize_controlled=bool(row.can_authorize_controlled),
            is_enrolled_face=bool(row.is_enrolled_face),
            is_enrolled_rfid=bool(row.is_enrolled_rfid),
            created_at=datetime.fromisoformat(row.created_at),
            updated_at=datetime.fromisoformat(row.updated_at),
        )
    
    def find_by_id(self, user_id: str) -> Optional[User]:
        """Find user by ID."""
        with self._db.session() as session:
            row = session.execute(
                text("SELECT * FROM users WHERE user_id = :user_id"),
                {"user_id": user_id}
            ).fetchone()
            
            if row:
                return self._row_to_user(row)
            return None
    
    def find_by_rfid(self, rfid_uid: str) -> Optional[User]:
        """Find user by RFID UID."""
        with self._db.session() as session:
            row = session.execute(
                text("SELECT * FROM users WHERE rfid_uid = :uid"),
                {"uid": rfid_uid}
            ).fetchone()
            
            if row:
                return self._row_to_user(row)
            return None
    
    def find_by_employee_code(self, employee_code: str) -> Optional[User]:
        """Find user by employee code."""
        with self._db.session() as session:
            row = session.execute(
                text("SELECT * FROM users WHERE employee_code = :code"),
                {"code": employee_code}
            ).fetchone()
            
            if row:
                return self._row_to_user(row)
            return None
    
    def find_all(self) -> List[User]:
        """Get all users."""
        with self._db.session() as session:
            rows = session.execute(
                text("SELECT * FROM users ORDER BY full_name")
            ).fetchall()
            
            return [self._row_to_user(row) for row in rows]
    
    def find_by_role(self, role_name: str) -> List[User]:
        """Find users by role."""
        with self._db.session() as session:
            rows = session.execute(
                text("SELECT * FROM users WHERE role = :role"),
                {"role": role_name}
            ).fetchall()
            
            return [self._row_to_user(row) for row in rows]
    
    def save(self, user: User) -> None:
        """Save or update user."""
        now = datetime.now().isoformat()
        
        with self._db.session() as session:
            # Check if exists
            exists = session.execute(
                text("SELECT 1 FROM users WHERE user_id = :id"),
                {"id": user.user_id}
            ).fetchone()
            
            if exists:
                # Update
                session.execute(
                    text("""
                        UPDATE users SET
                            employee_code = :employee_code,
                            full_name = :full_name,
                            role = :role,
                            rfid_uid = :rfid_uid,
                            embedding = :embedding,
                            password_hash = :password_hash,
                            status = :status,
                            can_authorize_controlled = :can_auth,
                            is_enrolled_face = :enrolled_face,
                            is_enrolled_rfid = :enrolled_rfid,
                            updated_at = :updated_at
                        WHERE user_id = :user_id
                    """),
                    {
                        "user_id": user.user_id,
                        "employee_code": user.employee_code,
                        "full_name": user.full_name,
                        "role": user.role.name,
                        "rfid_uid": user.rfid_uid,
                        "embedding": user.embedding,
                        "password_hash": user.password_hash,
                        "status": user.status.name,
                        "can_auth": int(user.can_authorize_controlled),
                        "enrolled_face": int(user.is_enrolled_face),
                        "enrolled_rfid": int(user.is_enrolled_rfid),
                        "updated_at": now,
                    }
                )
            else:
                # Insert
                session.execute(
                    text("""
                        INSERT INTO users (
                            user_id, employee_code, full_name, role,
                            rfid_uid, embedding, password_hash, status,
                            can_authorize_controlled, is_enrolled_face,
                            is_enrolled_rfid, created_at, updated_at
                        ) VALUES (
                            :user_id, :employee_code, :full_name, :role,
                            :rfid_uid, :embedding, :password_hash, :status,
                            :can_auth, :enrolled_face, :enrolled_rfid,
                            :created_at, :updated_at
                        )
                    """),
                    {
                        "user_id": user.user_id,
                        "employee_code": user.employee_code,
                        "full_name": user.full_name,
                        "role": user.role.name,
                        "rfid_uid": user.rfid_uid,
                        "embedding": user.embedding,
                        "password_hash": user.password_hash,
                        "status": user.status.name,
                        "can_auth": int(user.can_authorize_controlled),
                        "enrolled_face": int(user.is_enrolled_face),
                        "enrolled_rfid": int(user.is_enrolled_rfid),
                        "created_at": user.created_at.isoformat(),
                        "updated_at": now,
                    }
                )
    
    def delete(self, user_id: str) -> None:
        """Delete user (soft delete by setting status)."""
        with self._db.session() as session:
            session.execute(
                text("""
                    UPDATE users SET status = :status, updated_at = :updated_at
                    WHERE user_id = :user_id
                """),
                {
                    "user_id": user_id,
                    "status": EntityStatus.DELETED.name,
                    "updated_at": datetime.now().isoformat(),
                }
            )
    
    def update_embedding(self, user_id: str, embedding: bytes) -> None:
        """Update user face embedding."""
        with self._db.session() as session:
            session.execute(
                text("""
                    UPDATE users SET
                        embedding = :embedding,
                        is_enrolled_face = 1,
                        updated_at = :updated_at
                    WHERE user_id = :user_id
                """),
                {
                    "user_id": user_id,
                    "embedding": embedding,
                    "updated_at": datetime.now().isoformat(),
                }
            )
    
    def exists(self, user_id: str) -> bool:
        """Check if user exists."""
        with self._db.session() as session:
            row = session.execute(
                text("SELECT 1 FROM users WHERE user_id = :id"),
                {"id": user_id}
            ).fetchone()
            return row is not None
    
    def count(self) -> int:
        """Get total user count."""
        with self._db.session() as session:
            row = session.execute(
                text("SELECT COUNT(*) as count FROM users WHERE status != 'DELETED'")
            ).fetchone()
            return row.count if row else 0
