"""User management API endpoints."""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import Pagination, pagination_params
from app.core.security import (
    get_current_user_id,
    get_password_hash,
    require_admin,
    assert_last_admin_preserved,
)
from app.models.user import User, UserRole, EntityStatus
from app.schemas.user import (
    UserBrief,
    UserCreate,
    UserListResponse,
    UserUpdate,
    UserResponse,
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/", response_model=UserListResponse)
async def list_users(
    page: Pagination = Depends(pagination_params),
    role: Optional[str] = None,
    status: Optional[str] = None,
    department: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """List users with optional filtering.

    Phase A / Step 6: returns :class:`UserBrief` rows (no email,
    phone, RFID UID, face template ids, last_login) so the list
    endpoint can't be used to exfiltrate PII in bulk. The full
    record is still available on ``GET /users/{user_id}``.
    """
    query = db.query(User).filter(User.status != EntityStatus.DELETED)

    if role:
        query = query.filter(User.role == role)
    if status:
        query = query.filter(User.status == status)
    if department:
        query = query.filter(User.department == department)

    total = query.count()
    rows = (
        query.order_by(User.username.asc())
        .offset(page.skip)
        .limit(page.limit)
        .all()
    )
    return UserListResponse(
        users=[UserBrief.model_validate(u) for u in rows],
        total=total,
        skip=page.skip,
        limit=page.limit,
    )


@router.get("/sync", response_model=dict)
async def sync_users(
    since: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Get users synced since a given timestamp."""
    query = db.query(User).filter(User.status != EntityStatus.DELETED)

    if since:
        try:
            since_dt = datetime.fromisoformat(since.replace('Z', '+00:00'))
        except (TypeError, ValueError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid 'since' timestamp: {since!r}",
            )
        query = query.filter(User.updated_at >= since_dt)

    users = query.all()

    return {
        "users": [
            {
                "userId": u.id,
                "employeeId": u.employee_code,
                "username": u.username,
                "fullName": u.full_name,
                "role": u.role.value,
                "department": u.department,
                "email": u.email,
                "phone": u.phone,
                "controlledLevels": u.controlled_levels or [],
                "status": u.status.value,
                "isTwoPersonRequired": u.is_two_person_required,
                "createdAt": u.created_at.isoformat() if u.created_at else None,
                "updatedAt": u.updated_at.isoformat() if u.updated_at else None,
                "faceTemplateIds": u.face_template_ids or [],
            }
            for u in users
        ],
        "lastSyncTime": datetime.utcnow().isoformat()
    }


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Get a specific user by ID."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.status == EntityStatus.DELETED:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Create a new user. Restricted to administrators."""
    if user_data.role not in [e.value for e in UserRole]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role: {user_data.role}",
        )

    # Check for duplicate username
    existing = db.query(User).filter(User.username == user_data.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")

    # Check for duplicate employee code
    existing = db.query(User).filter(User.employee_code == user_data.employee_code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Employee code already exists")

    user = User(
        id=str(uuid.uuid4()),
        employee_code=user_data.employee_code,
        username=user_data.username,
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        full_name=user_data.full_name,
        role=UserRole(user_data.role),
        department=user_data.department,
        phone=user_data.phone,
        is_two_person_required=user_data.is_two_person_required,
        can_authorize_controlled=user_data.can_authorize_controlled,
        controlled_levels=user_data.controlled_levels,
        rfid_uid=user_data.rfid_uid,
        status=EntityStatus.ACTIVE,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
    _admin: User = Depends(require_admin),
):
    """Update an existing user. Restricted to administrators."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.status == EntityStatus.DELETED:
        raise HTTPException(status_code=404, detail="User not found")

    update_data = user_data.model_dump(exclude_unset=True)
    if "role" in update_data:
        if update_data["role"] not in [e.value for e in UserRole]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role: {update_data['role']}",
            )
        update_data["role"] = UserRole(update_data["role"])
    if "status" in update_data:
        if update_data["status"] not in [e.value for e in EntityStatus]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {update_data['status']}",
            )
        update_data["status"] = EntityStatus(update_data["status"])

    # Guard: refuse changes that would leave zero active administrators.
    # Runs after enum validation, before mutation.
    assert_last_admin_preserved(
        db,
        acting_user_id=current_user_id,
        target_user_id=user_id,
        new_role=update_data.get("role"),
        new_status=update_data.get("status"),
    )

    for field, value in update_data.items():
        setattr(user, field, value)

    user.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(user)

    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
    _admin: User = Depends(require_admin),
):
    """Soft delete a user. Restricted to administrators."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.status == EntityStatus.DELETED:
        raise HTTPException(status_code=404, detail="User not found")

    # Guard: refuse to soft-delete the last active administrator.
    assert_last_admin_preserved(
        db,
        acting_user_id=current_user_id,
        target_user_id=user_id,
        new_status=EntityStatus.DELETED,
    )

    user.status = EntityStatus.DELETED
    user.updated_at = datetime.utcnow()

    db.commit()
