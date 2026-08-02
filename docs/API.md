# Smart Cabinet API Documentation

Complete API reference for the Smart Cabinet Medication Management System.

## Table of Contents

- [Overview](#overview)
- [Authentication](#authentication)
- [Endpoints](#endpoints)
- [Error Handling](#error-handling)
- [Rate Limiting](#rate-limiting)
- [WebSocket](#websocket)
- [Examples](#examples)

---

## Overview

The Smart Cabinet API is a RESTful API that provides comprehensive endpoints for managing medication dispensing, patient enrollment, inventory control, and audit logging in healthcare facilities.

### Base URL

```
Production:  https://api.smartcabinet.local/api/v1
Staging:     https://staging.smartcabinet.local/api/v1
Development: http://localhost:8000/api/v1
```

### Content Type

All requests and responses use JSON:

```
Content-Type: application/json
```

---

## Authentication

### Login

Authenticate with username and password to receive an access token.

**Endpoint:** `POST /auth/login`

**Content-Type:** `application/x-www-form-urlencoded`

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=nurse001&password=SecurePass123!"
```

**Response:**

```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "Bearer",
    "expires_in": 3600,
    "user": {
      "id": "uuid",
      "username": "nurse001",
      "full_name": "John Smith",
      "role": "nurse"
    }
  }
}
```

### Using the Token

Include the access token in the `Authorization` header:

```bash
curl http://localhost:8000/api/v1/users/me \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

### Refreshing Tokens

```bash
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Authorization: Bearer <refresh_token>"
```

### Logout

```bash
curl -X POST http://localhost:8000/api/v1/auth/logout \
  -H "Authorization: Bearer <access_token>"
```

---

## Endpoints

### Users

#### Get Current User

```bash
GET /users/me
```

```bash
curl http://localhost:8000/api/v1/users/me \
  -H "Authorization: Bearer <token>"
```

**Response:**

```json
{
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "username": "nurse001",
    "employee_code": "EMP001",
    "email": "nurse@hospital.local",
    "full_name": "John Smith",
    "role": "nurse",
    "status": "active",
    "department": "Emergency",
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-15T10:30:00Z"
  }
}
```

#### List Users (Admin)

```bash
GET /users?page=1&limit=20&role=nurse&status=active
```

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| page | int | Page number (default: 1) |
| limit | int | Items per page (default: 20, max: 100) |
| role | string | Filter by role |
| status | string | Filter by status |
| search | string | Search by name/username |

---

### Orders

#### Create Order

```bash
POST /orders
```

```bash
curl -X POST http://localhost:8000/api/v1/orders \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "order_number": "ORD-2024-001",
    "patient_id": "PAT001",
    "patient_name": "Jane Doe",
    "drug_code": "MED001",
    "drug_name": "Acetaminophen 500mg",
    "quantity_ordered": 30,
    "controlled_level": "none",
    "priority": "normal",
    "instructions": "Take 1 tablet every 6 hours as needed",
    "prescriber": "Dr. Smith"
  }'
```

**Response:**

```json
{
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440001",
    "order_number": "ORD-2024-001",
    "patient_id": "PAT001",
    "patient_name": "Jane Doe",
    "drug_code": "MED001",
    "drug_name": "Acetaminophen 500mg",
    "quantity_ordered": 30,
    "quantity_dispensed": 0,
    "controlled_level": "none",
    "status": "pending",
    "priority": "normal",
    "created_by": "nurse001",
    "created_at": "2024-01-15T14:30:00Z"
  }
}
```

#### List Orders

```bash
GET /orders?status=pending&priority=urgent&page=1&limit=20
```

**Status Values:** `pending`, `in_progress`, `dispensed`, `partially_dispensed`, `cancelled`, `expired`

**Priority Values:** `normal`, `urgent`, `stat`

#### Get Active Orders

```bash
GET /orders/active
```

Returns all pending and in-progress orders.

#### Get Urgent Orders

```bash
GET /orders/urgent
```

Returns all urgent and STAT priority orders.

#### Get Order Statistics

```bash
GET /orders/stats
```

**Response:**

```json
{
  "data": {
    "pending": 15,
    "in_progress": 3,
    "dispensed": 142,
    "urgent": 5,
    "stat": 2,
    "total_today": 45
  }
}
```

---

### Dispense

#### Start Dispense

```bash
POST /dispense/start
```

```bash
curl -X POST http://localhost:8000/api/v1/dispense/start \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "order_id": "550e8400-e29b-41d4-a716-446655440001",
    "quantity": 10
  }'
```

**Response:**

```json
{
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440002",
    "order_id": "550e8400-e29b-41d4-a716-446655440001",
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "user_name": "John Smith",
    "quantity": 10,
    "status": "in_progress",
    "two_person_verified": false,
    "started_at": "2024-01-15T14:35:00Z"
  }
}
```

#### Complete Dispense

```bash
POST /dispense/complete/{dispenseId}
```

```bash
curl -X POST http://localhost:8000/api/v1/dispense/complete/550e8400-e29b-41d4-a716-446655440002 \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "actual_quantity": 10,
    "notes": "Dispensed successfully"
  }'
```

#### Two-Person Verification

For controlled substances, a second verifier is required:

```bash
POST /dispense/two-person-verify/{dispenseId}
```

```bash
curl -X POST http://localhost:8000/api/v1/dispense/two-person-verify/550e8400-e29b-41d4-a716-446655440002 \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "verifier_id": "550e8400-e29b-41d4-a716-446655440010"
  }'
```

#### Get Pending Verifications

```bash
GET /dispense/pending-verification
```

---

### Patients

#### Enroll Patient

```bash
POST /patients
```

```bash
curl -X POST http://localhost:8000/api/v1/patients \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "PAT001",
    "patient_name": "Jane Doe",
    "date_of_birth": "1990-01-15",
    "gender": "F",
    "allergies": ["Penicillin", "Sulfa"],
    "conditions": ["Diabetes Type 2"],
    "device_id": "550e8400-e29b-41d4-a716-446655440020"
  }'
```

#### Get Patient

```bash
GET /patients/{patientId}
```

#### List Patients

```bash
GET /patients?search=Jane&page=1&limit=20
```

---

### Inventory

#### List Inventory

```bash
GET /inventory?status=low_stock&device_id=xxx
```

**Status Values:** `in_stock`, `low_stock`, `out_of_stock`, `expired`

---

### Devices

#### Register Device

```bash
POST /devices
```

```bash
curl -X POST http://localhost:8000/api/v1/devices \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "device_name": "Cabinet-A1",
    "device_type": "medication_cabinet",
    "location": "Ward A - Room 101",
    "bin_count": 20,
    "max_weight_per_bin": 5000
  }'
```

#### List Devices

```bash
GET /devices?status=active
```

#### Get Device

```bash
GET /devices/{deviceId}
```

---

### Sync

#### Upload Sync Data

```bash
POST /sync/upload
```

```bash
curl -X POST http://localhost:8000/api/v1/sync/upload \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "device_id": "550e8400-e29b-41d4-a716-446655440020",
    "timestamp": "2024-01-15T14:40:00Z",
    "events": [
      {
        "event_type": "weight_check",
        "bin_id": "BIN-01",
        "expected_weight": 500,
        "actual_weight": 495
      }
    ]
  }'
```

---

### Audit

#### List Audit Events

```bash
GET /audit?event_type=dispense_completed&user_id=xxx&start_date=2024-01-01&end_date=2024-01-15
```

**Event Types:**
- `login`, `logout`
- `order_created`, `order_updated`, `order_cancelled`
- `dispense_started`, `dispense_completed`, `dispense_cancelled`
- `patient_enrolled`
- `inventory_check`
- `sync_completed`
- `two_person_verification`

---

### Health

#### Health Check

```bash
GET /health
```

```bash
curl http://localhost:8000/api/v1/health
```

**Response:**

```json
{
  "data": {
    "status": "healthy",
    "timestamp": "2024-01-15T14:45:00Z",
    "services": {
      "database": "up",
      "redis": "up"
    },
    "version": "1.0.0"
  }
}
```

---

## Error Handling

### Error Response Format

```json
{
  "code": "VALIDATION_ERROR",
  "message": "Invalid request parameters",
  "details": {
    "quantity": ["Must be greater than 0"],
    "drug_code": ["Required field"]
  }
}
```

### HTTP Status Codes

| Code | Description | Common Causes |
|------|-------------|---------------|
| 400 | Bad Request | Invalid JSON, missing required fields |
| 401 | Unauthorized | Invalid token, token expired |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource doesn't exist |
| 409 | Conflict | Duplicate resource |
| 422 | Validation Error | Invalid field values |
| 429 | Too Many Requests | Rate limited |
| 500 | Server Error | Internal error |

---

## Rate Limiting

- **General:** 1000 requests per minute per user
- **Write Operations:** 100 requests per minute
- **Authentication:** 10 requests per minute per IP

Rate limit headers:

```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1705334400
```

---

## WebSocket

Connect to real-time updates via WebSocket:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws?token=<access_token>');

// Listen for events
ws.on('order:new', (data) => {
  console.log('New order:', data);
});

ws.on('dispense:completed', (data) => {
  console.log('Dispense completed:', data);
});

// Send events
ws.emit('ping');
```

### Events

**Server → Client:**

| Event | Description |
|-------|-------------|
| `order:new` | New order created |
| `order:updated` | Order status changed |
| `order:cancelled` | Order cancelled |
| `dispense:started` | Dispense started |
| `dispense:completed` | Dispense completed |
| `device:sync` | Device sync completed |
| `alert:critical` | Critical alert triggered |
| `notification` | General notification |

**Client → Server:**

| Event | Description |
|-------|-------------|
| `ping` | Keep-alive |
| `sync:request` | Request data sync |

---

## Examples

### Complete Dispense Workflow

```bash
# 1. Login
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=nurse001&password=SecurePass123!" | jq -r '.data.access_token')

# 2. Get active orders
curl http://localhost:8000/api/v1/orders/active \
  -H "Authorization: Bearer $TOKEN"

# 3. Start dispense
DISPENSE=$(curl -s -X POST http://localhost:8000/api/v1/dispense/start \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"order_id": "xxx", "quantity": 5}')

DISPENSE_ID=$(echo $DISPENSE | jq -r '.data.id')

# 4. Complete dispense
curl -X POST "http://localhost:8000/api/v1/dispense/complete/$DISPENSE_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"actual_quantity": 5}'

# 5. Check audit
curl "http://localhost:8000/api/v1/audit?order_id=xxx" \
  -H "Authorization: Bearer $TOKEN"
```

### Python Example

```python
import requests

BASE_URL = "http://localhost:8000/api/v1"

# Login
response = requests.post(
    f"{BASE_URL}/auth/login",
    data={"username": "nurse001", "password": "SecurePass123!"},
    headers={"Content-Type": "application/x-www-form-urlencoded"}
)
token = response.json()["data"]["access_token"]

# Get orders
response = requests.get(
    f"{BASE_URL}/orders/active",
    headers={"Authorization": f"Bearer {token}"}
)
orders = response.json()["data"]

# Start dispense
response = requests.post(
    f"{BASE_URL}/dispense/start",
    json={"order_id": orders[0]["id"], "quantity": 5},
    headers={"Authorization": f"Bearer {token}"}
)
dispense_id = response.json()["data"]["id"]

# Complete dispense
response = requests.post(
    f"{BASE_URL}/dispense/complete/{dispense_id}",
    json={"actual_quantity": 5},
    headers={"Authorization": f"Bearer {token}"}
)
```

### JavaScript Example

```javascript
const API_BASE = 'http://localhost:8000/api/v1';

async function login(username, password) {
  const response = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: `username=${username}&password=${password}`
  });
  const data = await response.json();
  return data.data.access_token;
}

async function getOrders(token) {
  const response = await fetch(`${API_BASE}/orders/active`, {
    headers: { 'Authorization': `Bearer ${token}` }
  });
  const data = await response.json();
  return data.data;
}

async function dispense(token, orderId, quantity) {
  // Start
  let response = await fetch(`${API_BASE}/dispense/start`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ order_id: orderId, quantity })
  });
  let { data: dispense } = await response.json();

  // Complete
  response = await fetch(`${API_BASE}/dispense/complete/${dispense.id}`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ actual_quantity: quantity })
  });
  return response.json();
}
```

---

## SDKs

### Python

```bash
pip install smart-cabinet-sdk
```

```python
from smart_cabinet import SmartCabinetClient

client = SmartCabinetClient("http://localhost:8000/api/v1")
client.login("nurse001", "password")

orders = client.orders.get_active()
dispense = client.dispense.start(orders[0].id, quantity=5)
client.dispense.complete(dispense.id, actual_quantity=5)
```

---

## Support

- **Email:** api-support@smartcabinet.local
- **Documentation:** https://docs.smartcabinet.local
- **Status:** https://status.smartcabinet.local
