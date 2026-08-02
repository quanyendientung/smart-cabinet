# Smart Cabinet Project

Intelligent Automated Medication Dispensing Cabinet (I-AMDC)

[![Backend CI](https://github.com/your-org/smart-cabinet/actions/workflows/backend.yml/badge.svg)](https://github.com/your-org/smart-cabinet/actions/workflows/backend.yml)
[![Edge CI](https://github.com/your-org/smart-cabinet/actions/workflows/edge.yml/badge.svg)](https://github.com/your-org/smart-cabinet/actions/workflows/edge.yml)
[![Dashboard CI](https://github.com/your-org/smart-cabinet/actions/workflows/admin-dashboard.yml/badge.svg)](https://github.com/your-org/smart-cabinet/actions/workflows/admin-dashboard.yml)
[![All CI](https://github.com/your-org/smart-cabinet/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/smart-cabinet/actions/workflows/ci.yml)

## Project Overview

The Smart Cabinet is a cyber-physical medical device system designed to automate medication storage, inventory management, user authentication, and controlled medication dispensing within hospital environments.

### Key Features

- **Multi-factor Authentication**: Face recognition + RFID + Password
- **Real-time Inventory**: Stock tracking with low-stock and expiration alerts
- **HIPAA Compliance**: Immutable audit logs with hash chain verification
- **Offline Operation**: Full functionality during network outages
- **HIS Integration**: Orders download and event upload

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Hospital Network                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │     HIS     │  │     EMR     │  │  Pharmacy   │         │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │
└─────────┼──────────────────┼─────────────────┼─────────────┘
          │                  │                 │
          └──────────────────┼─────────────────┘
                             │
                    ┌────────▼────────┐
                    │   FastAPI       │
                    │   Backend       │
                    │  (Python)       │
                    └────────┬────────┘
                             │
          ┌──────────────────┼──────────────────┐
          │                  │                  │
┌─────────▼─────────┐ ┌──────▼──────┐ ┌───────▼───────┐
│  Smart Cabinet 1  │ │ Cabinet 2   │ │  ... N        │
│  (Edge Python)    │ │             │ │               │
└───────────────────┘ └─────────────┘ └───────────────┘
```

## Project Structure

```
Smart Cabinet/
├── smart_cabinet_backend/    # FastAPI backend service
│   ├── app/
│   │   ├── api/v1/          # REST API endpoints
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   └── services/         # Business logic
│   ├── alembic/              # Database migrations
│   └── tests/               # Unit tests
│
├── smart_cabinet_edge/       # Edge controller
│   ├── domain/              # Domain entities
│   ├── application/         # Use cases
│   ├── hardware/            # Hardware abstraction layer
│   ├── ai/                  # Face recognition pipeline
│   └── ui/                  # PySide6 interface
│
├── admin-dashboard/          # React admin dashboard
│   └── src/
│       ├── components/       # Reusable components
│       ├── pages/            # Dashboard pages
│       └── services/        # API clients
│
├── deployment/               # Deployment configs
│   ├── docker-compose.yml
│   ├── k8s/                 # Kubernetes manifests
│   └── helm/                # Helm charts
│
└── docs/                    # Documentation
```

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Node.js 20+
- Docker (for containerized deployment)

### Backend Setup

```bash
cd smart_cabinet_backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your configuration

# Run migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload
```

### Edge Controller Setup

```bash
cd smart_cabinet_edge

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure
cp config/app.yaml.example config/app.yaml

# Run
python run_app.py
```

### Admin Dashboard Setup

```bash
cd admin-dashboard

# Install dependencies
npm install

# Start development server
npm run dev
```

## API Documentation

Once running, access the API documentation at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Testing

### Backend Tests

```bash
cd smart_cabinet_backend
pytest tests/ -v
```

### Edge Tests

```bash
cd smart_cabinet_edge
pytest tests/ -v
```

### Dashboard Tests

```bash
cd admin-dashboard
npm run test
```

## Deployment

See [DEPLOYMENT_GUIDE.md](deployment/DEPLOYMENT_GUIDE.md) for detailed deployment instructions.

### Quick Deploy with Docker

```bash
docker-compose up -d
```

## Documentation

- [Project Plan](PLAN.md)
- [Phase 1 Implementation Plan](docs/PHASE_1_IMPLEMENTATION_PLAN.md)
- [API Documentation](docs/API.md)
- [Implementation Status](docs/IMPLEMENTATION_STATUS.md)

## Security

This project implements HIPAA-compliant security controls:

- AES-256 encryption at rest
- TLS 1.3 for data in transit
- Multi-factor authentication
- Role-based access control (RBAC)
- Immutable audit logs with hash chain verification

## Contributing

1. Create a feature branch
2. Make your changes
3. Add tests
4. Submit a pull request

## License

Proprietary - All rights reserved

## Support

For issues or questions, please contact the development team.
