"""Add token blacklist for JWT revocation

Revision ID: 003_add_references
Revises: 002_add_device_secret
Create Date: 2026-08-02

This migration creates the ``token_blacklist`` table for persisting
revoked JWT identifiers (``jti``) so that ``/auth/logout`` and
``/auth/refresh`` can immediately invalidate the previously issued
token. See ``app/models/token_blacklist.py`` for details.
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '003_add_references'
down_revision: Union[str, None] = '002_add_device_secret'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'token_blacklist',
        sa.Column('jti', sa.String(64), primary_key=True),
        sa.Column('user_id', sa.String(36), nullable=True),
        sa.Column('token_type', sa.String(20), server_default='access'),
        sa.Column('revoked_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('reason', sa.String(100), nullable=True),
    )
    op.create_index('ix_token_blacklist_jti', 'token_blacklist', ['jti'])
    op.create_index('ix_token_blacklist_user_id', 'token_blacklist', ['user_id'])
    op.create_index('ix_token_blacklist_expires_at', 'token_blacklist', ['expires_at'])
    op.create_index(
        'ix_token_blacklist_user_revoked',
        'token_blacklist',
        ['user_id', 'revoked_at'],
    )


def downgrade() -> None:
    op.drop_index('ix_token_blacklist_user_revoked', table_name='token_blacklist')
    op.drop_index('ix_token_blacklist_expires_at', table_name='token_blacklist')
    op.drop_index('ix_token_blacklist_user_id', table_name='token_blacklist')
    op.drop_index('ix_token_blacklist_jti', table_name='token_blacklist')
    op.drop_table('token_blacklist')
