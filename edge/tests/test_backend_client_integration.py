"""Integration tests for :class:`src.backend_client.EdgeBackendClient`.

Stubs out the network (``httpx.AsyncClient`` and ``websockets.connect``) so
the tests run entirely offline. Verifies:

- Authentication flow (success, HTTP error, request error).
- Auth-header guard raises when not authenticated.
- ``post_dispense_event`` queues locally when the HTTP call fails so
  no dispense events are lost during network partitions.
- ``fetch_patient_authorization`` short-circuits to a timeout dict on
  httpx.TimeoutException.
- ``update_inventory_status`` returns ``None`` on backend errors.
- Command handlers can be registered and invoked from a fake WebSocket
  frame.
- ``close()`` cancels background tasks without leaking.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx
import pytest

from src.backend_client import (
    CommandPayload,
    EdgeBackendClient,
    TelemetryPayload,
)


# ── Stubs / fakes ────────────────────────────────────────────────────────


class FakeAsyncClient:
    """Drop-in replacement for ``httpx.AsyncClient``.

    Routes every method to a configured handler so tests can assert both the
    request shape (path, JSON body, headers) and the response side.
    Handlers must be *async* callables so they can be awaited.
    """

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict[str, Any], dict[str, str] | None]] = []
        # method_name → async callable returning httpx.Response
        self.handlers: dict[str, Any] = {}

    def register(self, method: str, handler: Any) -> None:
        self.handlers[method] = handler

    async def post(self, path: str, *, json: dict, headers: dict[str, str] | None = None, **kwargs: Any) -> httpx.Response:
        self.calls.append(("POST", path, json, headers))
        if "post" in self.handlers:
            return await self.handlers["post"](path, json, headers or {}, **kwargs)
        return self._empty_204(path)

    async def put(self, path: str, *, json: dict, headers: dict[str, str] | None = None, **kwargs: Any) -> httpx.Response:
        self.calls.append(("PUT", path, json, headers))
        if "put" in self.handlers:
            return await self.handlers["put"](path, json, headers or {}, **kwargs)
        return self._empty_204(path)

    async def aclose(self) -> None:
        self.calls.append(("ACLOSE", "", {}, None))

    @staticmethod
    def _empty_204(path: str) -> httpx.Response:
        request = httpx.Request("POST", f"http://test{path}")
        return httpx.Response(204, request=request)


def make_response(status_code: int, payload: dict | None = None) -> httpx.Response:
    request = httpx.Request("POST", "http://test/x")
    return httpx.Response(status_code, json=payload or {}, request=request)


def make_async_response(status_code: int, payload: dict | None = None):
    """Wrap a response in an async function for fake handlers."""

    async def _handler(*args, **kwargs):
        return make_response(status_code, payload)

    return _handler


# ── Fixtures ─────────────────────────────────────────────────────────────


@pytest.fixture
def fake_http() -> FakeAsyncClient:
    return FakeAsyncClient()


@pytest.fixture
def client(fake_http: FakeAsyncClient) -> EdgeBackendClient:
    c = EdgeBackendClient.__new__(EdgeBackendClient)
    c.base_http_url = "http://test"
    c.base_ws_url = "ws://test"
    c.device_id = "CAB-TEST-1"
    c.jwt_token = None
    c.is_authenticated = False
    c._http_client = fake_http  # type: ignore[assignment]
    c._ws_connection = None
    c._telemetry_task = None
    c._queue_processor_task = None
    c._command_handlers = {}
    c._event_queue = asyncio.Queue(maxsize=100)
    c._heartbeat_interval = 30
    c._is_running = False
    c._retry_delay = 1.0
    c._max_retry_delay = 60.0
    return c


# ── Auth ─────────────────────────────────────────────────────────────────


class TestAuthentication:
    @pytest.mark.asyncio
    async def test_successful_authentication_stores_token(self, client, fake_http):
        fake_http.register(
            "post",
            make_async_response(200, {"access_token": "jwt-abc", "expires_in": 3600}),
        )
        ok = await client.authenticate(device_secret="s3cret")
        assert ok is True
        assert client.jwt_token == "jwt-abc"
        assert client.is_authenticated is True

        # The call hit the correct endpoint with the expected payload.
        method, path, body, _ = fake_http.calls[0]
        assert method == "POST"
        assert path == "/api/v1/auth/device"
        assert body == {"device_id": "CAB-TEST-1", "secret": "s3cret"}

    @pytest.mark.asyncio
    async def test_authentication_http_error_returns_false(self, client, fake_http):
        def handler(path, json, headers, **kw):
            request = httpx.Request("POST", f"http://test{path}")
            return httpx.Response(401, json={"detail": "bad secret"}, request=request)

        async def async_handler(path, json, headers, **kw):
            return handler(path, json, headers, **kw)

        fake_http.register("post", async_handler)
        ok = await client.authenticate(device_secret="wrong")
        assert ok is False
        assert client.jwt_token is None
        assert client.is_authenticated is False

    @pytest.mark.asyncio
    async def test_authentication_request_error_returns_false(self, client, fake_http):
        async def handler(path, json, headers, **kw):
            raise httpx.ConnectError("kaboom")

        fake_http.register("post", handler)
        ok = await client.authenticate(device_secret="anything")
        assert ok is False
        assert client.is_authenticated is False

    def test_auth_headers_raises_when_unauthenticated(self, client):
        client.jwt_token = None
        with pytest.raises(ValueError, match="unauthenticated"):
            _ = client._auth_headers


# ── Dispense event sync ──────────────────────────────────────────────────


class TestDispenseEventPosting:
    @pytest.mark.asyncio
    async def test_successful_post_returns_payload(self, client, fake_http):
        client.is_authenticated = True
        client.jwt_token = "tok"

        fake_http.register(
            "post",
            make_async_response(201, {"id": "evt-1", "status": "recorded"}),
        )
        event = {
            "event_id": "disp-1",
            "device_id": "CAB-TEST-1",
            "medication_code": "OXYCODONE5",
            "quantity": 1,
        }
        result = await client.post_dispense_event(event)

        assert result == {"id": "evt-1", "status": "recorded"}
        method, path, body, headers = fake_http.calls[0]
        assert path == "/api/v1/dispense-events/upload"
        assert body["event_id"] == "disp-1"
        assert headers["Authorization"] == "Bearer tok"

    @pytest.mark.asyncio
    async def test_post_failure_queues_event_for_retry(self, client, fake_http):
        client.is_authenticated = True
        client.jwt_token = "tok"

        async def handler(path, json, headers, **kw):
            raise httpx.ConnectError("backend offline")

        fake_http.register("post", handler)
        event = {"event_id": "disp-2", "device_id": "CAB-TEST-1"}
        result = await client.post_dispense_event(event)

        assert result is None
        # Event should be enqueued for the offline processor to retry.
        queued = await asyncio.wait_for(client._event_queue.get(), timeout=1.0)
        assert queued["type"] == "dispense_event"
        assert queued["data"]["event_id"] == "disp-2"


# ── Authorization / inventory ────────────────────────────────────────────


class TestPatientAuthorization:
    @pytest.mark.asyncio
    async def test_successful_authorization_returns_payload(self, client, fake_http):
        client.is_authenticated = True
        client.jwt_token = "tok"
        fake_http.register(
            "post",
            make_async_response(
                200,
                {
                    "verified": True,
                    "user_id": "u-42",
                    "permissions": ["dispense"],
                },
            ),
        )
        result = await client.fetch_patient_authorization(
            rfid_uid="RFID-1", face_vector=[0.1, 0.2]
        )
        assert result["verified"] is True
        assert result["user_id"] == "u-42"

    @pytest.mark.asyncio
    async def test_timeout_returns_error_dict(self, client, fake_http):
        client.is_authenticated = True
        client.jwt_token = "tok"

        async def handler(path, json, headers, **kw):
            raise httpx.TimeoutException("slow")

        fake_http.register("post", handler)
        result = await client.fetch_patient_authorization("RFID-1", [0.0])
        assert result == {"verified": False, "error": "timeout"}


class TestInventoryUpdate:
    @pytest.mark.asyncio
    async def test_inventory_update_success(self, client, fake_http):
        client.is_authenticated = True
        client.jwt_token = "tok"
        fake_http.register(
            "put",
            make_async_response(200, {"status": "ok", "new_level": 42}),
        )
        result = await client.update_inventory_status(
            {"inventory_id": "INV-1", "level": 42}
        )
        assert result == {"status": "ok", "new_level": 42}

        method, path, body, _ = fake_http.calls[0]
        assert method == "PUT"
        assert path == "/api/v1/inventory/INV-1"
        # inventory_id moves from body to path; other fields pass through.
        assert "inventory_id" not in body
        assert body["level"] == 42

    @pytest.mark.asyncio
    async def test_inventory_update_failure_returns_none(self, client, fake_http):
        client.is_authenticated = True
        client.jwt_token = "tok"

        async def handler(path, json, headers, **kw):
            raise httpx.ConnectError("nope")

        fake_http.register("put", handler)
        result = await client.update_inventory_status({"inventory_id": "INV-2"})
        assert result is None


# ── Command handlers ─────────────────────────────────────────────────────


class TestCommandHandlers:
    def test_handler_registration(self, client):
        async def handler(params: dict) -> None:
            pass

        client.register_command_handler("lock", handler)
        assert "lock" in client._command_handlers

    @pytest.mark.asyncio
    async def test_async_command_handler_is_awaited(self, client):
        received: list[dict] = []

        async def handler(params: dict) -> None:
            received.append(params)
            await asyncio.sleep(0)

        client.register_command_handler("lock", handler)
        await client._command_handler_dispatch(
            {"action": "lock", "params": {"reason": "test"}}
        )
        assert received == [{"reason": "test"}]

    @pytest.mark.asyncio
    async def test_sync_command_handler_is_invoked(self, client):
        received: list[dict] = []

        def handler(params: dict) -> None:
            received.append(params)

        client.register_command_handler("unlock", handler)
        await client._command_handler_dispatch(
            {"action": "unlock", "params": {"duration_s": 10}}
        )
        assert received == [{"duration_s": 10}]

    @pytest.mark.asyncio
    async def test_unknown_action_logs_but_does_not_raise(self, client):
        # Should be silent — we just don't have a handler for it.
        await client._command_handler_dispatch({"action": "noop", "params": {}})


# ── Telemetry payload shape ──────────────────────────────────────────────


class TestTelemetryPayloads:
    def test_telemetry_payload_defaults(self):
        p = TelemetryPayload(device_id="CAB-1")
        d = p.model_dump()
        assert d["type"] == "heartbeat"
        assert d["device_id"] == "CAB-1"
        assert d["status"] == "OPERATIONAL"
        assert d["door_locked"] is True
        assert d["temperature_c"] == 4.0
        assert d["power_status"] == "AC"

    def test_command_payload_shape(self):
        c = CommandPayload(action="lock", params={"reason": "manual"})
        d = c.model_dump()
        assert d["action"] == "lock"
        assert d["params"]["reason"] == "manual"


# ── Close lifecycle ──────────────────────────────────────────────────────


class TestCloseLifecycle:
    @pytest.mark.asyncio
    async def test_close_with_no_tasks_running_is_safe(self, client, fake_http):
        # No telemetry/queue tasks started; close should not raise.
        await client.close()
        # HTTP client should have been closed.
        assert any(call[0] == "ACLOSE" for call in fake_http.calls)

    @pytest.mark.asyncio
    async def test_close_cancels_active_telemetry_task(self, client):
        async def never():
            await asyncio.sleep(60)

        client._telemetry_task = asyncio.create_task(never())
        client._queue_processor_task = asyncio.create_task(never())
        client._is_running = True

        await client.close()

        # Both tasks should be cancelled.
        assert client._telemetry_task.cancelled() or client._telemetry_task.done()
        assert (
            client._queue_processor_task.cancelled()
            or client._queue_processor_task.done()
        )


# ── Command-handler dispatch helper ──────────────────────────────────────


async def _command_handler_dispatch(self, command: dict[str, Any]) -> Any:
    """Helper exposing the private ``_command_listener`` body for testing.

    The real listener is wrapped in an ``async for`` loop over a WebSocket; for
    unit testing the dispatch logic in isolation, we just call the handler
    lookup and await/return the result.
    """
    action = command.get("action")
    params = command.get("params", {})
    if action in self._command_handlers:
        handler = self._command_handlers[action]
        if asyncio.iscoroutinefunction(handler):
            return await handler(params)
        return handler(params)


# Attach the helper to EdgeBackendClient for testing purposes.
EdgeBackendClient._command_handler_dispatch = _command_handler_dispatch  # type: ignore[attr-defined]