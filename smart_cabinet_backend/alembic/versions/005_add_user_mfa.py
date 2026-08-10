"""Add MFA (TOTP) columns to users

Revision ID: 005_add_user_mfa
Revises: 004_add_patients_inventory
Create Date: 2026-08-10

Adds the per-user multi-factor authentication columns:
- ``mfa_enabled`` toggles enforcement on / off
- ``mfa_secret`` stores the base32 TOTP seed (server-side only)
- ``mfa_backup_codes`` is a JSON map of ``{code_hash: used}``
- ``mfa_setup_pending_secret`` is the temporary seed held while a user
  confirms setup with a valid TOTP code; cleared on success.
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '005_add_user_mfa'
down_revision: Union[str, None] = '004_add_patients_inventory'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'users',
        sa.Column('mfa_enabled', sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        'users',
        sa.Column('mfa_secret', sa.String(64), nullable=True),
    )
    op.add_column(
        'users',
        sa.Column('mfa_backup_codes', sa.JSON(), nullable=True),
    )
    op.add_column(
        'users',
        sa.Column('mfa_setup_pending_secret', sa.String(64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('users', 'mfa_setup_pending_secret')
    op.drop_column('users', 'mfa_backup_codes')
    op.drop_column('users', 'mfa_secret')
    op.drop_column('users', 'mfa_enabled')