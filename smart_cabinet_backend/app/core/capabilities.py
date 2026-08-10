"""Device-capability helpers.

Phase A / Step 7.

Capabilities are stored in the ``devices.capabilities`` column as a
comma-joined string (e.g. ``"face_recognition,rfid"``). The previous
code parsed this with a bare ``str.split(",")`` which silently kept
duplicate tokens, mixed-case strings, and stray whitespace. Audit 4
MEDIUM #7.

Centralising the parse / serialise logic here means:

* Whitespace around tokens is stripped.
* Case is normalised to lower so ``"Face_Recognition"`` and
  ``"face_recognition"`` are treated as the same capability.
* Empty / blank tokens are dropped.
* The output is a deduplicated, sorted ``frozenset[str]``.

Every code path that reads or writes capabilities should go through
these helpers.
"""

from __future__ import annotations

from typing import Iterable, Optional


def _normalise(token: str) -> Optional[str]:
    """Trim whitespace, lower-case. Return ``None`` if it collapses
    to the empty string (so callers can drop blanks uniformly)."""
    if not isinstance(token, str):
        return None
    stripped = token.strip().lower()
    return stripped or None


def parse_capabilities(value: Optional[object]) -> frozenset[str]:
    """Parse any capability representation into a deduplicated set.

    Accepts:

    * ``None`` -> empty set
    * ``str`` (comma-separated) -> split on comma + normalise
    * ``str`` (single token) -> normalised
    * ``Iterable[str]`` (e.g. ``list``, ``tuple``, ``set``) ->
      each element normalised

    Returns an empty ``frozenset`` if the input had no usable
    tokens, so callers can write ``if parse_capabilities(...)``
    without a separate empty check.
    """
    if value is None:
        return frozenset()

    if isinstance(value, str):
        candidates: Iterable[object] = value.split(",")
    else:
        candidates = value

    out: set[str] = set()
    for raw in candidates:
        token = _normalise(raw)  # type: ignore[arg-type]
        if token is not None:
            out.add(token)
    return frozenset(out)


def serialize_capabilities(value: Optional[object]) -> str:
    """Render a capability set (or iterable) for storage in
    ``devices.capabilities``.

    The output is the canonical lowercase, comma-joined form. The
    order is sorted so two registrations with the same capabilities
    produce the same string (helpful for hashing + equality).
    """
    return ",".join(sorted(parse_capabilities(value)))


__all__ = ["parse_capabilities", "serialize_capabilities"]