"""Token blacklist model for JWT revocation.

Phase A / Step 2.

We persist revoked JWT identifiers (``jti``) so that ``/auth/logout`` and
``/auth/refresh`` can immediately invalidate the previously issued token
instead of waiting for its ``exp`` to lapse. This is what Audit 1's CRIT
#3 ("logout is a no-op") and HIGH #3 ("refresh does not rotate/revoke
old tokens") call out.

Each row stores the ``jti`` (UUID hex, 32 chars) plus the original
``expires_at`` so a sweeper can prune expired entries instead of letting
the table grow unbounded.
"""

from datetime import datetime
from sqlalchemy import Column, String, DateTime, Index

from app.core.database import Base


class TokenBlacklist(Base):
    """Persisted set of revoked JWT identifiers (``jti``)."""

    __tablename__ = "token_blacklist"

    jti = Column(String(64), primary_key=True, index=True)
    user_id = Column(String(36), index=True, nullable=True)
    token_type = Column(String(20), default="access")  # ``access`` or ``refresh``
    revoked_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    reason = Column(String(100), nullable=True)

    __table_args__ = (
        Index("ix_token_blacklist_user_revoked", "user_id", "revoked_at"),
    )

    def __repr__(self) -> str:
        return f"<TokenBlacklist {self.jti} type={self.token_type}>"
