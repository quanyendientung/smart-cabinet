# Smart Cabinet API Documentation

Comprehensive API documentation for the Smart Cabinet Medication Management System.

## Documentation Files

| File | Description |
|------|-------------|
| [API.md](API.md) | Complete API reference with examples |
| [openapi.json](openapi.json) | OpenAPI 3.0 specification |
| [SmartCabinet-API.postman_collection.json](SmartCabinet-API.postman_collection.json) | Postman collection |

## Quick Start

### View OpenAPI Spec

1. Open [Swagger Editor](https://editor.swagger.io/)
2. Paste contents of `openapi.json`
3. Explore interactive API documentation

### Import Postman Collection

1. Open Postman
2. Click Import
3. Select `SmartCabinet-API.postman_collection.json`
4. Set collection variable `baseUrl` to your API URL

## API Base URL

```
Production:  https://api.smartcabinet.local/api/v1
Staging:     https://staging.smartcabinet.local/api/v1
Development: http://localhost:8000/api/v1
```

## Authentication

All endpoints require Bearer token authentication:

```bash
curl http://localhost:8000/api/v1/users/me \
  -H "Authorization: Bearer <token>"
```

## Quick Examples

### Login

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=nurse001&password=SecurePass123!"
```

### Get Orders

```bash
curl http://localhost:8000/api/v1/orders/active \
  -H "Authorization: Bearer <token>"
```

### Start Dispense

```bash
curl -X POST http://localhost:8000/api/v1/dispense/start \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"order_id": "xxx", "quantity": 5}'
```

## Documentation Links

- [Swagger UI](http://localhost:8000/docs) - Interactive API documentation
- [ReDoc](http://localhost:8000/redoc) - Alternative documentation viewer
- [Health Check](http://localhost:8000/api/v1/health) - API status

## Support

- Email: api-support@smartcabinet.local
- Documentation: https://docs.smartcabinet.local
