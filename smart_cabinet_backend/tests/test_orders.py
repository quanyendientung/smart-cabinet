"""Tests for order management endpoints."""

import pytest
from fastapi.testclient import TestClient


class TestOrderCreate:
    """Tests for POST /api/v1/orders"""
    
    def test_create_order_success(self, client, auth_headers, test_device):
        """Test creating a new order."""
        response = client.post(
            "/api/v1/orders/",
            json={
                "order_number": "ORD-001",
                "patient_id": "patient-001",
                "patient_name": "John Doe",
                "medication_code": "MORPHINE10",
                "drug_name": "Morphine Sulfate",
                "dosage": "10mg",
                "route": "IV",
                "frequency": "Q4H",
                "prescribed_by": "Dr. Smith",
                "bin_id": "bin-01",
                "quantity_ordered": 10,
                "controlled_level": "none",
                "device_id": test_device.id,
            },
            headers=auth_headers,
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["order_number"] == "ORD-001"
        assert data["quantity_ordered"] == 10


class TestOrderList:
    """Tests for GET /api/v1/orders"""
    
    def test_list_orders(self, client, auth_headers):
        """Test listing orders."""
        response = client.get("/api/v1/orders/", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_list_orders_by_status(self, client, auth_headers):
        """Test filtering orders by status."""
        response = client.get(
            "/api/v1/orders/?status=pending",
            headers=auth_headers
        )
        
        assert response.status_code == 200


class TestOrderGet:
    """Tests for GET /api/v1/orders/{order_id}"""
    
    def test_get_order_not_found(self, client, auth_headers):
        """Test getting nonexistent order."""
        response = client.get(
            "/api/v1/orders/nonexistent-id",
            headers=auth_headers
        )
        
        assert response.status_code == 404


class TestOrderDispense:
    """Tests for PATCH /api/v1/orders/{order_id}/dispense"""
    
    def test_dispense_order_success(self, client, auth_headers, test_device):
        """Test dispensing from an order."""
        # Create order first
        create_response = client.post(
            "/api/v1/orders/",
            json={
                "order_number": "ORD-DISP-001",
                "patient_id": "patient-001",
                "patient_name": "Jane Doe",
                "medication_code": "IBUPROFEN400",
                "drug_name": "Ibuprofen",
                "quantity_ordered": 5,
                "controlled_level": "none",
                "device_id": test_device.id,
            },
            headers=auth_headers,
        )
        order_id = create_response.json()["id"]
        
        # Dispense
        response = client.patch(
            f"/api/v1/orders/{order_id}/dispense",
            json={"quantity": 2},
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"


class TestOrderForDevice:
    """Tests for GET /api/v1/orders/device/{device_id}"""
    
    def test_get_orders_for_device(self, client, auth_headers, test_device):
        """Test getting orders for a specific device."""
        response = client.get(
            f"/api/v1/orders/device/{test_device.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "orders" in data
        assert "lastSyncTime" in data
