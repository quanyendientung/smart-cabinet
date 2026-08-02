"""Seed data for testing and development."""

import uuid
from datetime import datetime

from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserRole, EntityStatus
from app.models.device import Device
from app.models.medication import Medication, ControlledLevel
from app.models.order import MedicationOrder, OrderStatus


def seed_database():
    """Seed the database with initial data."""
    db = SessionLocal()
    
    try:
        # Check if data already exists
        existing_users = db.query(User).count()
        if existing_users > 0:
            print("Database already seeded. Skipping...")
            return
        
        # Create admin user
        admin = User(
            id=str(uuid.uuid4()),
            employee_code="ADMIN001",
            username="admin",
            email="admin@hospital.com",
            hashed_password=get_password_hash("admin123"),
            full_name="System Administrator",
            role=UserRole.ADMINISTRATOR,
            department="IT",
            status=EntityStatus.ACTIVE,
            can_authorize_controlled=True,
        )
        db.add(admin)
        
        # Create pharmacist
        pharmacist = User(
            id=str(uuid.uuid4()),
            employee_code="PHARM001",
            username="pharmacist",
            email="pharmacist@hospital.com",
            hashed_password=get_password_hash("pharm123"),
            full_name="John Pharmacist",
            role=UserRole.PHARMACIST,
            department="Pharmacy",
            status=EntityStatus.ACTIVE,
            can_authorize_controlled=True,
            controlled_levels=["schedule_2", "schedule_3", "schedule_4", "schedule_5"],
        )
        db.add(pharmacist)
        
        # Create nurses
        for i in range(3):
            nurse = User(
                id=str(uuid.uuid4()),
                employee_code=f"NURSE{i+1:03d}",
                username=f"nurse{i+1}",
                email=f"nurse{i+1}@hospital.com",
                hashed_password=get_password_hash(f"nurse{i+1}"),
                full_name=f"Nurse Number {i+1}",
                role=UserRole.NURSE,
                department="ICU",
                status=EntityStatus.ACTIVE,
            )
            db.add(nurse)
        
        # Create devices
        cabinet = Device(
            id="cabinet-001",
            device_name="ICU Medication Cabinet 1",
            device_type="smart_cabinet",
            firmware_version="1.0.0",
            hardware_version="1.0.0",
            location="ICU Room 101",
            department="ICU",
            capabilities="face_recognition,rfid,two_person_rule,barcode",
            is_registered=True,
            is_online=True,
            status="active",
        )
        db.add(cabinet)
        
        # Create medications
        medications = [
            Medication(
                id=str(uuid.uuid4()),
                drug_code="MORPHINE10",
                drug_name="Morphine Sulfate 10mg",
                generic_name="Morphine",
                manufacturer="Pfizer",
                dosage_form="Injection",
                strength="10mg/ml",
                controlled_level=ControlledLevel.SCHEDULE_II,
                stock_quantity=100,
                min_quantity=20,
            ),
            Medication(
                id=str(uuid.uuid4()),
                drug_code="FENTANYL100",
                drug_name="Fentanyl Citrate 100mcg",
                generic_name="Fentanyl",
                manufacturer="Janssen",
                dosage_form="Injection",
                strength="100mcg/2ml",
                controlled_level=ControlledLevel.SCHEDULE_II,
                stock_quantity=50,
                min_quantity=10,
            ),
            Medication(
                id=str(uuid.uuid4()),
                drug_code="IBUPROFEN400",
                drug_name="Ibuprofen 400mg",
                generic_name="Ibuprofen",
                manufacturer="Advil",
                dosage_form="Tablet",
                strength="400mg",
                controlled_level=ControlledLevel.NONE,
                stock_quantity=500,
                min_quantity=100,
            ),
            Medication(
                id=str(uuid.uuid4()),
                drug_code="DIAZEPAM5",
                drug_name="Diazepam 5mg",
                generic_name="Diazepam",
                manufacturer="Valium",
                dosage_form="Tablet",
                strength="5mg",
                controlled_level=ControlledLevel.SCHEDULE_IV,
                stock_quantity=200,
                min_quantity=50,
            ),
        ]
        for med in medications:
            db.add(med)
        
        db.commit()
        print("Database seeded successfully!")
        
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
