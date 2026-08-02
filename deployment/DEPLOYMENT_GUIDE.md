# Smart Cabinet Deployment Guide

This document describes the deployment process for the Smart Cabinet system.

## Prerequisites

- Docker and Docker Compose
- PostgreSQL 15+
- Python 3.11+ (for local development)
- Node.js 20+ (for admin dashboard development)

## Repository Structure

```
Smart Cabinet/
├── smart_cabinet_backend/     # FastAPI backend
├── smart_cabinet_edge/        # Edge controller (Python/PySide6)
├── admin-dashboard/           # React admin dashboard
├── deployment/                 # Deployment configurations
└── .github/workflows/          # CI/CD pipelines
```

## Environment Variables

### Backend

```env
# Database
DATABASE_URL=postgresql://user:password@host:5432/smart_cabinet

# Security
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# CORS
CORS_ORIGINS=["http://localhost:3000", "https://admin.smartcabinet.com"]

# Optional: Redis for caching
REDIS_URL=redis://localhost:6379/0

# Debug
DEBUG=False
```

### Edge Controller

```env
# Backend connection
BACKEND_URL=https://api.smartcabinet.com

# Device
DEVICE_ID=CABINET-001

# Security
API_KEY=your-api-key

# Database
DATABASE_PATH=/var/lib/smart_cabinet/cabinet.db
```

## Docker Deployment

### Using Docker Compose

```bash
# Clone the repository
git clone https://github.com/your-org/smart-cabinet.git
cd smart-cabinet

# Copy environment file
cp .env.example .env
# Edit .env with your configuration

# Start all services
docker-compose up -d

# Check status
docker-compose ps
```

### Docker Compose Services

| Service | Port | Description |
|---------|------|-------------|
| backend | 8000 | FastAPI application |
| postgres | 5432 | PostgreSQL database |
| redis | 6379 | Redis cache (optional) |
| admin-dashboard | 80 | React dashboard (production) |

## Kubernetes Deployment

### Prerequisites

- Kubernetes 1.27+
- Helm 3.12+
- PostgreSQL operator or external PostgreSQL

### Quick Start

```bash
# Add Helm repository
helm repo add bitnami https://charts.bitnami.com/bitnami

# Install PostgreSQL
helm install postgresql bitnami/postgresql \
  --set postgresqlUsername=smartcabinet \
  --set postgresqlPassword=your-password \
  --set postgresqlDatabase=smart_cabinet

# Deploy backend
kubectl apply -f deployment/k8s/backend/

# Deploy with Helm
helm install smart-cabinet ./deployment/helm/smart-cabinet
```

## CI/CD Configuration

### Required GitHub Secrets

#### For Backend Workflow

| Secret | Description |
|--------|-------------|
| `DOCKERHUB_USERNAME` | Docker Hub username |
| `DOCKERHUB_TOKEN` | Docker Hub access token |
| `STAGING_HOST` | Staging server hostname |
| `STAGING_USER` | SSH user for staging |
| `STAGING_SSH_KEY` | SSH private key |
| `PRODUCTION_HOST` | Production server hostname |
| `PRODUCTION_USER` | SSH user for production |
| `PRODUCTION_SSH_KEY` | SSH private key |

#### For Admin Dashboard

| Secret | Description |
|--------|-------------|
| `AWS_ACCESS_KEY_ID` | AWS access key |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key |
| `AWS_REGION` | AWS region |
| `AWS_STAGING_BUCKET` | S3 bucket for staging |
| `AWS_PRODUCTION_BUCKET` | S3 bucket for production |

## Deployment Checklist

### Pre-deployment

- [ ] All tests passing
- [ ] Code reviewed and approved
- [ ] Security scan completed
- [ ] Database migrations reviewed
- [ ] Rollback plan prepared

### Staging Deployment

- [ ] Deploy to staging
- [ ] Run database migrations
- [ ] Verify health checks
- [ ] Smoke test critical endpoints
- [ ] Notify stakeholders

### Production Deployment

- [ ] Create production backup
- [ ] Deploy during maintenance window
- [ ] Monitor error rates
- [ ] Verify functionality
- [ ] Update documentation

## Monitoring

### Health Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /health` | Basic health check |
| `GET /health/live` | Kubernetes liveness probe |
| `GET /health/ready` | Kubernetes readiness probe |

### Metrics

The backend exposes Prometheus metrics at `/metrics` when running with `DEBUG=False`.

### Logging

Logs are sent to stdout in JSON format for container deployments:

```json
{
  "timestamp": "2026-08-02T10:00:00Z",
  "level": "INFO",
  "message": "Request completed",
  "method": "POST",
  "path": "/api/v1/dispense",
  "status": 200,
  "duration_ms": 45
}
```

## Troubleshooting

### Database Connection Issues

```bash
# Check database connectivity
kubectl exec -it deployment/backend -- nc -zv postgres 5432

# Check logs
kubectl logs -l app=backend -f
```

### Backend Not Starting

```bash
# Check migrations
kubectl exec -it deployment/backend -- alembic current

# Run migrations manually
kubectl exec -it deployment/backend -- alembic upgrade head
```

### Edge Controller Issues

```bash
# Check backend connectivity from edge
docker exec smart-cabinet-edge curl -f http://backend:8000/health

# View edge logs
docker logs smart-cabinet-edge
```

## Support

For issues, contact the development team or create a GitHub issue.
