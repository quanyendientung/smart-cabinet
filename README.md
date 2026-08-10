# Smart Cabinet Project

Intelligent Automated Medication Dispensing Cabinet (I-AMDC)

[![Backend CI](https://github.com/your-org/smart-cabinet/actions/workflows/backend.yml/badge.svg)](https://github.com/your-org/smart-cabinet/actions/workflows/backend.yml)
[![Edge CI](https://github.com/your-org/smart-cabinet/actions/workflows/edge.yml/badge.svg)](https://github.com/your-org/smart-cabinet/actions/workflows/edge.yml)
[![Dashboard CI](https://github.com/your-org/smart-cabinet/actions/workflows/admin-dashboard.yml/badge.svg)](https://github.com/your-org/smart-cabinet/actions/workflows/admin-dashboard.yml)
[![All CI](https://github.com/your-org/smart-cabinet/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/smart-cabinet/actions/workflows/ci.yml)

## Project Overview

The Smart Cabinet is a cyber-physical medical device system that automates
medication storage, inventory, user authentication, and controlled-substance
dispensing inside hospital environments. It is designed for HIPAA-compliant
operation with full traceability of every dispense event.

### Key Features

- **Multi-factor Authentication** - TOTP authenticator codes, RFID badges,
  and per-user passwords; biometric face recognition on the edge device.
- **Two-Person Rule** - controlled substances require two authorised
  staff within a configurable time window (server-enforced).
- **Real-time Inventory** - stock tracking with low-stock and expiration
  alerts exposed to the FastAPI backend and admin dashboard.
- **Offline Operation** - the edge controller continues to dispense
  during network outages and replays events when the backend is reachable.
- **HIS / FHIR Integration** - REST + HL7 v2 sync to existing hospital
  information systems via the `integration/` module.
- **HIPAA Audit Trail** - every event is persisted to the `audit_logs`
  table with server-side indexing for compliance reporting.

## Repository Layout

```
Smart Cabinet/
├── smart_cabinet_backend/    FastAPI backend (Python 3.11)
│   ├── app/
│   │   ├── api/v1/           REST endpoints (auth, users, devices, dispense, …)
│   │   ├── core/             security, deps, config, RBAC
│   │   ├── models/           SQLAlchemy models
│   │   ├── schemas/          Pydantic request / response schemas
│   │   └── services/         business logic (mfa, audit, reports)
│   ├── alembic/              database migrations (001 -> 005)
│   └── tests/                pytest suite
│
├── admin-dashboard/          React + Vite admin console
│   └── src/
│       ├── pages/            one component per route (Dashboard, Users, …)
│       ├── components/       Layout, Sidebar, Header
│       ├── lib/api.ts        typed axios client with 401 → refresh → retry
│       └── store/            Zustand state (persisted to localStorage)
│
├── clinical_cabinet_app/     Flutter mobile app for nursing staff
│   └── lib/
│       ├── features/auth     login, providers, secure storage
│       ├── features/inventory  stock list + summary tiles
│       ├── features/dispense   dispense workflow
│       └── features/mfa        TOTP setup screen
│
├── edge/                     IoT edge controller (Python)
│   ├── src/
│   │   ├── hal/              hardware abstraction (GPIO, I2C, RFID, TPM)
│   │   ├── ai/               ONNX inference (face, drug classifier)
│   │   ├── domain/           clinical workflow rules
│   │   └── main.py           edge runtime + dispense state machine
│   ├── scripts/              model downloader, TPM provisioning
│   └── tests/                hardware & workflow integration tests
│
├── integration/              FHIR / HL7 integration adapters
│   ├── fhir/                R4 client + endpoints
│   └── hl7/                 v2.x parser
│
├── deployment/               ops configs
│   ├── docker-compose.yml    Postgres, Redis, Backend, Nginx, Prometheus, Grafana
│   ├── Dockerfile.backend    multi-stage production build
│   ├── Dockerfile.edge       dev/CI image (provisions mock ONNX)
│   ├── kubernetes/           namespace + backend, postgres, redis, edge, monitoring, ingress
│   ├── nginx/                TLS-terminating reverse proxy
│   ├── prometheus/           scrape configs
│   ├── grafana/              provisioned dashboards
│   └── .env.example          full env var reference
│
├── performance-testing/      k6 load profiles
├── security/                 middleware (headers, rate limit, MFA, audit logger)
├── docs/                     API docs, implementation status, phase plan
└── PLAN.md / System Design / Volume 0-3  design documents
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Hospital Network                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │     HIS     │  │     EMR     │  │  Pharmacy   │         │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │
└─────────┼──────────────────┼─────────────────┼───────────────┘
          │                  │                 │
          └──────────────────┼─────────────────┘
                             │
                  ┌──────────▼──────────┐
                  │   FastAPI Backend   │
                  │  (smart_cabinet_    │
                  │       backend)      │
                  └──┬──────────────┬───┘
                     │              │
       ┌─────────────▼───┐   ┌──────▼────────┐
       │   PostgreSQL    │   │     Redis     │
       └─────────────────┘   └───────────────┘
                     │
            ┌────────▼─────────┐
            │   Edge Cabinet   │  ← smart cabinet device
            │  (edge/) + AI    │
            │  + GPIO / RFID   │
            └──────────────────┘
```

The mobile app (`mobile app`) and admin dashboard (`admin-dashboard`) talk
to the FastAPI backend over HTTPS.

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Node.js 20+
- Flutter 3.x (for the nursing mobile app)
- Docker + Docker Compose (recommended for full-stack dev)

### Backend

```bash
cd smart_cabinet_backend

# Create venv
python -m venv .venv
.venv\Scripts\activate         # Windows
# source .venv/bin/activate    # Linux/macOS

# Install
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env - SECRET_KEY must be 32+ chars and not match a placeholder.
# Generate one with: python -c "import secrets; print(secrets.token_urlsafe(64))"

# Migrate
alembic upgrade head

# Run (development)
uvicorn app.main:app --reload
```

Visit <http://localhost:8000/docs> for the OpenAPI / Swagger UI.

### Admin Dashboard

```bash
cd admin-dashboard
npm install
npm run dev
# Open http://localhost:5173
```

Configure the API base URL via `VITE_API_URL` (defaults to
`http://localhost:8000`).

### Mobile App

```bash
cd clinical_cabinet_app
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

(`10.0.2.2` is the Android emulator's loopback to the host. Use your
machine's LAN IP for physical devices.)

### Edge Controller

```bash
cd edge
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# Provision ONNX models (downloads from URLs, or writes mock files)
python scripts/download_models.py --model-dir ./models

# Run
PYTHONPATH=src python -m src.main
```

The edge controller falls back to mock hardware and degraded AI mode
when models are missing, so the unit tests and CI smoke runs don't
require physical peripherals.

### Full Stack with Docker

```bash
cd deployment
cp .env.example .env
# Edit .env, then:
docker compose up -d
```

The compose file ships PostgreSQL, Redis, the backend, Nginx,
Prometheus, and Grafana. The edge service is opt-in via the `edge`
profile (`docker compose --profile edge up -d edge`).

## Testing

```bash
# Backend
cd smart_cabinet_backend && pytest tests/ -v

# Edge
cd edge && pytest tests/ -v

# Dashboard
cd admin-dashboard && npm run build && npx tsc --noEmit
```

## Security

This project implements HIPAA-grade controls:

- **JWT auth** with rotating refresh, server-side blacklist on logout
- **TOTP MFA** (RFC 6238 via `pyotp`) with one-time backup codes
- **Per-device shared secrets** hashed with bcrypt at provisioning
- **RBAC** (`app/core/permissions.py`) covering nurse / doctor /
  pharmacist / administrator roles
- **Audit logging** of every authentication, dispense, and admin event
- **Security middleware** in `security/` (security headers, rate
  limiting, WAF config)
- **TLS 1.3** for data in transit (terminate at Nginx / ingress)

See [`security/SECURITY_POLICY.md`](security/SECURITY_POLICY.md) and
[`security/HIPAA_COMPLIANCE_CHECKLIST.md`](security/HIPAA_COMPLIANCE_CHECKLIST.md)
for the full controls catalogue.

## Documentation

- [API Reference](docs/API.md)
- [Implementation Status](docs/IMPLEMENTATION_STATUS.md)
- [Phase 1 Plan](docs/PHASE_1_IMPLEMENTATION_PLAN.md)
- [System Design](System%20Design%20Documentation.md)
- [Product Engineering Specification](Volume%200%20-%20Product%20Engineering%20Specification%20(PES).md)
- [Architecture Design (Vol 1)](Volume%201%20-%20System%20Architecture%20Design.md)
- [Deployment Guide](deployment/DEPLOYMENT_GUIDE.md)

## Contributing

1. Create a feature branch (`git checkout -b feat/<short-name>`)
2. Make your changes and add tests
3. Run the full test suite locally
4. Submit a pull request

## License

Proprietary - All rights reserved.

## Support

For issues or questions, please contact the development team.