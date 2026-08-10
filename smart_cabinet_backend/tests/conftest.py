"""
Test configuration and fixtures for the backend.
"""

import os
import pytest

# IMPORTANT: Allow insecure secrets (e.g. the default ``secret_key`` in
# ``app.core.config``) when running the test suite. Production deployments
# must never set this. Phase A / Step 1.
os.environ.setdefault("ALLOW_INSECURE_SECRETS", "1")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from typing import Generator

from app.main import app
from app.core.database import Base, get_db
from app.core.security import get_password_hash
from app.models.user import User, UserRole, EntityStatus
from app.models.device import Device


# Test database URL (in-memory SQLite for tests)
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override database dependency for tests."""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function")
def db() -> Generator:
    """Create a fresh database for each test."""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db) -> Generator:
    """Create a test client with database override."""
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.create_all(bind=engine)
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_user(db) -> User:
    """Create a test user."""
    user = User(
        id="test-user-001",
        employee_code="EMP001",
        username="testuser",
        email="test@example.com",
        hashed_password=get_password_hash("testpass123"),
        full_name="Test User",
        role=UserRole.NURSE,
        department="ICU",
        phone="555-1234",
        status=EntityStatus.ACTIVE,
        can_authorize_controlled=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def admin_user(db) -> User:
    """Create an admin user."""
    user = User(
        id="admin-user-001",
        employee_code="ADMIN001",
        username="admin",
        email="admin@example.com",
        hashed_password=get_password_hash("admin123"),
        full_name="Admin User",
        role=UserRole.ADMINISTRATOR,
        department="IT",
        status=EntityStatus.ACTIVE,
        can_authorize_controlled=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def pharmacist_user(db) -> User:
    """Create a pharmacist user."""
    user = User(
        id="pharm-user-001",
        employee_code="PHARM001",
        username="pharmacist",
        email="pharm@example.com",
        hashed_password=get_password_hash("pharm123"),
        full_name="Test Pharmacist",
        role=UserRole.PHARMACIST,
        department="Pharmacy",
        status=EntityStatus.ACTIVE,
        can_authorize_controlled=True,
        controlled_levels=["schedule_2", "schedule_3"],
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def test_device(db) -> Device:
    """Create a test device."""
    device = Device(
        id="test-device-001",
        device_name="Test Cabinet",
        device_type="smart_cabinet",
        firmware_version="1.0.0",
        hardware_version="1.0.0",
        location="Test Room",
        department="ICU",
        capabilities="face_recognition,rfid,two_person_rule",
        is_registered=True,
        is_online=True,
        status="active",
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return device


@pytest.fixture
def test_device_2(db) -> Device:
    """Create a second test device for tests that need multiple devices."""
    device = Device(
        id="test-device-002",
        device_name="Test Cabinet 2",
        device_type="smart_cabinet",
        firmware_version="1.0.0",
        location="Test Room 2",
        department="ICU",
        capabilities="face_recognition,rfid",
        is_registered=True,
        is_online=True,
        status="active",
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return device


@pytest.fixture
def auth_token(client, test_user) -> str:
    """Get an authentication token for the test user."""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "testuser", "password": "testpass123"}
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def auth_headers(auth_token) -> dict:
    """Get authorization headers."""
    return {"Authorization": f"Bearer {auth_token}"}


@pytest.fixture
def admin_auth_headers(client, admin_user) -> dict:
    """Get admin authorization headers."""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"}
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
