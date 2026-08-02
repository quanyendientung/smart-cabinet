"""
Database Connection Manager

Manages encrypted SQLite database connections using SQLCipher.
"""

import os
import logging
from typing import Optional
from contextlib import contextmanager

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool


logger = logging.getLogger(__name__)


class DatabaseConnection:
    """
    SQLCipher database connection manager.
    
    Provides encrypted SQLite database with audit immutability triggers.
    """
    
    def __init__(
        self,
        db_path: str,
        encryption_key: Optional[str] = None,
        backup_path: Optional[str] = None
    ):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
            encryption_key: SQLCipher encryption key (64 hex chars)
            backup_path: Path for database backups
        """
        self._db_path = db_path
        self._backup_path = backup_path
        self._encryption_key = encryption_key
        self._engine = None
        self._session_factory = None
        self._initialized = False
    
    @property
    def db_path(self) -> str:
        """Get database path."""
        return self._db_path
    
    @property
    def is_initialized(self) -> bool:
        """Check if database is initialized."""
        return self._initialized
    
    def initialize(self) -> bool:
        """
        Initialize the database engine and create schema.
        
        Returns:
            True if successful
        """
        if self._initialized:
            logger.warning("Database already initialized")
            return True
        
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(self._db_path) or ".", exist_ok=True)
            
            # Build connection URL
            if self._encryption_key:
                # SQLCipher connection
                db_url = f"sqlite+pysqlcipher://:{self._encryption_key}@/{self._db_path}"
            else:
                # Standard SQLite (dev mode)
                db_url = f"sqlite:///{self._db_path}"
            
            # Create engine
            self._engine = create_engine(
                db_url,
                echo=False,
                connect_args={"check_same_thread": False} if not self._encryption_key else {},
                poolclass=StaticPool,
            )
            
            # Create session factory
            self._session_factory = sessionmaker(bind=self._engine)
            
            # Create schema
            self._create_schema()
            
            # Set up immutability triggers
            self._setup_triggers()
            
            self._initialized = True
            logger.info(f"Database initialized at {self._db_path}")
            return True
            
        except Exception as e:
            logger.exception(f"Failed to initialize database: {e}")
            return False
    
    def _create_schema(self) -> None:
        """Create database schema."""
        schema = """
        -- Users table
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            employee_code TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL,
            rfid_uid TEXT UNIQUE,
            embedding BLOB,
            password_hash TEXT,
            status TEXT DEFAULT 'active',
            can_authorize_controlled INTEGER DEFAULT 0,
            is_enrolled_face INTEGER DEFAULT 0,
            is_enrolled_rfid INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        
        -- Medication bins table
        CREATE TABLE IF NOT EXISTS medication_bins (
            bin_id TEXT PRIMARY KEY,
            cabinet_id TEXT NOT NULL,
            drug_code TEXT NOT NULL,
            drug_name TEXT NOT NULL,
            quantity INTEGER DEFAULT 0,
            max_quantity INTEGER NOT NULL,
            controlled_level TEXT NOT NULL,
            expiration_date TEXT,
            lot_number TEXT,
            lock_state TEXT DEFAULT 'locked',
            relay_channel INTEGER NOT NULL,
            min_quantity INTEGER DEFAULT 5,
            manufacturer TEXT,
            storage_requirements TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        
        -- Authentication sessions table
        CREATE TABLE IF NOT EXISTS auth_sessions (
            session_id TEXT PRIMARY KEY,
            user_id TEXT,
            start_time TEXT NOT NULL,
            end_time TEXT,
            state TEXT NOT NULL,
            auth_mode TEXT NOT NULL,
            rfid_verified INTEGER DEFAULT 0,
            face_verified INTEGER DEFAULT 0,
            password_verified INTEGER DEFAULT 0,
            similarity_score REAL,
            liveness_score REAL,
            result TEXT,
            error_message TEXT,
            device_id TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );
        
        -- Audit log table (append-only)
        CREATE TABLE IF NOT EXISTS audit_log (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            operator_id TEXT,
            action TEXT NOT NULL,
            result TEXT NOT NULL,
            details TEXT,
            previous_hash TEXT NOT NULL,
            hash TEXT NOT NULL
        );
        
        -- System events table
        CREATE TABLE IF NOT EXISTS system_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            event_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            source TEXT NOT NULL,
            message TEXT NOT NULL
        );
        
        -- Inventory transactions table
        CREATE TABLE IF NOT EXISTS inventory_transactions (
            transaction_id TEXT PRIMARY KEY,
            bin_id TEXT NOT NULL,
            transaction_type TEXT NOT NULL,
            quantity_change INTEGER NOT NULL,
            operator_id TEXT,
            reason TEXT,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (bin_id) REFERENCES medication_bins(bin_id)
        );
        
        -- Create indexes
        CREATE INDEX IF NOT EXISTS idx_users_rfid ON users(rfid_uid);
        CREATE INDEX IF NOT EXISTS idx_users_employee ON users(employee_code);
        CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_log(timestamp);
        CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_log(action);
        CREATE INDEX IF NOT EXISTS idx_bins_cabinet ON medication_bins(cabinet_id);
        CREATE INDEX IF NOT EXISTS idx_bins_drug ON medication_bins(drug_code);
        CREATE INDEX IF NOT EXISTS idx_events_timestamp ON system_events(timestamp);
        """
        
        with self._engine.begin() as conn:
            for statement in schema.strip().split(";"):
                if statement.strip():
                    conn.execute(text(statement))
        
        logger.info("Database schema created")
    
    def _setup_triggers(self) -> None:
        """Set up immutability triggers for audit log."""
        triggers = """
        -- Prevent UPDATE on audit_log
        CREATE TRIGGER IF NOT EXISTS prevent_audit_update
        BEFORE UPDATE ON audit_log
        BEGIN
            SELECT RAISE(ABORT, 'Audit records are immutable');
        END;
        
        -- Prevent DELETE on audit_log
        CREATE TRIGGER IF NOT EXISTS prevent_audit_delete
        BEFORE DELETE ON audit_log
        BEGIN
            SELECT RAISE(ABORT, 'Audit records cannot be deleted');
        END;
        """
        
        try:
            with self._engine.begin() as conn:
                for statement in triggers.strip().split(";"):
                    if statement.strip():
                        conn.execute(text(statement))
            logger.info("Immutability triggers created")
        except Exception as e:
            logger.warning(f"Trigger creation warning: {e}")
    
    @contextmanager
    def session(self) -> Session:
        """
        Get a database session as context manager.
        
        Usage:
            with db.session() as session:
                session.query(User).all()
        """
        if not self._initialized:
            raise RuntimeError("Database not initialized")
        
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def get_session(self) -> Session:
        """
        Get a new database session.
        
        Note: Caller is responsible for closing the session.
        """
        if not self._initialized:
            raise RuntimeError("Database not initialized")
        return self._session_factory()
    
    def shutdown(self) -> None:
        """Shutdown database connection."""
        if self._engine:
            self._engine.dispose()
            self._engine = None
        self._session_factory = None
        self._initialized = False
        logger.info("Database shutdown")
    
    def backup(self) -> bool:
        """
        Create a database backup.
        
        Returns:
            True if backup was created
        """
        if not self._backup_path:
            logger.warning("Backup path not configured")
            return False
        
        try:
            os.makedirs(self._backup_path, exist_ok=True)
            
            import shutil
            from datetime import datetime
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = os.path.join(self._backup_path, f"backup_{timestamp}.db")
            
            shutil.copy2(self._db_path, backup_file)
            logger.info(f"Database backed up to {backup_file}")
            return True
            
        except Exception as e:
            logger.exception(f"Backup failed: {e}")
            return False
