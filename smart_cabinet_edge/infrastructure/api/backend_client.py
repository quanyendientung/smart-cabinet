"""Backend API client with retry, timeout, and circuit breaker."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, TypeVar

import aiohttp

from domain.enums.system_state import SystemState


class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


T = TypeVar("T")


@dataclass
class RetryConfig:
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 30.0
    exponential_base: float = 2.0


@dataclass
class CircuitBreakerConfig:
    failure_threshold: int = 5
    recovery_timeout: float = 60.0
    half_open_max_calls: int = 3


@dataclass
class CircuitBreaker:
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    last_failure_time: float = field(default_factory=time.time)
    half_open_calls: int = 0

    config: CircuitBreakerConfig = field(default_factory=CircuitBreakerConfig)

    def record_success(self) -> None:
        self.failure_count = 0
        self.state = CircuitState.CLOSED

    def record_failure(self) -> None:
        self.failure_count += 1
        if self.failure_count >= self.config.failure_threshold:
            self.state = CircuitState.OPEN
            self.last_failure_time = time.time()

    def can_execute(self) -> bool:
        if self.state == CircuitState.CLOSED:
            return True
        elif self.state == CircuitState.OPEN:
            if time.time() - self.last_failure_time >= self.config.recovery_timeout:
                self.state = CircuitState.HALF_OPEN
                self.half_open_calls = 0
                return True
            return False
        else:
            if self.half_open_calls < self.config.half_open_max_calls:
                self.half_open_calls += 1
                return True
            return False


@dataclass
class APIResponse:
    status_code: int
    data: dict[str, Any] | list[Any] | None
    headers: dict[str, str]
    is_success: bool
    error_message: str | None = None


class BackendAPIError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class CircuitBreakerOpenError(BackendAPIError):
    pass


class BackendAPIClient:
    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        timeout: float = 30.0,
        retry_config: RetryConfig | None = None,
        circuit_breaker_config: CircuitBreakerConfig | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.retry_config = retry_config or RetryConfig()
        self.circuit_breaker = CircuitBreaker(
            config=circuit_breaker_config or CircuitBreakerConfig()
        )
        self._session: aiohttp.ClientSession | None = None

    async def __aenter__(self) -> "BackendAPIClient":
        await self.connect()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.disconnect()

    async def connect(self) -> None:
        if self._session is None or self._session.closed:
            connector = aiohttp.TCPConnector(
                limit=100,
                limit_per_host=20,
                ttl_dns_cache=300,
            )
            self._session = aiohttp.ClientSession(
                timeout=self.timeout,
                connector=connector,
            )

    async def disconnect(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None

    def _get_headers(self, additional_headers: dict[str, str] | None = None) -> dict[str, str]:
        headers: dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        if additional_headers:
            headers.update(additional_headers)
        return headers

    async def _execute_with_retry(
        self,
        method: str,
        endpoint: str,
        **kwargs: Any,
    ) -> APIResponse:
        if not self.circuit_breaker.can_execute():
            raise CircuitBreakerOpenError(
                "Circuit breaker is open",
                status_code=None,
            )

        last_exception: Exception | None = None
        for attempt in range(self.retry_config.max_attempts):
            try:
                return await self._make_request(method, endpoint, **kwargs)
            except aiohttp.ClientError as e:
                last_exception = e
                if attempt < self.retry_config.max_attempts - 1:
                    delay = min(
                        self.retry_config.base_delay
                        * (self.retry_config.exponential_base**attempt),
                        self.retry_config.max_delay,
                    )
                    await asyncio.sleep(delay)
            except CircuitBreakerOpenError:
                raise

        self.circuit_breaker.record_failure()
        raise BackendAPIError(
            f"Request failed after {self.retry_config.max_attempts} attempts: {last_exception}",
            status_code=None,
        )

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json_data: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> APIResponse:
        if not self._session:
            await self.connect()

        url = f"{self.base_url}{endpoint}"
        request_headers = self._get_headers(headers)

        async with self._session.request(
            method,
            url,
            params=params,
            json=json_data,
            headers=request_headers,
        ) as response:
            try:
                data = await response.json()
            except Exception:
                data = None

            api_response = APIResponse(
                status_code=response.status,
                data=data,
                headers=dict(response.headers),
                is_success=200 <= response.status < 300,
                error_message=None if response.ok else f"HTTP {response.status}",
            )

            if api_response.is_success:
                self.circuit_breaker.record_success()
            else:
                self.circuit_breaker.record_failure()

            return api_response

    async def get(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> APIResponse:
        return await self._execute_with_retry("GET", endpoint, params=params, headers=headers)

    async def post(
        self,
        endpoint: str,
        json_data: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> APIResponse:
        return await self._execute_with_retry("POST", endpoint, json_data=json_data, headers=headers)

    async def put(
        self,
        endpoint: str,
        json_data: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> APIResponse:
        return await self._execute_with_retry("PUT", endpoint, json_data=json_data, headers=headers)

    async def patch(
        self,
        endpoint: str,
        json_data: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> APIResponse:
        return await self._execute_with_retry("PATCH", endpoint, json_data=json_data, headers=headers)

    async def delete(
        self,
        endpoint: str,
        headers: dict[str, str] | None = None,
    ) -> APIResponse:
        return await self._execute_with_retry("DELETE", endpoint, headers=headers)

    def get_circuit_state(self) -> CircuitState:
        return self.circuit_breaker.state

    def get_failure_count(self) -> int:
        return self.circuit_breaker.failure_count


def create_api_client(
    base_url: str,
    api_key: str | None = None,
    **kwargs: Any,
) -> BackendAPIClient:
    return BackendAPIClient(base_url=base_url, api_key=api_key, **kwargs)
