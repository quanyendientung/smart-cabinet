"""Unit tests for backend API client."""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import aiohttp

from infrastructure.api.backend_client import (
    APIResponse,
    BackendAPIClient,
    BackendAPIError,
    CircuitBreakerOpenError,
    CircuitState,
    RetryConfig,
    CircuitBreaker,
    CircuitBreakerConfig,
)


class TestCircuitBreaker:
    def test_initial_state_is_closed(self):
        cb = CircuitBreaker()
        assert cb.state == CircuitState.CLOSED

    def test_closed_state_allows_execution(self):
        cb = CircuitBreaker()
        assert cb.can_execute() is True

    def test_opens_after_threshold_failures(self):
        config = CircuitBreakerConfig(failure_threshold=3)
        cb = CircuitBreaker(config=config)
        for _ in range(3):
            cb.record_failure()
        assert cb.state == CircuitState.OPEN
        assert cb.can_execute() is False

    def test_success_resets_failure_count(self):
        cb = CircuitBreaker(failure_count=2)
        cb.record_success()
        assert cb.failure_count == 0
        assert cb.state == CircuitState.CLOSED


class TestAPIResponse:
    def test_success_response(self):
        response = APIResponse(
            status_code=200,
            data={"result": "ok"},
            headers={"Content-Type": "application/json"},
            is_success=True,
        )
        assert response.is_success is True
        assert response.status_code == 200

    def test_error_response(self):
        response = APIResponse(
            status_code=500,
            data=None,
            headers={},
            is_success=False,
            error_message="Server Error",
        )
        assert response.is_success is False
        assert response.error_message == "Server Error"


class TestBackendAPIClient:
    @pytest.fixture
    def client(self):
        return BackendAPIClient(
            base_url="http://localhost:8080",
            api_key="test-key",
            timeout=10.0,
        )

    def test_initialization(self, client):
        assert client.base_url == "http://localhost:8080"
        assert client.api_key == "test-key"
        assert client.timeout.total == 10.0

    def test_get_headers(self, client):
        headers = client._get_headers()
        assert headers["Content-Type"] == "application/json"
        assert headers["X-API-Key"] == "test-key"

    def test_get_headers_with_additional(self, client):
        headers = client._get_headers({"X-Custom": "value"})
        assert headers["X-Custom"] == "value"
        assert headers["X-API-Key"] == "test-key"

    @pytest.mark.asyncio
    async def test_circuit_state_check(self, client):
        assert client.get_circuit_state() == CircuitState.CLOSED
        assert client.get_failure_count() == 0


class TestCircuitBreakerConfig:
    def test_default_config(self):
        config = CircuitBreakerConfig()
        assert config.failure_threshold == 5
        assert config.recovery_timeout == 60.0
        assert config.half_open_max_calls == 3

    def test_custom_config(self):
        config = CircuitBreakerConfig(
            failure_threshold=10,
            recovery_timeout=120.0,
            half_open_max_calls=5,
        )
        assert config.failure_threshold == 10
        assert config.recovery_timeout == 120.0
        assert config.half_open_max_calls == 5


class TestRetryConfig:
    def test_default_retry_config(self):
        config = RetryConfig()
        assert config.max_attempts == 3
        assert config.base_delay == 1.0
        assert config.max_delay == 30.0
        assert config.exponential_base == 2.0

    def test_custom_retry_config(self):
        config = RetryConfig(max_attempts=5, base_delay=2.0, max_delay=60.0)
        assert config.max_attempts == 5
        assert config.base_delay == 2.0
        assert config.max_delay == 60.0
