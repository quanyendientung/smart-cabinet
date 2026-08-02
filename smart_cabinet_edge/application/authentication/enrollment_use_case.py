"""
Enrollment Use Case

Handles user enrollment with face capture and RFID registration.
"""

import logging
import uuid
from typing import Optional, Tuple
from datetime import datetime

from domain.entities.user import User
from domain.enums.user_role import UserRole
from domain.enums.entity_status import EntityStatus
from domain.repositories.user_repository import IUserRepository
from domain.repositories.audit_repository import IAuditRepository
from domain.entities.audit_record import AuditRecord, AuditAction
from application.exceptions import ValidationError, AuthenticationError
from hardware.hal_manager import HALManager
from infrastructure.encryption.aes_encryption import AESEncryption


logger = logging.getLogger(__name__)


class EnrollmentUseCase:
    """
    User enrollment use case.
    
    Handles:
    - Face enrollment with quality check
    - RFID card registration
    - User creation
    """
    
    MIN_ENROLLMENT_IMAGES = 5
    FACE_QUALITY_THRESHOLD = 0.7
    
    def __init__(
        self,
        hal: HALManager,
        user_repo: IUserRepository,
        audit_repo: IAuditRepository,
        encryption: Optional[AESEncryption] = None
    ):
        """
        Initialize enrollment use case.
        
        Args:
            hal: Hardware abstraction layer
            user_repo: User repository
            audit_repo: Audit repository
            encryption: Encryption service for embeddings
        """
        self._hal = hal
        self._user_repo = user_repo
        self._audit_repo = audit_repo
        self._encryption = encryption or AESEncryption()
    
    def enroll_user(
        self,
        employee_code: str,
        full_name: str,
        role: str,
        rfid_uid: Optional[str] = None,
        created_by: str = "SYSTEM"
    ) -> User:
        """
        Create a new user for enrollment.
        
        Args:
            employee_code: Hospital employee code
            full_name: User's full name
            role: User role (NURSE, DOCTOR, PHARMACIST, etc.)
            rfid_uid: RFID card UID
            created_by: ID of admin creating the user
            
        Returns:
            Created User entity
            
        Raises:
            ValidationError: If validation fails
        """
        # Validate role
        try:
            user_role = UserRole[role.upper()]
        except KeyError:
            raise ValidationError(f"Invalid role: {role}")
        
        # Check if employee code already exists
        existing = self._user_repo.find_by_employee_code(employee_code)
        if existing:
            raise ValidationError(f"Employee code already exists: {employee_code}")
        
        # Check if RFID already registered
        if rfid_uid:
            existing_rfid = self._user_repo.find_by_rfid(rfid_uid)
            if existing_rfid:
                raise ValidationError(f"RFID already registered: {rfid_uid[:8]}...")
        
        # Create user
        user = User(
            user_id=str(uuid.uuid4()),
            employee_code=employee_code,
            full_name=full_name,
            role=user_role,
            rfid_uid=rfid_uid,
            status=EntityStatus.PENDING,  # Not enrolled yet
            can_authorize_controlled=user_role.can_authorize_controlled(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Save to database
        self._user_repo.save(user)
        
        # Audit log
        record = AuditRecord(
            operator_id=created_by,
            action=AuditAction.USER_ENROLLED,
            result="CREATED",
            details=f"User {full_name} ({employee_code}) created for enrollment"
        )
        self._audit_repo.append(record)
        
        logger.info(f"User created for enrollment: {full_name}")
        return user
    
    def enroll_face(
        self,
        user_id: str,
        embedding: bytes,
        authorized_by: str
    ) -> bool:
        """
        Enroll face embedding for a user.
        
        Args:
            user_id: User ID
            embedding: Face embedding bytes
            authorized_by: ID of authorizing person
            
        Returns:
            True if successful
            
        Raises:
            AuthenticationError: If user not found
        """
        user = self._user_repo.find_by_id(user_id)
        if not user:
            raise AuthenticationError(f"User not found: {user_id}")
        
        # Encrypt embedding before storage
        encrypted_embedding = self._encrypt_embedding(embedding)
        
        # Update user
        self._user_repo.update_embedding(user_id, encrypted_embedding)
        
        # Update user status if RFID was already enrolled
        if user.is_enrolled_rfid or user.rfid_uid:
            user.is_enrolled_face = True
            if user.is_enrolled_rfid:
                user.status = EntityStatus.ACTIVE
            self._user_repo.save(user)
        
        # Audit log
        record = AuditRecord(
            operator_id=authorized_by,
            action=AuditAction.USER_ENROLLED,
            result="FACE_ENROLLED",
            details=f"Face enrolled for user: {user.full_name}"
        )
        self._audit_repo.append(record)
        
        logger.info(f"Face enrolled for user: {user.full_name}")
        return True
    
    def enroll_rfid(
        self,
        user_id: str,
        rfid_uid: str,
        authorized_by: str
    ) -> bool:
        """
        Enroll RFID card for a user.
        
        Args:
            user_id: User ID
            rfid_uid: RFID card UID
            authorized_by: ID of authorizing person
            
        Returns:
            True if successful
        """
        user = self._user_repo.find_by_id(user_id)
        if not user:
            raise AuthenticationError(f"User not found: {user_id}")
        
        # Check if RFID is already registered
        existing = self._user_repo.find_by_rfid(rfid_uid)
        if existing and existing.user_id != user_id:
            raise ValidationError(f"RFID already registered to another user")
        
        # Update user
        user.rfid_uid = rfid_uid
        user.is_enrolled_rfid = True
        
        # Activate if face is also enrolled
        if user.is_enrolled_face:
            user.status = EntityStatus.ACTIVE
        
        self._user_repo.save(user)
        
        # Audit log
        record = AuditRecord(
            operator_id=authorized_by,
            action=AuditAction.USER_ENROLLED,
            result="RFID_ENROLLED",
            details=f"RFID enrolled for user: {user.full_name}"
        )
        self._audit_repo.append(record)
        
        logger.info(f"RFID enrolled for user: {user.full_name}")
        return True
    
    def capture_face_images(self, count: int = None) -> Tuple[bool, list]:
        """
        Capture face images for enrollment.
        
        Args:
            count: Number of images to capture (default: MIN_ENROLLMENT_IMAGES)
            
        Returns:
            Tuple of (success, list of captured images)
        """
        if count is None:
            count = self.MIN_ENROLLMENT_IMAGES
        
        camera = self._hal.camera
        if not camera or not camera.is_open():
            return (False, [])
        
        images = []
        
        for i in range(count):
            # Read frame
            frame = camera.read_frame()
            if frame is not None:
                images.append(frame.copy())
            
            # Small delay between captures
            import time
            time.sleep(0.5)
        
        return (len(images) == count, images)
    
    def _encrypt_embedding(self, embedding: bytes) -> bytes:
        """
        Encrypt face embedding for storage.
        
        Args:
            embedding: Raw embedding bytes
            
        Returns:
            Encrypted bytes
        """
        if self._encryption:
            ciphertext, _ = self._encryption.encrypt(embedding)
            return ciphertext
        return embedding
    
    def get_enrollment_status(self, user_id: str) -> dict:
        """
        Get enrollment status for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Status dictionary
        """
        user = self._user_repo.find_by_id(user_id)
        if not user:
            return {"error": "User not found"}
        
        return {
            "user_id": user.user_id,
            "full_name": user.full_name,
            "employee_code": user.employee_code,
            "role": user.role.name,
            "status": user.status.name,
            "is_enrolled_face": user.is_enrolled_face,
            "is_enrolled_rfid": user.is_enrolled_rfid,
            "is_fully_enrolled": user.is_fully_enrolled(),
        }
