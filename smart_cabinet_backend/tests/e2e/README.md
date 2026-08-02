# E2E Integration Tests

End-to-end integration tests for the Smart Cabinet system, validating the complete clinical dispensing lifecycle from edge device boot through backend communication.

## Test Coverage

| Phase | Description | Test Class |
|-------|-------------|------------|
| 1 | Edge Boot & Authentication | `TestEdgeBootSequence` |
| 2 | Telemetry Establishment | `TestTelemetryEstablishment` |
| 3 | Dual-Factor Authorization | `TestDualFactorAuthentication` |
| 4 | Hardware Actuation | `TestHardwareActuation` |
| 5 | Dispense & Inventory | `TestDispenseAndInventory` |

## Prerequisites

1. **Backend running** on `http://localhost:8000`
2. **Database seeded** with E2E test data
3. **Python dependencies** installed

```bash
cd smart_cabinet_backend
pip install -r requirements.txt
pip install -r requirements-test.txt
```

## Quick Start

### 1. Start the Backend

```bash
cd smart_cabinet_backend
uvicorn app.main:app --reload
```

### 2. Seed the Database

```bash
python scripts/seed_e2e_db.py
```

### 3. Run Tests

```bash
# Run all E2E tests
pytest tests/e2e/test_edge_lifecycle.py -v -s

# Run specific test class
pytest tests/e2e/test_edge_lifecycle.py::TestEdgeBootSequence -v

# Run full lifecycle test only
pytest tests/e2e/test_edge_lifecycle.py::test_full_clinical_dispensing_lifecycle -v -s
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `TEST_BASE_URL` | `http://localhost:8000` | Backend HTTP URL |
| `TEST_WS_URL` | `ws://localhost:8000` | Backend WebSocket URL |
| `TEST_DEVICE_ID` | `CABINET_TEST_001` | Test device identifier |
| `TEST_NURSE_RFID` | `RFID_NURSE_999` | Test nurse RFID |
| `TEST_DRUG_CODE` | `OXYCODONE5` | Test medication code |

## CI/CD Integration

The E2E tests run automatically in GitHub Actions after the `test` job completes:

```yaml
e2e-integration:
  needs: [test]
  # ... PostgreSQL service, migrations, seeding, tests
```

See `.github/workflows/backend.yml` for the complete CI configuration.

## Test Data

The E2E tests require the following entities:

| Entity | ID | Purpose |
|--------|-----|---------|
| Device | `CABINET_TEST_001` | Simulated edge cabinet |
| Medication | `OXYCODONE5` | Test controlled substance |
| Inventory | `e2e-inv-001` | Stock for dispensing |
| Order | `E2E-ORDER-001` | Pre-created test order |
| User | `test_nurse` | Nursing staff account |

All test data is created by `scripts/seed_e2e_db.py`.

## Troubleshooting

### Backend not responding
```bash
# Check if server is running
curl http://localhost:8000/docs

# Check server logs
tail -f smart_cabinet_backend/server.log
```

### Database connection errors
```bash
# Verify PostgreSQL is running
pg_isready -h localhost -p 5432

# Check database exists
psql -U postgres -c "\l"
```

### WebSocket connection failures
```bash
# Check WebSocket endpoint
wscat -c ws://localhost:8000/api/v1/ws/devices/CABINET_TEST_001
```
