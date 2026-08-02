# FHIR/HIS Integration Module

## Overview

This module provides integration with Hospital Information Systems (HIS) using:
- **FHIR R4** - Modern healthcare interoperability standard
- **HL7 v2** - Legacy healthcare messaging (for backward compatibility)

## Features

### FHIR R4 Support
- Patient resource management
- MedicationRequest (Orders)
- MedicationDispense
- AuditEvent logging
- Real-time subscriptions

### HL7 v2 Support
- ADT (Admit/Discharge/Transfer) messages
- ORM (Order) messages
- ORU (Observation Result) messages

### HIS Integration
- Bidirectional order synchronization
- Patient enrollment/unenrollment
- Real-time updates via webhooks
- Message queuing for reliability

## Quick Start

```bash
# Configure integration
export HIS_BASE_URL=https://his.hospital.local
export FHIR_BASE_URL=https://his.hospital.local/fhir
export HL7_PORT=2575

# Run integration service
python -m integration.his_service
```

## FHIR API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/fhir/Patient` | GET, POST | Patient operations |
| `/fhir/MedicationRequest` | GET, POST | Order operations |
| `/fhir/MedicationDispense` | GET, POST | Dispense records |
| `/fhir/Subscription` | GET, POST | Real-time subscriptions |

## Configuration

See `config.yaml` for all configuration options.

## Testing

```bash
# Test FHIR client
python -m pytest tests/integration/fhir/test_client.py -v

# Test HL7 parser
python -m pytest tests/integration/hl7/test_parser.py -v

# Integration test
python -m pytest tests/integration/test_his_sync.py -v
```
