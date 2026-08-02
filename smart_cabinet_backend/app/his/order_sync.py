"""
Order Synchronization Service

Synchronizes medication orders from HIS (HL7/FHIR) to Smart Cabinet.
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models.order import MedicationOrder, OrderStatus
from app.his.hl7_parser import HL7Parser, HL7Message, MedicationOrderInfo
from app.his.fhir_client import FHIRClient, FHIRMedicationRequest


logger = logging.getLogger(__name__)


@dataclass
class SyncResult:
    """Result of synchronization operation."""
    success: bool
    orders_created: int = 0
    orders_updated: int = 0
    orders_failed: int = 0
    errors: list[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []


class OrderSynchronizer:
    """
    Synchronizes medication orders from HIS to Smart Cabinet.
    
    Supports:
    - HL7 v2.x messages (ORM, RDE)
    - FHIR R4 MedicationRequest
    """
    
    def __init__(self, db: Session, device_id: str, hl7_parser: Optional[HL7Parser] = None):
        """
        Initialize order synchronizer.
        
        Args:
            db: Database session
            device_id: Device ID for synchronized orders
            hl7_parser: Optional HL7 parser instance
        """
        self.db = db
        self.device_id = device_id
        self.hl7_parser = hl7_parser or HL7Parser()
        self.logger = logging.getLogger(__name__)
    
    def sync_from_hl7(self, hl7_message: str) -> SyncResult:
        """
        Sync orders from HL7 message.
        
        Args:
            hl7_message: Raw HL7 message string
            
        Returns:
            SyncResult with synchronization details
        """
        result = SyncResult(success=False)
        
        try:
            # Parse HL7 message
            parsed = self.hl7_parser.parse(hl7_message)
            
            if not parsed.patient:
                result.errors.append("No patient information in message")
                return result
            
            # Process each order
            for order_info in parsed.orders:
                try:
                    self._create_or_update_order(parsed.patient, order_info)
                    result.orders_created += 1
                except Exception as e:
                    self.logger.error(f"Failed to sync order: {e}")
                    result.orders_failed += 1
                    result.errors.append(f"Order {order_info.order_id}: {str(e)}")
            
            self.db.commit()
            result.success = result.orders_failed == 0
            
        except Exception as e:
            self.logger.error(f"HL7 sync failed: {e}")
            result.errors.append(f"Parse error: {str(e)}")
            self.db.rollback()
        
        return result
    
    async def sync_from_fhir(
        self,
        fhir_client: FHIRClient,
        patient_id: Optional[str] = None
    ) -> SyncResult:
        """
        Sync orders from FHIR server.
        
        Args:
            fhir_client: FHIR client instance
            patient_id: Optional patient ID to filter
            
        Returns:
            SyncResult with synchronization details
        """
        result = SyncResult(success=False)
        
        try:
            # Get medication requests
            if patient_id:
                requests = await fhir_client.get_active_medications(patient_id)
            else:
                requests = await fhir_client.get_medication_requests(status="active")
            
            self.logger.info(f"Found {len(requests)} FHIR medication requests")
            
            # Get patient info if not filtered
            patient_info = None
            if patient_id:
                patient = await fhir_client.get_patient(patient_id)
                if patient:
                    patient_info = {
                        "patient_id": patient.patient_id,
                        "name": patient.full_name
                    }
            
            # Process each request
            for fhir_request in requests:
                try:
                    # Get patient info
                    if not patient_info:
                        patient = await fhir_client.get_patient(fhir_request.patient_id)
                        if patient:
                            patient_info = {
                                "patient_id": patient.patient_id,
                                "name": patient.full_name
                            }
                    
                    self._create_order_from_fhir(patient_info, fhir_request)
                    result.orders_created += 1
                    
                except Exception as e:
                    self.logger.error(f"Failed to sync FHIR order: {e}")
                    result.orders_failed += 1
                    result.errors.append(f"FHIR {fhir_request.id}: {str(e)}")
            
            self.db.commit()
            result.success = result.orders_failed == 0
            
        except Exception as e:
            self.logger.error(f"FHIR sync failed: {e}")
            result.errors.append(f"FHIR error: {str(e)}")
            self.db.rollback()
        
        return result
    
    def _create_or_update_order(
        self,
        patient,
        order_info: MedicationOrderInfo
    ) -> MedicationOrder:
        """
        Create or update an order from HL7 data.
        
        Args:
            patient: PatientInfo from HL7
            order_info: MedicationOrderInfo from HL7
            
        Returns:
            Created or updated MedicationOrder
        """
        # Check if order already exists
        existing = self.db.query(MedicationOrder).filter(
            MedicationOrder.order_number == order_info.order_id
        ).first()
        
        if existing:
            # Update existing order
            existing.quantity_dispensed = 0
            existing.quantity_remaining = order_info.quantity
            existing.status = OrderStatus.PENDING
            existing.updated_at = datetime.utcnow()
            self.logger.info(f"Updated existing order: {order_info.order_id}")
            return existing
        
        # Create new order
        order = MedicationOrder(
            id=str(uuid.uuid4()),
            order_number=order_info.order_id,
            patient_id=patient.patient_id,
            patient_name=f"{patient.first_name} {patient.last_name}".strip(),
            drug_code=order_info.medication_code,
            drug_name=order_info.medication_name,
            dosage=order_info.dosage,
            route=order_info.route,
            frequency=order_info.frequency,
            prescribed_by=order_info.prescribing_provider,
            quantity_ordered=order_info.quantity,
            quantity_dispensed=0,
            quantity_remaining=order_info.quantity,
            controlled_level=order_info.controlled_level,
            instructions=order_info.instructions,
            start_time=order_info.start_time,
            end_time=order_info.end_time,
            device_id=self.device_id,
            status=OrderStatus.PENDING,
        )
        
        self.db.add(order)
        self.logger.info(f"Created new order: {order_info.order_id}")
        return order
    
    def _create_order_from_fhir(
        self,
        patient_info: Optional[dict],
        fhir_request: FHIRMedicationRequest
    ) -> MedicationOrder:
        """
        Create or update an order from FHIR MedicationRequest.
        
        Args:
            patient_info: Patient information dict
            fhir_request: FHIRMedicationRequest instance
            
        Returns:
            Created or updated MedicationOrder
        """
        # Check if order already exists
        existing = self.db.query(MedicationOrder).filter(
            MedicationOrder.order_number == fhir_request.id
        ).first()
        
        if existing:
            existing.status = OrderStatus.PENDING
            existing.updated_at = datetime.utcnow()
            return existing
        
        # Create new order
        order = MedicationOrder(
            id=str(uuid.uuid4()),
            order_number=fhir_request.id,
            patient_id=patient_info.get("patient_id", "") if patient_info else "",
            patient_name=patient_info.get("name", "") if patient_info else "",
            drug_code=fhir_request.medication_code,
            drug_name=fhir_request.medication_name,
            dosage=fhir_request.dosage,
            quantity_ordered=fhir_request.quantity,
            quantity_dispensed=0,
            quantity_remaining=fhir_request.quantity,
            controlled_level=self._detect_controlled(fhir_request.medication_code),
            device_id=self.device_id,
            status=OrderStatus.PENDING,
        )
        
        self.db.add(order)
        return order
    
    def _detect_controlled(self, medication_code: str) -> str:
        """Detect controlled substance level."""
        # This would typically be looked up in a database
        controlled_codes = {
            "schedule_2": ["morphine", "fentanyl", "oxycodone", "hydromorphone"],
            "schedule_4": ["diazepam", "alprazolam", "lorazepam", "zolpidem"],
        }
        
        code_lower = medication_code.lower()
        for level, codes in controlled_codes.items():
            if any(c in code_lower for c in codes):
                return level
        
        return "none"
    
    def sync_batch(
        self,
        orders: list[dict],
        source: str = "manual"
    ) -> SyncResult:
        """
        Sync a batch of orders from dict list.
        
        Args:
            orders: List of order dictionaries
            source: Source identifier
            
        Returns:
            SyncResult with synchronization details
        """
        result = SyncResult(success=False)
        
        try:
            for order_data in orders:
                try:
                    # Validate required fields
                    required = ["order_number", "medication_code", "drug_name", "quantity"]
                    if not all(order_data.get(field) for field in required):
                        result.errors.append(f"Missing required fields: {order_data}")
                        result.orders_failed += 1
                        continue
                    
                    # Create order
                    order = MedicationOrder(
                        id=str(uuid.uuid4()),
                        order_number=order_data["order_number"],
                        patient_id=order_data.get("patient_id", ""),
                        patient_name=order_data.get("patient_name", ""),
                        drug_code=order_data["medication_code"],
                        drug_name=order_data["drug_name"],
                        dosage=order_data.get("dosage", ""),
                        route=order_data.get("route", ""),
                        frequency=order_data.get("frequency", ""),
                        quantity_ordered=order_data["quantity"],
                        quantity_dispensed=0,
                        quantity_remaining=order_data["quantity"],
                        controlled_level=order_data.get("controlled_level", "none"),
                        instructions=order_data.get("instructions", ""),
                        device_id=self.device_id,
                        status=OrderStatus.PENDING,
                    )
                    
                    self.db.add(order)
                    result.orders_created += 1
                    
                except Exception as e:
                    result.errors.append(f"Order {order_data.get('order_number')}: {str(e)}")
                    result.orders_failed += 1
            
            self.db.commit()
            result.success = result.orders_failed == 0
            
        except Exception as e:
            self.logger.error(f"Batch sync failed: {e}")
            result.errors.append(str(e))
            self.db.rollback()
        
        return result
