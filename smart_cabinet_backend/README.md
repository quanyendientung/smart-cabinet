# Smart Cabinet Backend

FastAPI-based backend service for the Smart Cabinet medication dispensing system.

## Technology Stack

- **Framework**: FastAPI 0.104+
- **Database**: PostgreSQL 15+ with SQLAlchemy 2.0
- **Authentication**: JWT with python-jose
- **Migrations**: Alembic
- **Testing**: pytest, pytest-asyncio
- **Container**: Docker & Docker Compose

## Project Structure

```
smart_cabinet_backend/
├── app/
│   ├── api/v1/          # API endpoints
│   ├── core/            # Configuration, security, logging
│   ├── models/          # SQLAlchemy models
│   ├── schemas/         # Pydantic schemas
│   ├── services/        # Business logic
│   └── main.py          # Application entry
├── alembic/             # Database migrations
├── tests/               # Unit and integration tests
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

## Quick Start

### Using Docker

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f api

# Stop services
docker-compose down
```

### Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
.\venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your settings

# Run database migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

## API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI JSON: http://localhost:8000/openapi.json

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL connection string | postgresql://postgres:postgres@localhost:5432/smart_cabinet |
| SECRET_KEY | JWT signing key | - |
| ALGORITHM | JWT algorithm | HS256 |
| ACCESS_TOKEN_EXPIRE_MINUTES | Token expiration | 30 |
| API_HOST | Server host | 0.0.0.0 |
| API_PORT | Server port | 8000 |
| DEBUG | Enable debug mode | false |

## License

Proprietary - All rights reserved
