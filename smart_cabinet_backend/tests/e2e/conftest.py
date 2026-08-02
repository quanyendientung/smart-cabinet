"""
E2E Test Configuration and Fixtures

Provides fixtures for end-to-end integration tests that run against
a live or mocked backend instance.
"""

import os
import pytest
import httpx
from typing import AsyncGenerator


# ============================================================================
# Configuration
# ============================================================================

BASE_HTTP_URL = os.getenv("TEST_BASE_URL", "http://localhost:8000")
BASE_WS_URL = os.getenv("TEST_WS_URL", "ws://localhost:8000")

# Test Device Configuration
TEST_DEVICE_ID = os.getenv("TEST_DEVICE_ID", "CABINET_TEST_001")
TEST_DEVICE_SECRET = os.getenv("TEST_DEVICE_SECRET", "test_device_secret_key")

# Test Nurse Configuration
TEST_NURSE_RFID = os.getenv("TEST_NURSE_RFID", "RFID_NURSE_999")
TEST_NURSE_ID = "nurse-test-001"

# Test Medication
TEST_DRUG_CODE = os.getenv("TEST_DRUG_CODE", "OXYCODONE5")


# ============================================================================
# HTTP Client Fixtures
# ============================================================================

@pytest.fixture(scope="session")
async def http_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """Create an async HTTP client for the test session."""
    async with httpx.AsyncClient(
        base_url=BASE_HTTP_URL,
        timeout=30.0,
    ) as client:
        yield client


@pytest.fixture
async def admin_token(http_client: httpx.AsyncClient) -> str | None:
    """Get admin authentication token."""
    try:
        response = await http_client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"}
        )
        if response.status_code == 200:
            return response.json().get("access_token")
    except Exception:
        pass
    return None


@pytest.fixture
async def admin_headers(admin_token: str | None) -> dict:
    """Get admin authorization headers."""
    if admin_token:
        return {"Authorization": f"Bearer {admin_token}"}
    return {}


@pytest.fixture
async def device_token(http_client: httpx.AsyncClient) -> str | None:
    """Get device authentication token."""
    try:
        response = await http_client.post(
            "/api/v1/auth/device",
            json={
                "device_id": TEST_DEVICE_ID,
                "device_secret": TEST_DEVICE_SECRET,
            }
        )
        if response.status_code == 200:
            return response.json().get("access_token")
    except Exception:
        pass
    return None


@pytest.fixture
async def device_headers(device_token: str | None) -> dict:
    """Get device authorization headers."""
    if device_token:
        return {"Authorization": f"Bearer {device_token}"}
    return {}


# ============================================================================
# Test Data Fixtures
# ============================================================================

@pytest.fixture
def test_device_id() -> str:
    """Get test device ID."""
    return TEST_DEVICE_ID


@pytest.fixture
def test_nurse_rfid() -> str:
    """Get test nurse RFID."""
    return TEST_NURSE_RFID


@pytest.fixture
def test_drug_code() -> str:
    """Get test drug code."""
    return TEST_DRUG_CODE


# ============================================================================
# Health Check
# ============================================================================

@pytest.fixture(scope="session")
async def backend_health(http_client: httpx.AsyncClient) -> dict:
    """
    Check backend health on test session start.
    Used to skip tests if backend is unavailable.
    """
    try:
        response = await http_client.get("/health")
        if response.status_code == 200:
            return {"available": True, "data": response.json()}
    except Exception:
        pass

    try:
        response = await http_client.get("/api/v1/")
        if response.status_code == 200:
            return {"available": True, "data": response.json()}
    except Exception:
        pass

    return {"available": False}


# ============================================================================
# Backend Availability Marker
# ============================================================================

def pytest_collection_modifyitems(config, items):
    """Skip E2E tests if backend is not available."""
    # Check if we should skip E2E tests
    skip_e2e = os.getenv("SKIP_E2E_TESTS", "false").lower() == "true"

    if skip_e2e:
        skip_marker = pytest.mark.skip(reason="E2E tests skipped via SKIP_E2E_TESTS env var")
        for item in items:
            if "e2e" in item.nodeid.lower() or "lifecycle" in item.nodeid.lower():
                item.add_marker(skip_marker)


# ============================================================================
# Custom Assertions
# ============================================================================

def assert_inventory_decremented(
    initial_qty: int,
    final_qty: int,
    expected_decrement: int = 1,
) -> None:
    """
    Assert that inventory was decremented by the expected amount.

    Args:
        initial_qty: Starting inventory quantity
        final_qty: Ending inventory quantity
        expected_decrement: Expected decrease (default: 1)
    """
    actual_decrement = initial_qty - final_qty
    assert actual_decrement == expected_decrement, (
        f"Inventory not decremented correctly. "
        f"Initial: {initial_qty}, Final: {final_qty}, "
        f"Expected decrement: {expected_decrement}, "
        f"Actual decrement: {actual_decrement}"
    )
