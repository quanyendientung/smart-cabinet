"""
Report Data Service

Queries data from the database for report generation.
"""

from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.models import (
    User, Patient, Medication, MedicationOrder, OrderItem,
    DispenseEvent, Inventory, Device, AuditLog
)


class ReportDataService:
    """Service for fetching data for reports."""

    def __init__(self, db: Session):
        self.db = db

    def get_dispense_summary(
        self,
        start_date: date,
        end_date: date,
        user_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Get dispense summary data grouped by date."""
        query = (
            self.db.query(
                func.date(DispenseEvent.dispensed_at).label("date"),
                func.count(DispenseEvent.id).label("total_dispense"),
                func.sum(DispenseEvent.quantity).label("total_items"),
            )
            .filter(DispenseEvent.dispensed_at.isnot(None))
            .filter(
                and_(
                    func.date(DispenseEvent.dispensed_at) >= start_date,
                    func.date(DispenseEvent.dispensed_at) <= end_date,
                )
            )
        )

        if user_ids:
            query = query.filter(DispenseEvent.user_id.in_(user_ids))

        results = query.group_by(func.date(DispenseEvent.dispensed_at)).all()

        return [
            {
                "date": r.date.strftime("%Y-%m-%d") if r.date else "",
                "total_dispense": r.total_dispense or 0,
                "total_items": r.total_items or 0,
                "controlled": 0,  # Would need controlled substance flag
            }
            for r in results
        ]

    def get_dispense_detail(
        self,
        start_date: date,
        end_date: date,
        patient_ids: Optional[List[str]] = None,
        medication_ids: Optional[List[str]] = None,
        user_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Get detailed dispense records."""
        query = (
            self.db.query(DispenseEvent)
            .join(MedicationOrder, DispenseEvent.order_id == MedicationOrder.id)
            .join(Patient, DispenseEvent.patient_id == Patient.id)
            .join(Medication, DispenseEvent.medication_id == Medication.id)
            .join(User, DispenseEvent.user_id == User.id)
            .filter(
                and_(
                    func.date(DispenseEvent.dispensed_at) >= start_date,
                    func.date(DispenseEvent.dispensed_at) <= end_date,
                )
            )
        )

        if patient_ids:
            query = query.filter(DispenseEvent.patient_id.in_(patient_ids))
        if medication_ids:
            query = query.filter(DispenseEvent.medication_id.in_(medication_ids))
        if user_ids:
            query = query.filter(DispenseEvent.user_id.in_(user_ids))

        records = query.order_by(DispenseEvent.dispensed_at.desc()).all()

        return [
            {
                "timestamp": r.dispensed_at,
                "order_number": r.order.order_number if r.order else "",
                "patient_name": r.patient.full_name if r.patient else "",
                "medication_name": r.medication.drug_name if r.medication else "",
                "quantity": r.quantity,
                "lot_number": r.lot_number or "",
                "dispensed_by": r.user.full_name if r.user else "",
                "verified_by": r.verified_by_user.full_name if hasattr(r, 'verified_by_user') and r.verified_by_user else "N/A",
            }
            for r in records
        ]

    def get_inventory_status(
        self,
        device_ids: Optional[List[str]] = None,
        drug_class: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get current inventory status."""
        query = (
            self.db.query(Inventory)
            .join(Medication, Inventory.medication_id == Medication.id)
            .outerjoin(Device, Inventory.device_id == Device.id)
        )

        if device_ids:
            query = query.filter(Inventory.device_id.in_(device_ids))
        if drug_class:
            query = query.filter(Medication.drug_class == drug_class)

        items = query.all()

        results = []
        for item in items:
            status = "normal"
            if item.quantity <= 0:
                status = "out_of_stock"
            elif item.quantity <= item.minimum_quantity * 0.5:
                status = "critical"
            elif item.quantity <= item.minimum_quantity:
                status = "low"

            results.append({
                "medication_name": item.medication.drug_name if item.medication else "",
                "ndc_code": item.medication.ndc_code if item.medication else "",
                "current_stock": item.quantity,
                "minimum_quantity": item.minimum_quantity,
                "status": status,
                "expiration_date": item.expiration_date,
                "device_location": item.device.location if item.device else "Unassigned",
            })

        return results

    def get_low_stock_items(
        self,
        device_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Get items below minimum stock level."""
        query = (
            self.db.query(Inventory)
            .join(Medication, Inventory.medication_id == Medication.id)
            .outerjoin(Device, Inventory.device_id == Device.id)
            .filter(Inventory.quantity <= Inventory.minimum_quantity)
        )

        if device_ids:
            query = query.filter(Inventory.device_id.in_(device_ids))

        items = query.all()

        return [
            {
                "medication_name": item.medication.drug_name if item.medication else "",
                "current_stock": item.quantity,
                "minimum_quantity": item.minimum_quantity,
                "shortage": item.minimum_quantity - item.quantity,
                "reorder_quantity": (item.maximum_quantity or item.minimum_quantity * 2) - item.quantity,
            }
            for item in items
        ]

    def get_expiring_medications(
        self,
        days_ahead: int = 90,
        device_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Get medications expiring within specified days."""
        cutoff_date = date.today() + timedelta(days=days_ahead)

        query = (
            self.db.query(Inventory)
            .join(Medication, Inventory.medication_id == Medication.id)
            .outerjoin(Device, Inventory.device_id == Device.id)
            .filter(
                and_(
                    Inventory.expiration_date.isnot(None),
                    Inventory.expiration_date <= cutoff_date,
                    Inventory.expiration_date >= date.today(),
                )
            )
        )

        if device_ids:
            query = query.filter(Inventory.device_id.in_(device_ids))

        items = query.order_by(Inventory.expiration_date).all()

        return [
            {
                "medication_name": item.medication.drug_name if item.medication else "",
                "lot_number": item.lot_number or "",
                "current_stock": item.quantity,
                "expiration_date": item.expiration_date,
                "days_until_expiry": (item.expiration_date - date.today()).days,
                "device_location": item.device.location if item.device else "Unassigned",
            }
            for item in items
        ]

    def get_controlled_substance_log(
        self,
        start_date: date,
        end_date: date,
        medication_ids: Optional[List[str]] = None,
        user_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Get controlled substance dispensing log (DEA compliant)."""
        query = (
            self.db.query(DispenseEvent)
            .join(Medication, DispenseEvent.medication_id == Medication.id)
            .join(MedicationOrder, DispenseEvent.order_id == MedicationOrder.id)
            .join(Patient, DispenseEvent.patient_id == Patient.id)
            .join(User, DispenseEvent.user_id == User.id)
            .filter(Medication.controlled_substance == True)
            .filter(
                and_(
                    func.date(DispenseEvent.dispensed_at) >= start_date,
                    func.date(DispenseEvent.dispensed_at) <= end_date,
                )
            )
        )

        if medication_ids:
            query = query.filter(DispenseEvent.medication_id.in_(medication_ids))
        if user_ids:
            query = query.filter(DispenseEvent.user_id.in_(user_ids))

        records = query.order_by(DispenseEvent.dispensed_at.desc()).all()

        return [
            {
                "timestamp": r.dispensed_at,
                "order_number": r.order.order_number if r.order else "",
                "patient_name": r.patient.full_name if r.patient else "",
                "patient_dob": r.patient.date_of_birth if r.patient else None,
                "medication_name": r.medication.drug_name if r.medication else "",
                "strength": r.medication.strength if r.medication else "",
                "quantity_dispensed": r.quantity,
                "dispenser_name": r.user.full_name if r.user else "",
                "verifier_name": getattr(r, 'verified_by_user', None) and r.verified_by_user.full_name or "N/A",
            }
            for r in records
        ]

    def get_audit_log_report(
        self,
        start_date: date,
        end_date: date,
        user_ids: Optional[List[str]] = None,
        event_types: Optional[List[str]] = None,
        severity_levels: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Get audit log entries."""
        query = self.db.query(AuditLog).filter(
            and_(
                func.date(AuditLog.created_at) >= start_date,
                func.date(AuditLog.created_at) <= end_date,
            )
        )

        if user_ids:
            query = query.filter(AuditLog.user_id.in_(user_ids))
        if event_types:
            query = query.filter(AuditLog.event_type.in_(event_types))
        if severity_levels:
            query = query.filter(AuditLog.severity.in_(severity_levels))

        logs = query.order_by(AuditLog.created_at.desc()).all()

        return [
            {
                "timestamp": log.created_at,
                "event_type": log.event_type,
                "severity": log.severity,
                "user_id": log.user_id or "",
                "username": log.username or "",
                "action": log.action or "",
                "status": log.status or "",
                "details": str(log.details) if log.details else "",
            }
            for log in logs
        ]

    def get_patient_medication_history(
        self,
        patient_id: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        medication_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Get medication history for a patient."""
        query = (
            self.db.query(DispenseEvent)
            .join(MedicationOrder, DispenseEvent.order_id == MedicationOrder.id)
            .join(Medication, DispenseEvent.medication_id == Medication.id)
            .join(User, DispenseEvent.user_id == User.id)
            .filter(DispenseEvent.patient_id == patient_id)
        )

        if start_date and end_date:
            query = query.filter(
                and_(
                    func.date(DispenseEvent.dispensed_at) >= start_date,
                    func.date(DispenseEvent.dispensed_at) <= end_date,
                )
            )

        if medication_ids:
            query = query.filter(DispenseEvent.medication_id.in_(medication_ids))

        records = query.order_by(DispenseEvent.dispensed_at.desc()).all()

        return [
            {
                "date": r.dispensed_at,
                "order_number": r.order.order_number if r.order else "",
                "medication_name": r.medication.drug_name if r.medication else "",
                "quantity": r.quantity,
                "dispensed_by": r.user.full_name if r.user else "",
            }
            for r in records
        ]

    def get_medication_usage_cost(
        self,
        start_date: date,
        end_date: date,
        drug_class: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get medication usage and cost analysis."""
        query = (
            self.db.query(
                Medication.id,
                Medication.drug_name.label("medication_name"),
                Medication.ndc_code,
                Medication.drug_class,
                func.sum(DispenseEvent.quantity).label("total_dispensed"),
                Medication.unit_cost,
            )
            .join(DispenseEvent, Medication.id == DispenseEvent.medication_id)
            .filter(
                and_(
                    func.date(DispenseEvent.dispensed_at) >= start_date,
                    func.date(DispenseEvent.dispensed_at) <= end_date,
                )
            )
        )

        if drug_class:
            query = query.filter(Medication.drug_class == drug_class)

        results = query.group_by(
            Medication.id, Medication.drug_name, Medication.ndc_code, Medication.drug_class, Medication.unit_cost
        ).all()

        return [
            {
                "medication_name": r.drug_name or "",
                "ndc_code": r.ndc_code or "",
                "total_dispensed": r.total_dispensed or 0,
                "unit_cost": r.unit_cost or 0.0,
                "total_cost": (r.total_dispensed or 0) * (r.unit_cost or 0.0),
                "dispense_count": 0,  # Would need separate count
            }
            for r in results
        ]

    def get_user_workload(
        self,
        start_date: date,
        end_date: date,
        role: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get user workload statistics."""
        query = (
            self.db.query(
                User.id,
                User.full_name,
                User.role,
                func.count(DispenseEvent.id).label("dispense_count"),
                func.sum(DispenseEvent.quantity).label("items_dispensed"),
            )
            .outerjoin(DispenseEvent, User.id == DispenseEvent.user_id)
            .filter(User.is_active == True)
        )

        if role:
            query = query.filter(User.role == role)

        results = query.group_by(User.id, User.full_name, User.role).all()

        return [
            {
                "user_name": r.full_name or "",
                "role": r.role or "",
                "dispense_count": r.dispense_count or 0,
                "items_dispensed": r.items_dispensed or 0,
            }
            for r in results
        ]

    def get_device_utilization(
        self,
        device_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Get device utilization statistics."""
        query = self.db.query(Device)

        if device_ids:
            query = query.filter(Device.id.in_(device_ids))

        devices = query.all()

        return [
            {
                "device_serial": d.device_name or "",
                "device_type": d.device_type or "",
                "location": d.location or "",
                "status": d.status or "",
                "last_sync": d.last_heartbeat,
            }
            for d in devices
        ]
