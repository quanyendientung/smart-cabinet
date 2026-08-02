"""
E2E Test Database Seeding Script

Seeds the test database with entities required for E2E integration tests.
This script is run before the E2E tests to ensure all foreign key
constraints are satisfied.

Usage:
    python scripts/seed_e2e_db.py
"""

import os
import sys
from datetime import datetime, timedelta, date

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal, engine, Base
from app.core.security import get_password_hash
from app.models.user import User, UserRole, EntityStatus
from app.models.device import Device
from app.models.medication import Medication, ControlledLevel
from app.models.inventory import Inventory
from app.models.order import MedicationOrder, OrderStatus


# E2E Test Constants (must match test_edge_lifecycle.py)
TEST_DEVICE_ID = "CABINET_TEST_001"
TEST_NURSE_RFID = "RFID_NURSE_999"
TEST_DRUG_CODE = "OXYCODONE5"
TEST_DRUG_ID = "MED_OXY_001"


def seed_e2e_data():
    """Seed database with E2E test data."""
    db = SessionLocal()

    try:
        print("Seeding E2E test data...")

        # Create test device
        existing_device = db.query(Device).filter(Device.id == TEST_DEVICE_ID).first()
        if not existing_device:
            test_device = Device(
                id=TEST_DEVICE_ID,
                device_name="E2E Test Cabinet",
                device_type="smart_cabinet",
                firmware_version="1.0.0",
                hardware_version="1.0.0",
                location="E2E Test Lab",
                department="Testing",
                capabilities="rfid,temperature,door_sensor",
                is_registered=True,
                is_online=True,
                status="active",
            )
            db.add(test_device)
            print(f"  ✓ Created test device: {TEST_DEVICE_ID}")
        else:
            print(f"  - Test device exists: {TEST_DEVICE_ID}")

        # Create test nurse user
        existing_nurse = db.query(User).filter(User.username == "test_nurse").first()
        if not existing_nurse:
            test_nurse = User(
                id="e2e-nurse-001",
                employee_code="ENURSE001",
                username="test_nurse",
                email="test_nurse@e2e.test",
                hashed_password=get_password_hash("nurse123"),
                full_name="E2E Test Nurse",
                role=UserRole.NURSE,
                department="Testing",
                phone="555-E2E-NURSE",
                status=EntityStatus.ACTIVE,
                can_authorize_controlled=False,
                # Note: In real implementation, RFID would be stored in a separate table
                # For E2E testing, we store the RFID in an extension field or mock it
            )
            db.add(test_nurse)
            print(f"  ✓ Created test nurse user")
        else:
            print(f"  - Test nurse user exists")

        # Create test medication (controlled substance)
        existing_med = db.query(Medication).filter(
            Medication.drug_code == TEST_DRUG_CODE
        ).first()
        if not existing_med:
            test_medication = Medication(
                id=TEST_DRUG_ID,
                drug_code=TEST_DRUG_CODE,
                drug_name="Oxycodone Hydrochloride 5mg",
                generic_name="Oxycodone",
                manufacturer="Test Pharma",
                dosage_form="Tablet",
                strength="5mg",
                controlled_level=ControlledLevel.SCHEDULE_II,
                stock_quantity=100,
                min_quantity=20,
                unit="tablet",
                barcode="E2E-OXY-5MG",
            )
            db.add(test_medication)
            print(f"  ✓ Created test medication: {TEST_DRUG_CODE}")
        else:
            print(f"  - Test medication exists: {TEST_DRUG_CODE}")

        # Create inventory entry for the test medication
        existing_inv = db.query(Inventory).filter(
            Inventory.medication_id == TEST_DRUG_ID,
            Inventory.device_id == TEST_DEVICE_ID
        ).first()
        if not existing_inv:
            test_inventory = Inventory(
                id="e2e-inv-001",
                medication_id=TEST_DRUG_ID,
                device_id=TEST_DEVICE_ID,
                quantity=50,
                minimum_quantity=10,
                maximum_quantity=100,
                bin_location="A1",
                lot_number="E2E-LOT-001",
                expiration_date=date.today() + timedelta(days=365),
                is_active=True,
                is_reserved=False,
            )
            db.add(test_inventory)
            print(f"  ✓ Created test inventory")
        else:
            print(f"  - Test inventory exists")

        # Create test order
        existing_order = db.query(MedicationOrder).filter(
            MedicationOrder.order_number == "E2E-ORDER-001"
        ).first()
        if not existing_order:
            test_order = MedicationOrder(
                id="e2e-order-001",
                order_number="E2E-ORDER-001",
                patient_id="e2e-patient-001",
                patient_name="E2E Test Patient",
                medication_code=TEST_DRUG_CODE,
                drug_name="Oxycodone 5mg",
                dosage="5mg",
                route="PO",
                frequency="Q6H PRN",
                prescribed_by="Dr. E2E Test",
                quantity_ordered=30,
                quantity_dispensed=0,
                controlled_level="schedule_2",
                device_id=TEST_DEVICE_ID,
                bin_id="A1",
                status=OrderStatus.ACTIVE,
            )
            db.add(test_order)
            print(f"  ✓ Created test order: E2E-ORDER-001")
        else:
            print(f"  - Test order exists")

        db.commit()
        print("\nE2E test data seeded successfully!")

    except Exception as e:
        db.rollback()
        print(f"\nError seeding E2E data: {e}")
        raise
    finally:
        db.close()


def reset_e2e_inventory():
    """Reset test inventory quantities for clean test runs."""
    db = SessionLocal()
    try:
        inventory = db.query(Inventory).filter(
            Inventory.id == "e2e-inv-001"
        ).first()
        if inventory:
            inventory.quantity = 50
            db.commit()
            print("Test inventory reset to 50 units")
    finally:
        db.close()


if __name__ == "__main__":
    seed_e2e_data()
