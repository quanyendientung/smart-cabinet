"""Pagination dependency helpers.

Phase A / Step 6.

Centralises the ``skip`` / ``limit`` ``Query`` defaults so every list
endpoint enforces the same hard caps. The previous per-router choices
(mostly ``le=500``) were inconsistent and the audit log list was
``le=1000`` - too generous for an admin bulk-export surface.

The defaults below are chosen to balance:

* **PHI exposure ceiling**: even if every row is full PHI, a 200-row
  response is small enough to keep in a clinician's working set
  without leaking via a screenshot or accidental log line.
* **No-DoS ceiling**: the same 200 cap protects the DB from
  accidental (or malicious) bulk fetches.

Resource-specific caps live in :func:`Pagination`. Use the helper
:func:`pagination_params` to declare per-endpoint limits.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from fastapi import Query


# Default cap for every list endpoint unless overridden.
DEFAULT_LIMIT = 100
# Per-resource caps used by the named dependency factories below.
ADMIN_LIST_LIMIT = 200   # patients, dispense, audit, users, orders
PHI_SAFE_LIMIT = 100     # PHI-adjacent lists where smaller is safer


@dataclass(frozen=True)
class Pagination:
    """Resolved pagination tuple.

    ``skip`` is guaranteed >= 0, ``limit`` is guaranteed in
    ``[1, max_limit]`` regardless of what the caller sent.
    """

    skip: int
    limit: int


def pagination_params(
    *,
    skip: int = Query(0, ge=0, description="Number of rows to skip"),
    limit: int = Query(
        DEFAULT_LIMIT,
        ge=1,
        le=ADMIN_LIST_LIMIT,
        description=(
            f"Maximum rows to return. Server cap is {ADMIN_LIST_LIMIT} "
            "regardless of the value requested here."
        ),
    ),
) -> Pagination:
    """FastAPI dependency: ``Pagination`` with the global caps applied."""
    return Pagination(skip=skip, limit=limit)


def pagination_params_phi(
    *,
    skip: int = Query(0, ge=0, description="Number of rows to skip"),
    limit: int = Query(
        DEFAULT_LIMIT,
        ge=1,
        le=PHI_SAFE_LIMIT,
        description=(
            f"Maximum rows to return. PHI list cap is {PHI_SAFE_LIMIT}."
        ),
    ),
) -> Pagination:
    """FastAPI dependency: stricter cap for PHI-bearing lists."""
    return Pagination(skip=skip, limit=limit)
