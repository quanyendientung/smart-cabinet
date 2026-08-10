"""Alias so cross-stack tests can import from ``app.api.v1.dispense_events``."""

from app.api.v1.dispense import router

__all__ = ["router"]
