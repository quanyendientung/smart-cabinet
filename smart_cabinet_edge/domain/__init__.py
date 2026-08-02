"""
Domain Module

Core business logic with no external dependencies.
"""

from domain.enums import (
    SystemState,
    UserRole,
    ControlledLevel,
    BinState,
    EntityStatus,
    AuthMode,
    AuthResult,
)

from domain.entities import (
    User,
    MedicationBin,
    AuthenticationSession,
    AuditRecord,
)

from domain.repositories import (
    IUserRepository,
    IAuditRepository,
    IBinRepository,
    ISessionRepository,
)

from domain.services import RBACPolicy

__all__ = [
    # Enums
    "SystemState",
    "UserRole",
    "ControlledLevel",
    "BinState",
    "EntityStatus",
    "AuthMode",
    "AuthResult",
    # Entities
    "User",
    "MedicationBin",
    "AuthenticationSession",
    "AuditRecord",
    # Repositories
    "IUserRepository",
    "IAuditRepository",
    "IBinRepository",
    "ISessionRepository",
    # Services
    "RBACPolicy",
]
