"""Add device secret fields

Revision ID: 002_add_device_secret
Revises: 001_initial
Create Date: 2026-08-01

This migration adds the per-device shared-secret fields to the ``devices``
table. The plaintext secret is never stored - only a bcrypt hash plus a
short prefix for support/debug visibility.
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '002_add_device_secret'
down_revision: Union[str, None] = '001_initial'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'devices',
        sa.Column('device_secret_hash', sa.String(255), nullable=True),
    )
    op.add_column(
        'devices',
        sa.Column('device_secret_prefix', sa.String(4), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('devices', 'device_secret_prefix')
    op.drop_column('devices', 'device_secret_hash')
