"""JWT token management with secure storage."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from infrastructure.api.backend_client import BackendAPIClient
from infrastructure.api.endpoints import APIEndpoint

logger = logging.getLogger(__name__)


@dataclass
class TokenData:
    access_token: str
    refresh_token: str | None
    expires_at: datetime
    token_type: str = "Bearer"
    user_id: str | None = None
    roles: list[str] = field(default_factory=list)

    @property
    def is_expired(self) -> bool:
        return datetime.now(timezone.utc) >= self.expires_at

    @property
    def expires_in_seconds(self) -> int:
        delta = self.expires_at - datetime.now(timezone.utc)
        return max(0, int(delta.total_seconds()))

    def to_dict(self) -> dict[str, Any]:
        return {
            "accessToken": self.access_token,
            "refreshToken": self.refresh_token,
            "expiresAt": self.expires_at.isoformat(),
            "tokenType": self.token_type,
            "userId": self.user_id,
            "roles": self.roles,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TokenData:
        expires_at = data.get("expiresAt")
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at)
        elif expires_at is None:
            expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

        return cls(
            access_token=data.get("accessToken", ""),
            refresh_token=data.get("refreshToken"),
            expires_at=expires_at,
            token_type=data.get("tokenType", "Bearer"),
            user_id=data.get("userId"),
            roles=data.get("roles", []),
        )


class SecureTokenStorage:
    def __init__(self, storage_path: Path, encryption_key: bytes | None = None):
        self.storage_path = storage_path
        self.token_file = storage_path / "tokens.enc"
        self._fernet = self._create_fernet(encryption_key)
        self._lock = asyncio.Lock()
        self._tokens: dict[str, TokenData] = {}
        self._load_tokens()

    def _create_fernet(self, key: bytes | None) -> Fernet:
        if key is None:
            key = self._get_or_create_key()
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b"smart_cabinet_token_salt",
            iterations=100000,
            backend=default_backend(),
        )
        derived_key = kdf.derive(key)
        return Fernet(Fernet.generate_key()[:32].hex().encode())

    def _get_or_create_key(self) -> bytes:
        key_file = self.storage_path / ".token_key"
        if key_file.exists():
            return key_file.read_bytes()
        key = Fernet.generate_key()
        key_file.write_bytes(key)
        return key

    def _load_tokens(self) -> None:
        if self.token_file.exists():
            try:
                with open(self.token_file, "rb") as f:
                    encrypted_data = f.read()
                    if encrypted_data:
                        decrypted = self._fernet.decrypt(encrypted_data)
                        data = json.loads(decrypted)
                        self._tokens = {
                            k: TokenData.from_dict(v) for k, v in data.items()
                        }
            except Exception as e:
                logger.error(f"Failed to load tokens: {e}")
                self._tokens = {}

    async def _save_tokens(self) -> None:
        async with self._lock:
            try:
                self.storage_path.mkdir(parents=True, exist_ok=True)
                data = {k: v.to_dict() for k, v in self._tokens.items()}
                encrypted = self._fernet.encrypt(json.dumps(data).encode())
                with open(self.token_file, "wb") as f:
                    f.write(encrypted)
            except Exception as e:
                logger.error(f"Failed to save tokens: {e}")

    async def store_token(self, key: str, token_data: TokenData) -> None:
        self._tokens[key] = token_data
        await self._save_tokens()

    async def get_token(self, key: str) -> TokenData | None:
        return self._tokens.get(key)

    async def remove_token(self, key: str) -> bool:
        if key in self._tokens:
            del self._tokens[key]
            await self._save_tokens()
            return True
        return False

    async def clear_all(self) -> None:
        self._tokens = {}
        await self._save_tokens()


class JWTTokenManager:
    def __init__(
        self,
        api_client: BackendAPIClient,
        token_storage: SecureTokenStorage,
        default_key: str = "default",
    ):
        self.api_client = api_client
        self.token_storage = token_storage
        self.default_key = default_key
        self._refresh_task: asyncio.Task | None = None
        self._running = False
        self._refresh_buffer_seconds = 300

    async def login(self, username: str, password: str) -> TokenData | None:
        response = await self.api_client.post(
            APIEndpoint.LOGIN,
            json_data={"username": username, "password": password},
        )
        if response.is_success and response.data:
            token_data = TokenData(
                access_token=response.data.get("accessToken", ""),
                refresh_token=response.data.get("refreshToken"),
                expires_at=datetime.now(timezone.utc)
                + timedelta(seconds=response.data.get("expiresIn", 3600)),
                user_id=response.data.get("userId"),
                roles=response.data.get("roles", []),
            )
            await self.token_storage.store_token(self.default_key, token_data)
            return token_data
        return None

    async def logout(self) -> bool:
        current_token = await self.get_valid_token()
        if current_token:
            await self.api_client.post(
                APIEndpoint.LOGOUT,
                headers={"Authorization": f"Bearer {current_token.access_token}"},
            )
        await self.token_storage.remove_token(self.default_key)
        return True

    async def refresh_if_needed(self) -> TokenData | None:
        current_token = await self.get_valid_token()
        if current_token and not current_token.is_expired:
            if current_token.expires_in_seconds > self._refresh_buffer_seconds:
                return current_token
        return await self.refresh()

    async def refresh(self) -> TokenData | None:
        current_token = await self.get_valid_token()
        if not current_token or not current_token.refresh_token:
            logger.warning("Cannot refresh: no refresh token available")
            return None

        response = await self.api_client.post(
            APIEndpoint.REFRESH_TOKEN,
            json_data={"refreshToken": current_token.refresh_token},
        )
        if response.is_success and response.data:
            new_token = TokenData(
                access_token=response.data.get("accessToken", ""),
                refresh_token=response.data.get("refreshToken", current_token.refresh_token),
                expires_at=datetime.now(timezone.utc)
                + timedelta(seconds=response.data.get("expiresIn", 3600)),
                user_id=response.data.get("userId", current_token.user_id),
                roles=response.data.get("roles", current_token.roles),
            )
            await self.token_storage.store_token(self.default_key, new_token)
            return new_token
        return None

    async def get_valid_token(self) -> TokenData | None:
        token = await self.token_storage.get_token(self.default_key)
        if token and not token.is_expired:
            return token
        if token and token.refresh_token:
            return await self.refresh()
        return None

    async def get_auth_header(self) -> dict[str, str] | None:
        token = await self.get_valid_token()
        if token:
            return {"Authorization": f"Bearer {token.access_token}"}
        return None

    async def verify_token(self) -> bool:
        token = await self.get_valid_token()
        if not token:
            return False
        response = await self.api_client.get(
            APIEndpoint.VERIFY_TOKEN,
            headers={"Authorization": f"Bearer {token.access_token}"},
        )
        return response.is_success

    async def _refresh_worker(self) -> None:
        while self._running:
            try:
                token = await self.token_storage.get_token(self.default_key)
                if token and token.expires_in_seconds <= self._refresh_buffer_seconds:
                    await self.refresh()
                await asyncio.sleep(60)
            except Exception as e:
                logger.error(f"Token refresh error: {e}")
                await asyncio.sleep(60)

    async def start_auto_refresh(self) -> None:
        self._running = True
        self._refresh_task = asyncio.create_task(self._refresh_worker())
        logger.info("Started token auto-refresh")

    async def stop_auto_refresh(self) -> None:
        self._running = False
        if self._refresh_task:
            self._refresh_task.cancel()
            try:
                await self._refresh_task
            except asyncio.CancelledError:
                pass
        logger.info("Stopped token auto-refresh")

    @staticmethod
    def decode_jwt_payload(token: str) -> dict[str, Any] | None:
        import base64
        import json as json_lib

        try:
            parts = token.split(".")
            if len(parts) != 3:
                return None
            payload = parts[1]
            padded = payload + "=" * (4 - len(payload) % 4)
            decoded = base64.urlsafe_b64decode(padded)
            return json_lib.loads(decoded)
        except Exception:
            return None

    def get_user_id_from_token(self, token: str) -> str | None:
        payload = self.decode_jwt_payload(token)
        return payload.get("sub") if payload else None

    def get_roles_from_token(self, token: str) -> list[str]:
        payload = self.decode_jwt_payload(token)
        if payload:
            roles = payload.get("roles", [])
            if isinstance(roles, list):
                return roles
            realm_access = payload.get("realm_access", {})
            return realm_access.get("roles", [])
        return []

    def is_token_expiring_soon(self, token: str, buffer_seconds: int = 300) -> bool:
        payload = self.decode_jwt_payload(token)
        if payload and "exp" in payload:
            exp = payload["exp"]
            return (exp - time.time()) < buffer_seconds
        return False
