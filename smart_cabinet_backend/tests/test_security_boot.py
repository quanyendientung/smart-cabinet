"""Tests for Phase A / Step 1 - secret hardening.

Covers:
  * ``validate_secrets`` rejects placeholder / short / empty secrets.
  * ``validate_secrets`` honours the ``ALLOW_INSECURE_SECRETS`` escape hatch.
  * ``hash_device_secret`` / ``verify_device_secret`` round-trip correctly.
  * The ``Device`` model exposes the new ``device_secret_hash`` /
    ``device_secret_prefix`` columns.

These tests do NOT exercise the live FastAPI app because ``main.py``
calls ``validate_secrets()`` at import time. Instead they import
``validate_secrets`` directly and patch the module-level ``settings``
proxy where needed.
"""

import pytest

from app.core.security import (
    InsecureSecretError,
    hash_device_secret,
    validate_secrets,
    verify_device_secret,
)


class _FakeSettings:
    """Lightweight stand-in for the real ``Settings`` instance."""

    def __init__(self, secret_key: str | None) -> None:
        self.secret_key = secret_key


class TestValidateSecrets:
    """validate_secrets() must fail fast on insecure JWT secrets."""

    def test_rejects_default_placeholder(self, monkeypatch):
        from app.core import security

        monkeypatch.setattr(security, "settings", _FakeSettings("your-secret-key-change-in-production"))
        monkeypatch.delenv("ALLOW_INSECURE_SECRETS", raising=False)
        with pytest.raises(InsecureSecretError) as exc_info:
            validate_secrets()
        assert "secret_key" in str(exc_info.value).lower()

    def test_rejects_empty_secret(self, monkeypatch):
        from app.core import security

        monkeypatch.setattr(security, "settings", _FakeSettings(""))
        monkeypatch.delenv("ALLOW_INSECURE_SECRETS", raising=False)
        with pytest.raises(InsecureSecretError):
            validate_secrets()

    def test_rejects_too_short_secret(self, monkeypatch):
        from app.core import security

        monkeypatch.setattr(security, "settings", _FakeSettings("tooshort"))
        monkeypatch.delenv("ALLOW_INSECURE_SECRETS", raising=False)
        with pytest.raises(InsecureSecretError):
            validate_secrets()

    def test_rejects_secret_marker_substring(self, monkeypatch):
        from app.core import security

        # Even a long string that contains a placeholder marker is rejected.
        monkeypatch.setattr(security, "settings", _FakeSettings("aaaa-your-secret-key-change-in-production-bbbb"))
        monkeypatch.delenv("ALLOW_INSECURE_SECRETS", raising=False)
        with pytest.raises(InsecureSecretError):
            validate_secrets()

    def test_accepts_strong_random_secret(self, monkeypatch):
        from app.core import security

        monkeypatch.setattr(
            security,
            "settings",
            _FakeSettings("gQ3v8nL2pYx7A0rZsW6qBc1Df4Eh9Jk5MnO8tRuVwXy"),  # 45 chars, no placeholders
        )
        monkeypatch.delenv("ALLOW_INSECURE_SECRETS", raising=False)
        # Should not raise.
        validate_secrets()

    def test_allow_insecure_env_overrides(self, monkeypatch):
        from app.core import security

        monkeypatch.setattr(security, "settings", _FakeSettings("your-secret-key-change-in-production"))
        monkeypatch.setenv("ALLOW_INSECURE_SECRETS", "1")
        # No raise expected even with the placeholder.
        validate_secrets()

    def test_explicit_allow_insecure_true_argument(self, monkeypatch):
        from app.core import security

        monkeypatch.setattr(security, "settings", _FakeSettings(""))
        monkeypatch.delenv("ALLOW_INSECURE_SECRETS", raising=False)
        validate_secrets(allow_insecure=True)  # explicit override


class TestDeviceSecretHashing:
    """hash_device_secret / verify_device_secret round-trip behaviour."""

    def test_round_trip_succeeds(self):
        plain = "cab-9F8E7D6C5B4A3210abcdef0123456789"
        hashed, prefix = hash_device_secret(plain)
        assert hashed and hashed != plain
        assert prefix == plain[-4:]
        assert verify_device_secret(plain, hashed)
        assert not verify_device_secret(plain + "x", hashed)
        assert not verify_device_secret("", hashed)

    def test_hash_rejects_empty_input(self):
        with pytest.raises(ValueError):
            hash_device_secret("")


class TestDeviceModelColumns:
    """The Device model must expose the new secret columns."""

    def test_device_has_secret_columns(self):
        from app.models.device import Device

        assert hasattr(Device, "device_secret_hash")
        assert hasattr(Device, "device_secret_prefix")
