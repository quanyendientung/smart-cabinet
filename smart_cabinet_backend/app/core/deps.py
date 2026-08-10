"""Shared FastAPI dependencies.

Phase A / Step 3.

Re-exports the canonical ``get_db`` / ``get_current_user`` (active)
dependencies so routers can import them from a single, stable location.
This is the recommended import path for new code; the originals in
``app.core.security`` / ``app.core.database`` still work for backwards
compatibility.
"""

from app.core.database import get_db  # noqa: F401
from app.core.security import get_current_active_user as get_current_user  # noqa: F401

__all__ = ["get_db", "get_current_user"]
