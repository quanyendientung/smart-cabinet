"""
FHIR Synchronization Service

Translates HL7 FHIR R4 resources into internal SQLAlchemy models.
Ensures data parity between the clinical edge environment and the central HIS.
"""

import logging
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.his.fhir_client import FHIRPatient, FHIRMedicationRequest
from app.his.fhir_client_extended import FHIRApiClient
from app.models.patient import Patient
from app.models.order import MedicationOrder, OrderItem
from app.models.medication import Medication

logger = logging.getLogger(__name__)


class FhirSynchronizationService:
    """
    Service for synchronizing FHIR resources with internal domain models.
    
    Handles:
    - Patient demographics synchronization
    - Medication order synchronization
    - Bidirectional updates
    """
    
    def __init__(self, fhir_client: FHIRApiClient):
        """
        Initialize the synchronization service.
        
        Args:
            fhir_client: Configured FHIR API client
        """
        self.fhir = fhir_client
    
    def _parse_fhir_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse FHIR date string to datetime."""
        if not date_str:
            return None
        try:
            # FHIR dates can be full datetime or just date
            if "T" in date_str:
                return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            else:
                return datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            logger.warning(f"Could not parse date: {date_str}")
            return None
    
    def _extract_patient_name(self, fhir_patient: FHIRPatient) -> tuple[str, str]:
        """
        Parse FHIR HumanName into first and last name.
        
        Args:
            fhir_patient: FHIR Patient resource
            
        Returns:
            Tuple of (first_name, last_name)
        """
        if not fhir_patient.name:
            return ("UNKNOWN", "UNKNOWN")
        
        # Find official name or use first name
        name_dict = None
        for name in fhir_patient.name:
            if isinstance(name, dict):
                if name.get("use") == "official":
                    name_dict = name
                    break
            elif hasattr(name, "use") and name.use == "official":
                name_dict = name if isinstance(name, dict) else name.__dict__
        
        if not name_dict and fhir_patient.name:
            first_name = fhir_patient.name[0]
            name_dict = first_name if isinstance(first_name, dict) else first_name.__dict__
        
        if not name_dict:
            return ("UNKNOWN", "UNKNOWN")
        
        given_list = name_dict.get("given", [])
        if isinstance(given_list, str):
            given_list = [given_list]
        first_name = given_list[0] if given_list else ""
        last_name = name_dict.get("family", "") or "UNKNOWN"
        
        return (first_name, last_name)
    
    def _get_mrn(self, fhir_patient: FHIRPatient) -> str:
        """
        Extract Medical Record Number from patient identifiers.
        
        Args:
            fhir_patient: FHIR Patient resource
            
        Returns:
            MRN value
        """
        for identifier in fhir_patient.identifier:
            if isinstance(identifier, dict):
                system = identifier.get("system", "").lower()
                value = identifier.get("value", "")
                
                # Common MRN systems
                if "mrn" in system or "medical" in system or "hospital" in system:
                    return value
                # Use first identifier if no MRN found
                if not hasattr(fhir_patient, '_mrn_cached'):
                    fhir_patient._mrn_cached = value
        
        return getattr(fhir_patient, '_mrn_cached', fhir_patient.patient_id)
    
    async def synchronize_patient(
        self, 
        db: Session, 
        mrn_system: str, 
        mrn_value: str
    ) -> Patient:
        """
        Fetch patient from HIS and upsert to internal database.
        
        Args:
            db: Database session
            mrn_system: Identifier system URI
            mrn_value: Medical Record Number value
            
        Returns:
            Synced Patient model
            
        Raises:
            ValueError: If patient not found in HIS
        """
        fhir_patient = await self.fhir.get_patient_by_identifier(mrn_system, mrn_value)
        
        if not fhir_patient:
            raise ValueError(f"Patient with MRN {mrn_value} not found in HIS")
        
        # Extract data
        first_name, last_name = self._extract_patient_name(fhir_patient)
        date_of_birth = self._parse_fhir_date(fhir_patient.birth_date)
        gender = fhir_patient.gender
        
        # Find or create patient
        internal_patient = db.query(Patient).filter(Patient.mrn == mrn_value).first()
        
        if internal_patient:
            # Update existing patient
            internal_patient.first_name = first_name
            internal_patient.last_name = last_name
            if date_of_birth:
                internal_patient.date_of_birth = date_of_birth
            if gender:
                internal_patient.gender = gender
            logger.info(f"Updated patient: {mrn_value}")
        else:
            # Create new patient
            internal_patient = Patient(
                mrn=mrn_value,
                first_name=first_name,
                last_name=last_name,
                date_of_birth=date_of_birth or datetime.utcnow(),
                gender=gender,
                is_active=True
            )
            db.add(internal_patient)
            logger.info(f"Created patient: {mrn_value}")
        
        db.commit()
        db.refresh(internal_patient)
        
        return internal_patient
    
    async def synchronize_patient_orders(
        self,
        db: Session,
        patient: Patient,
        mrn_system: str,
        mrn_value: str
    ) -> list[MedicationOrder]:
        """
        Fetch active medication orders from HIS and sync to internal database.
        
        Args:
            db: Database session
            patient: Internal Patient model
            mrn_system: Patient identifier system
            mrn_value: Medical Record Number
            
        Returns:
            List of synced MedicationOrder models
        """
        patient_reference = f"Patient/{mrn_value}"
        fhir_requests = await self.fhir.get_active_medication_requests(patient_reference)
        
        synced_orders = []
        
        for fhir_req in fhir_requests:
            # Generate order number
            order_number = f"HIS-{fhir_req.id}"
            
            # Check if order exists
            existing_order = db.query(MedicationOrder).filter(
                MedicationOrder.external_order_id == fhir_req.id
            ).first()
            
            if existing_order:
                # Update status if changed
                if fhir_req.status != "active":
                    existing_order.status = "cancelled"
                continue
            
            # Create new order
            order = MedicationOrder(
                order_number=order_number,
                external_order_id=fhir_req.id,
                patient_id=patient.id,
                status="pending",
                priority="routine",
                order_date=self._parse_fhir_date(fhir_req.authored_on) or datetime.utcnow()
            )
            
            # Extract prescriber info
            if fhir_req.requester:
                req_ref = fhir_req.requester.get("reference", "")
                order.prescriber_name = fhir_req.requester.get("display", "")
                # Extract prescriber ID if available
                if "/Practitioner/" in req_ref:
                    order.prescriber_id = req_ref.split("/")[-1]
            
            db.add(order)
            db.flush()  # Get order ID
            
            # Create order item
            order_item = OrderItem(
                order_id=order.id,
                medication_id=self._resolve_medication(db, fhir_req),
                dosage=fhir_req.dosage or "As prescribed",
                quantity=fhir_req.quantity,
                quantity_dispensed=0,
                frequency="",
                route="",
                is_active=True,
                is_dispensed=False
            )
            db.add(order_item)
            
            synced_orders.append(order)
            logger.info(f"Synced order: {order_number}")
        
        db.commit()
        return synced_orders
    
    def _resolve_medication(
        self, 
        db: Session, 
        fhir_request: FHIRMedicationRequest
    ) -> Optional[str]:
        """
        Resolve medication from FHIR request to internal medication ID.
        
        Creates a placeholder medication if not found.
        """
        med_code = fhir_request.medication_code
        med_name = fhir_request.medication_name
        
        if med_code:
            # Try to find by code
            medication = db.query(Medication).filter(
                Medication.drug_code == med_code
            ).first()
            if medication:
                return medication.id
        
        if med_name:
            # Try to find by name
            medication = db.query(Medication).filter(
                Medication.drug_name.ilike(f"%{med_name}%")
            ).first()
            if medication:
                return medication.id
            
            # Create placeholder medication
            medication = Medication(
                drug_code=med_code or f"AUTO-{hash(med_name)}",
                drug_name=med_name,
                controlled_substance=False,
                is_active=True
            )
            db.add(medication)
            db.flush()
            logger.info(f"Created placeholder medication: {med_name}")
            return medication.id
        
        return None
