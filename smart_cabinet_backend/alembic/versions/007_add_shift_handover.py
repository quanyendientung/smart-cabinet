"""Add shift_handover table

Revision ID: 007_add_shift_handover
Revises: 006_add_notifications
Create Date: 2026-08-10

Phase B / Step 2.

The shift_handover table records end-of-shift dual-signature accountability
records. It tracks who is leaving, who is arriving, the expiry of the
signing window, and the items that were reviewed during the handover.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "007_add_shift_handover"
down_revision: Union[str, None] = "006_add_notifications"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "shift_handovers",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("session_id", sa.String(length=50), nullable=False, unique=True),
        sa.Column("device_id", sa.String(length=36), nullable=False),
        sa.Column("outgoing_user_id", sa.String(length=36), nullable=False),
        sa.Column("outgoing_signed_at", sa.DateTime(), nullable=True),
        sa.Column("outgoing_signature_hash", sa.String(length=255), nullable=True),
        sa.Column("incoming_user_id", sa.String(length=36), nullable=False),
        sa.Column("incoming_signed_at", sa.DateTime(), nullable=True),
        sa.Column("incoming_signature_hash", sa.String(length=255), nullable=True),
        sa.Column(
            "status",
            sa.String(length=50),
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "checklist_completed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column("checklist_items", sa.JSON(), nullable=True),
        sa.Column("notes", sa.String(length=1000), nullable=True),
        sa.Column("window_expires_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(), nullable=True),
        sa.Column("cancelled_by", sa.String(length=36), nullable=True),
        sa.Column("cancel_reason", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    # FK to devices
    op.create_foreign_key(
        "fk_shift_handover_device",
        "shift_handovers", "devices",
        ["device_id"], ["id"],
    )
    # FK to users (outgoing)
    op.create_foreign_key(
        "fk_shift_handover_outgoing_user",
        "shift_handovers", "users",
        ["outgoing_user_id"], ["id"],
    )
    # FK to users (incoming)
    op.create_foreign_key(
        "fk_shift_handover_incoming_user",
        "shift_handovers", "users",
        ["incoming_user_id"], ["id"],
    )
    # FK to users (cancelled_by)
    op.create_foreign_key(
        "fk_shift_handover_cancelled_by",
        "shift_handovers", "users",
        ["cancelled_by"], ["id"],
    )

    op.create_index("ix_shift_handovers_session_id", "shift_handovers", ["session_id"], unique=True)
    op.create_index("ix_shift_handovers_device_id", "shift_handovers", ["device_id"])
    op.create_index("ix_shift_handovers_status", "shift_handovers", ["status"])
    op.create_index("ix_shift_handovers_created_at", "shift_handovers", ["created_at"])
    op.create_index(
        "ix_shift_handovers_device_status",
        "shift_handovers", ["device_id", "status"],
    )
    op.create_index(
        "ix_shift_handovers_outgoing_pending",
        "shift_handovers", ["outgoing_user_id", "status"],
    )


def downgrade() -> None:
    op.drop_index("ix_shift_handovers_outgoing_pending", table_name="shift_handovers")
    op.drop_index("ix_shift_handovers_device_status", table_name="shift_handovers")
    op.drop_index("ix_shift_handovers_created_at", table_name="shift_handovers")
    op.drop_index("ix_shift_handovers_status", table_name="shift_handovers")
    op.drop_index("ix_shift_handovers_device_id", table_name="shift_handovers")
    op.drop_index("ix_shift_handovers_session_id", table_name="shift_handovers")

    op.drop_constraint("fk_shift_handover_cancelled_by", "shift_handovers", type_="foreignkey")
    op.drop_constraint("fk_shift_handover_incoming_user", "shift_handovers", type_="foreignkey")
    op.drop_constraint("fk_shift_handover_outgoing_user", "shift_handovers", type_="foreignkey")
    op.drop_constraint("fk_shift_handover_device", "shift_handovers", type_="foreignkey")

    op.drop_table("shift_handovers")
