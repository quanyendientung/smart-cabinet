# Smart Cabinet Deployment Guide

This directory contains all deployment configurations for the Smart Cabinet system.

## Overview

```
deployment/
├── docker-compose.yml        # Full stack Docker Compose
├── Dockerfile.backend       # Backend production Dockerfile
├── Dockerfile.edge          # Edge development Dockerfile
├── deploy.sh               # Deployment script
├── .env.example            # Environment variables template
├── nginx/                  # Nginx reverse proxy config
├── prometheus/             # Prometheus metrics config
├── grafana/               # Grafana dashboards
├── kubernetes/            # Kubernetes manifests
└── .github/workflows/      # CI/CD pipelines
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Git

### 1. Clone and Configure

```bash
# Clone the repository
git clone <repository-url>
cd smart-cabinet

# Copy environment file
cd deployment
cp .env.example .env

# Edit .env with your values
nano .env
```

### 2. Deploy with Docker Compose

```bash
# Make deploy script executable
chmod +x deploy.sh

# Full deployment (builds, migrates, starts)
./deploy.sh deploy

# Or use docker-compose directly
docker compose up -d
```

### 3. Verify Deployment

```bash
# Check service status
./deploy.sh status

# View logs
./deploy.sh logs backend

# Check health
curl http://localhost:8000/health
```

## Services

| Service | Port | Description |
|---------|------|-------------|
| Backend API | 8000 | FastAPI backend |
| PostgreSQL | 5432 | Database |
| Redis | 6379 | Cache |
| Nginx | 80/443 | Reverse proxy |
| Prometheus | 9090 | Metrics |
| Grafana | 3000 | Dashboards |

## Kubernetes Deployment

For production Kubernetes deployment:

```bash
# Apply all manifests
kubectl apply -f kubernetes/

# Check status
kubectl -n smartcabinet get pods
```

## CI/CD

The GitHub Actions pipeline automatically:
1. Runs tests on every push
2. Builds Docker images
3. Deploys to staging (develop branch)
4. Deploys to production (version tags)

## Monitoring

Access Grafana dashboards:
- URL: http://localhost:3000
- Username: admin
- Password: (from .env)

## Backup & Restore

```bash
# Backup database
./deploy.sh backup

# Restore database
./deploy.sh restore backups/db_backup_YYYYMMDD_HHMMSS.sql.gz
```

## Troubleshooting

### Database Connection Issues

```bash
# Check postgres logs
docker compose logs postgres

# Verify connection
docker compose exec postgres psql -U postgres -d smartcabinet
```

### Backend Issues

```bash
# Check backend logs
docker compose logs backend

# Rebuild backend
docker compose build backend
docker compose up -d backend
```

## Security Notes

⚠️ **Important**: Before production deployment:

1. Change all default passwords in `.env`
2. Generate a new `SECRET_KEY`
3. Configure SSL certificates in nginx
4. Update CORS origins
5. Enable authentication in Grafana
