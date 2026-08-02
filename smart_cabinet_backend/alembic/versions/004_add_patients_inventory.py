"""Add patients, inventory, and extend dispense_events

Revision ID: 004_add_patients_inventory
Revises: 003_add_references
Create Date: 2026-08-02

This migration adds:
- patients table for patient records
- inventory table for medication stock management
- order_items table for multi-item orders
- Extends orders table with additional fields
- Extends dispense_events with patient/medication references
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '004_add_patients_inventory'
down_revision: Union[str, None] = '003_add_references'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create patients table
    op.create_table(
        'patients',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('mrn', sa.String(50), unique=True, nullable=False),
        sa.Column('first_name', sa.String(100), nullable=False),
        sa.Column('last_name', sa.String(100), nullable=False),
        sa.Column('date_of_birth', sa.Date(), nullable=False),
        sa.Column('gender', sa.String(20)),
        sa.Column('address', sa.Text()),
        sa.Column('phone', sa.String(20)),
        sa.Column('email', sa.String(100)),
        sa.Column('allergies', sa.Text()),
        sa.Column('medical_conditions', sa.Text()),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('ix_patients_id', 'patients', ['id'])
    op.create_index('ix_patients_mrn', 'patients', ['mrn'])

    # Create inventory table
    op.create_table(
        'inventory',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('medication_id', sa.String(36), sa.ForeignKey('medications.id'), nullable=False),
        sa.Column('device_id', sa.String(36), sa.ForeignKey('devices.id')),
        sa.Column('quantity', sa.Integer(), default=0, nullable=False),
        sa.Column('minimum_quantity', sa.Integer(), default=10, nullable=False),
        sa.Column('maximum_quantity', sa.Integer()),
        sa.Column('lot_number', sa.String(100)),
        sa.Column('expiration_date', sa.Date()),
        sa.Column('bin_location', sa.String(50)),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('is_reserved', sa.Boolean(), default=False),
        sa.Column('unit_cost', sa.Numeric(10, 2), default=0),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column('last_restocked_at', sa.DateTime()),
    )
    op.create_index('ix_inventory_id', 'inventory', ['id'])
    op.create_index('ix_inventory_medication_id', 'inventory', ['medication_id'])
    op.create_index('ix_inventory_device_id', 'inventory', ['device_id'])

    # Create order_items table
    op.create_table(
        'order_items',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('order_id', sa.String(36), sa.ForeignKey('medication_orders.id'), nullable=False),
        sa.Column('medication_id', sa.String(36), sa.ForeignKey('medications.id'), nullable=False),
        sa.Column('dosage', sa.String(100), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('quantity_dispensed', sa.Integer(), default=0),
        sa.Column('frequency', sa.String(100)),
        sa.Column('route', sa.String(50)),
        sa.Column('instructions', sa.Text()),
        sa.Column('scheduled_time', sa.DateTime()),
        sa.Column('window_start', sa.DateTime()),
        sa.Column('window_end', sa.DateTime()),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('is_dispensed', sa.Boolean(), default=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('ix_order_items_id', 'order_items', ['id'])
    op.create_index('ix_order_items_order_id', 'order_items', ['order_id'])
    op.create_index('ix_order_items_medication_id', 'order_items', ['medication_id'])

    # Add new columns to orders table
    op.add_column('medication_orders', sa.Column('external_order_id', sa.String(100)))
    op.add_column('medication_orders', sa.Column('prescriber_id', sa.String(36), sa.ForeignKey('users.id')))
    op.add_column('medication_orders', sa.Column('prescriber_name', sa.String(200)))
    op.add_column('medication_orders', sa.Column('prescriber_npi', sa.String(20)))
    op.add_column('medication_orders', sa.Column('diagnosis', sa.Text()))
    op.add_column('medication_orders', sa.Column('notes', sa.Text()))
    op.add_column('medication_orders', sa.Column('priority', sa.String(20), default='routine'))
    op.add_column('medication_orders', sa.Column('two_person_required', sa.Boolean(), default=False))
    op.add_column('medication_orders', sa.Column('order_date', sa.DateTime(), server_default=sa.func.now()))
    op.add_column('medication_orders', sa.Column('start_date', sa.DateTime()))
    op.add_column('medication_orders', sa.Column('end_date', sa.DateTime()))
    op.add_column('medication_orders', sa.Column('discontinue_date', sa.DateTime()))
    op.add_column('medication_orders', sa.Column('max_doses', sa.Integer()))
    op.add_column('medication_orders', sa.Column('completed_at', sa.DateTime()))

    # Add new columns to medications table
    op.add_column('medications', sa.Column('controlled_substance', sa.Boolean(), default=False))
    op.add_column('medications', sa.Column('drug_class', sa.String(100)))
    op.add_column('medications', sa.Column('unit_cost', sa.Float(), default=0.0))

    # Add new columns to dispense_events table
    op.add_column('dispense_events', sa.Column('patient_id', sa.String(36), sa.ForeignKey('patients.id')))
    op.add_column('dispense_events', sa.Column('medication_id', sa.String(36), sa.ForeignKey('medications.id')))
    op.add_column('dispense_events', sa.Column('inventory_id', sa.String(36), sa.ForeignKey('inventory.id')))
    op.add_column('dispense_events', sa.Column('order_item_id', sa.String(36), sa.ForeignKey('order_items.id')))
    op.add_column('dispense_events', sa.Column('verified_by_id', sa.String(36), sa.ForeignKey('users.id')))
    op.add_column('dispense_events', sa.Column('lot_number', sa.String(100)))
    op.add_column('dispense_events', sa.Column('dispensed_at', sa.DateTime(), server_default=sa.func.now()))

    # Create indexes for new dispense_events columns
    op.create_index('ix_dispense_events_patient_id', 'dispense_events', ['patient_id'])
    op.create_index('ix_dispense_events_medication_id', 'dispense_events', ['medication_id'])
    op.create_index('ix_dispense_events_inventory_id', 'dispense_events', ['inventory_id'])
    op.create_index('ix_dispense_events_order_item_id', 'dispense_events', ['order_item_id'])
    op.create_index('ix_dispense_events_dispensed_at', 'dispense_events', ['dispensed_at'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_dispense_events_dispensed_at', 'dispense_events')
    op.drop_index('ix_dispense_events_order_item_id', 'dispense_events')
    op.drop_index('ix_dispense_events_inventory_id', 'dispense_events')
    op.drop_index('ix_dispense_events_medication_id', 'dispense_events')
    op.drop_index('ix_dispense_events_patient_id', 'dispense_events')

    # Remove columns from dispense_events
    op.drop_column('dispense_events', 'dispensed_at')
    op.drop_column('dispense_events', 'lot_number')
    op.drop_column('dispense_events', 'verified_by_id')
    op.drop_column('dispense_events', 'inventory_id')
    op.drop_column('dispense_events', 'medication_id')
    op.drop_column('dispense_events', 'patient_id')

    # Remove columns from medications
    op.drop_column('medications', 'unit_cost')
    op.drop_column('medications', 'drug_class')
    op.drop_column('medications', 'controlled_substance')

    # Remove columns from orders
    op.drop_column('medication_orders', 'completed_at')
    op.drop_column('medication_orders', 'max_doses')
    op.drop_column('medication_orders', 'discontinue_date')
    op.drop_column('medication_orders', 'end_date')
    op.drop_column('medication_orders', 'start_date')
    op.drop_column('medication_orders', 'order_date')
    op.drop_column('medication_orders', 'two_person_required')
    op.drop_column('medication_orders', 'priority')
    op.drop_column('medication_orders', 'notes')
    op.drop_column('medication_orders', 'diagnosis')
    op.drop_column('medication_orders', 'prescriber_npi')
    op.drop_column('medication_orders', 'prescriber_name')
    op.drop_column('medication_orders', 'prescriber_id')
    op.drop_column('medication_orders', 'external_order_id')

    # Drop tables
    op.drop_table('order_items')
    op.drop_table('inventory')
    op.drop_table('patients')
