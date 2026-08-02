"""Initial migration

Revision ID: 001_initial
Revises: 
Create Date: 2026-07-31

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users table
    op.create_table('users',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('employee_code', sa.String(50), unique=True, nullable=False),
        sa.Column('username', sa.String(100), unique=True, nullable=False),
        sa.Column('email', sa.String(255), unique=True),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(200), nullable=False),
        sa.Column('role', sa.Enum('NURSE', 'DOCTOR', 'PHARMACIST', 'BIOMEDICAL_ENGINEER', 'ADMINISTRATOR', 'MAINTENANCE', name='userrole'), nullable=False),
        sa.Column('department', sa.String(100)),
        sa.Column('phone', sa.String(50)),
        sa.Column('status', sa.Enum('ACTIVE', 'INACTIVE', 'SUSPENDED', 'PENDING', 'DELETED', name='entitystatus'), nullable=False),
        sa.Column('is_two_person_required', sa.Boolean(), default=False),
        sa.Column('can_authorize_controlled', sa.Boolean(), default=False),
        sa.Column('controlled_levels', sa.JSON(), default=[]),
        sa.Column('face_template_ids', sa.JSON(), default=[]),
        sa.Column('rfid_uid', sa.String(100), unique=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column('last_login', sa.DateTime()),
    )
    op.create_index('ix_users_id', 'users', ['id'])
    op.create_index('ix_users_employee_code', 'users', ['employee_code'])
    op.create_index('ix_users_username', 'users', ['username'])
    op.create_index('ix_users_rfid_uid', 'users', ['rfid_uid'])

    # Devices table
    op.create_table('devices',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('device_name', sa.String(200), nullable=False),
        sa.Column('device_type', sa.String(50), default='smart_cabinet'),
        sa.Column('firmware_version', sa.String(50)),
        sa.Column('hardware_version', sa.String(50)),
        sa.Column('location', sa.String(200)),
        sa.Column('department', sa.String(100)),
        sa.Column('capabilities', sa.String(500)),
        sa.Column('is_registered', sa.Boolean(), default=False),
        sa.Column('is_online', sa.Boolean(), default=False),
        sa.Column('last_heartbeat', sa.DateTime()),
        sa.Column('status', sa.String(50), default='pending'),
        sa.Column('uptime_seconds', sa.Integer(), default=0),
        sa.Column('cpu_usage', sa.Float(), default=0.0),
        sa.Column('memory_usage', sa.Float(), default=0.0),
        sa.Column('disk_usage', sa.Float(), default=0.0),
        sa.Column('temperature', sa.Float()),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('ix_devices_id', 'devices', ['id'])

    # Medications table
    op.create_table('medications',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('drug_code', sa.String(50), unique=True, nullable=False),
        sa.Column('drug_name', sa.String(200), nullable=False),
        sa.Column('generic_name', sa.String(200)),
        sa.Column('manufacturer', sa.String(200)),
        sa.Column('dosage_form', sa.String(100)),
        sa.Column('strength', sa.String(100)),
        sa.Column('controlled_level', sa.Enum('NONE', 'SCHEDULE_V', 'SCHEDULE_IV', 'SCHEDULE_III', 'SCHEDULE_II', 'SCHEDULE_I', name='controlledlevel'), default='NONE'),
        sa.Column('requires_refrigeration', sa.Boolean(), default=False),
        sa.Column('stock_quantity', sa.Integer(), default=0),
        sa.Column('min_quantity', sa.Integer(), default=0),
        sa.Column('unit_of_measure', sa.String(50), default='unit'),
        sa.Column('barcode', sa.String(100), unique=True),
        sa.Column('ndc_code', sa.String(50)),
        sa.Column('description', sa.Text()),
        sa.Column('warnings', sa.Text()),
        sa.Column('side_effects', sa.Text()),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('ix_medications_id', 'medications', ['id'])
    op.create_index('ix_medications_drug_code', 'medications', ['drug_code'])

    # Medication Orders table
    op.create_table('medication_orders',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('order_number', sa.String(50), unique=True),
        sa.Column('patient_id', sa.String(36)),
        sa.Column('patient_name', sa.String(200)),
        sa.Column('medication_id', sa.String(36), sa.ForeignKey('medications.id')),
        sa.Column('bin_id', sa.String(50)),
        sa.Column('drug_code', sa.String(50), nullable=False),
        sa.Column('drug_name', sa.String(200), nullable=False),
        sa.Column('dosage', sa.String(100)),
        sa.Column('route', sa.String(50)),
        sa.Column('frequency', sa.String(100)),
        sa.Column('prescribed_by', sa.String(200)),
        sa.Column('quantity_ordered', sa.Integer(), nullable=False),
        sa.Column('quantity_dispensed', sa.Integer(), default=0),
        sa.Column('quantity_remaining', sa.Integer()),
        sa.Column('controlled_level', sa.String(50), default='none'),
        sa.Column('status', sa.Enum('PENDING', 'APPROVED', 'DISPENSED', 'CANCELLED', 'COMPLETED', 'PARTIAL', name='orderstatus'), default='PENDING'),
        sa.Column('instructions', sa.Text()),
        sa.Column('start_time', sa.DateTime()),
        sa.Column('end_time', sa.DateTime()),
        sa.Column('device_id', sa.String(36), sa.ForeignKey('devices.id')),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column('dispensed_at', sa.DateTime()),
    )
    op.create_index('ix_medication_orders_id', 'medication_orders', ['id'])
    op.create_index('ix_medication_orders_patient_id', 'medication_orders', ['patient_id'])
    op.create_index('ix_medication_orders_device_id', 'medication_orders', ['device_id'])

    # Audit Logs table
    op.create_table('audit_logs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('event_id', sa.String(36), unique=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id')),
        sa.Column('device_id', sa.String(36), sa.ForeignKey('devices.id')),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('severity', sa.String(50), default='INFO'),
        sa.Column('details', sa.JSON(), default={}),
        sa.Column('ip_address', sa.String(50)),
        sa.Column('session_id', sa.String(100)),
        sa.Column('timestamp', sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index('ix_audit_logs_id', 'audit_logs', ['id'])
    op.create_index('ix_audit_logs_event_type', 'audit_logs', ['event_type'])
    op.create_index('ix_audit_logs_timestamp', 'audit_logs', ['timestamp'])

    # Dispense Events table
    op.create_table('dispense_events',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('event_id', sa.String(36), unique=True),
        sa.Column('device_id', sa.String(36), sa.ForeignKey('devices.id')),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id')),
        sa.Column('secondary_user_id', sa.String(36)),
        sa.Column('order_id', sa.String(36), sa.ForeignKey('medication_orders.id')),
        sa.Column('bin_id', sa.String(50)),
        sa.Column('medication_code', sa.String(50)),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('success', sa.Boolean(), default=True),
        sa.Column('failure_reason', sa.String(500)),
        sa.Column('face_verified', sa.Boolean(), default=False),
        sa.Column('rfid_verified', sa.Boolean(), default=False),
        sa.Column('two_person_verified', sa.Boolean(), default=False),
        sa.Column('two_person_timeout', sa.Boolean(), default=False),
        sa.Column('rfid_tags', sa.JSON(), default=[]),
        sa.Column('timestamp', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('synced_at', sa.DateTime()),
    )
    op.create_index('ix_dispense_events_id', 'dispense_events', ['id'])
    op.create_index('ix_dispense_events_device_id', 'dispense_events', ['device_id'])
    op.create_index('ix_dispense_events_timestamp', 'dispense_events', ['timestamp'])


def downgrade() -> None:
    op.drop_table('dispense_events')
    op.drop_table('audit_logs')
    op.drop_table('medication_orders')
    op.drop_table('medications')
    op.drop_table('devices')
    op.drop_table('users')
