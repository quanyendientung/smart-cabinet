"""User management API endpoints."""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.user import User, UserRole, EntityStatus
from app.schemas.user import UserCreate, UserUpdate, UserResponse
from app.core.security import get_password_hash

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/", response_model=list[UserResponse])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    role: Optional[str] = None,
    status: Optional[str] = None,
    department: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """List all users with optional filtering."""
    query = db.query(User).filter(User.status != EntityStatus.DELETED)

    if role:
        query = query.filter(User.role == role)
    if status:
        query = query.filter(User.status == status)
    if department:
        query = query.filter(User.department == department)

    users = query.offset(skip).limit(limit).all()
    return users


@router.get("/sync", response_model=dict)
async def sync_users(
    since: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Get users synced since a given timestamp."""
    query = db.query(User).filter(User.status != EntityStatus.DELETED)

    if since:
        since_dt = datetime.fromisoformat(since.replace('Z', '+00:00'))
        query = query.filter(User.updated_at >= since_dt)
    
    users = query.all()
    
    return {
        "users": [
            {
                "userId": u.id,
                "employeeId": u.employee_code,
                "username": u.username,
                "fullName": u.full_name,
                "role": u.role.value if hasattr(u.role, 'value') else u.role,
                "department": u.department,
                "email": u.email,
                "phone": u.phone,
                "controlledLevels": u.controlled_levels or [],
                "status": u.status.value if hasattr(u.status, 'value') else u.status,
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
    current_user_id: str = Depends(get_current_user_id)
):
    """Create a new user. Restricted to administrators."""
    caller = db.query(User).filter(User.id == current_user_id).first()
    if caller is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Caller not found",
        )
    caller_role = caller.role.value if hasattr(caller.role, "value") else caller.role
    if caller_role != UserRole.ADMINISTRATOR.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can create users",
        )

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
    current_user_id: str = Depends(get_current_user_id)
):
    """Update an existing user. Restricted to administrators."""
    caller = db.query(User).filter(User.id == current_user_id).first()
    if caller is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Caller not found",
        )
    caller_role = caller.role.value if hasattr(caller.role, "value") else caller.role
    if caller_role != UserRole.ADMINISTRATOR.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can update users",
        )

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
    current_user_id: str = Depends(get_current_user_id)
):
    """Soft delete a user. Restricted to administrators."""
    caller = db.query(User).filter(User.id == current_user_id).first()
    if caller is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Caller not found",
        )
    caller_role = caller.role.value if hasattr(caller.role, "value") else caller.role
    if caller_role != UserRole.ADMINISTRATOR.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can delete users",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.status == EntityStatus.DELETED:
        raise HTTPException(status_code=404, detail="User not found")

    user.status = EntityStatus.DELETED
    user.updated_at = datetime.utcnow()

    db.commit()
