"""
FHIR Synchronization Service

Translates HL7 FHIR R4 resources into internal SQLAlchemy models.
Ensures data parity between the clinical edge environment and the central HIS.

Provides defensive parsing of:
- Patient demographics (HumanName, identifier arrays)
- MedicationRequest (polymorphic medicationCodeableConcept/medicationReference)
- Dosage instructions (timing, route, frequency)
- Dispense quantity (Decimal type coercion)
- Requester (practitioner extraction)
"""

import logging
from datetime import datetime
from typing import Optional, Tuple, List, Dict, Any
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
    - Medication order synchronization (MedicationRequest -> Order)
    - Bidirectional updates with upsert semantics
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
            if "T" in date_str:
                return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            else:
                return datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            logger.warning(f"Could not parse date: {date_str}")
            return None

    def _extract_patient_name(self, fhir_patient: FHIRPatient) -> tuple[str, str]:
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

    # ========================================================================
    # Defensive FHIR Parsing Helpers (MedicationRequest mapping)
    # ========================================================================

    @staticmethod
    def _safe_get(obj: Any, *keys: str, default: Any = None) -> Any:
        """
        Safely access nested attributes/dict keys without NoneType crashes.

        Tries both attribute access (`obj.key`) and dict access (`obj["key"]`)
        so this works for both fhirclient model objects and raw JSON dicts.
        """
        for key in keys:
            if obj is None:
                return default
            if isinstance(obj, dict):
                obj = obj.get(key)
            else:
                obj = getattr(obj, key, None)
        return obj if obj is not None else default

    def _extract_medication_concept(
        self, med_req: Any
    ) -> Tuple[str, str]:
        """
        Safely extracts the medication code (e.g., RxNorm, SNOMED) and display
        string from a polymorphic FHIR MedicationRequest.

        Handles both `medicationCodeableConcept` (inline coding) and
        `medicationReference` (external reference) per FHIR R4 spec.

        Args:
            med_req: FHIR MedicationRequest resource (dict or model)

        Returns:
            Tuple of (drug_code, drug_display_name)
        """
        # medicationCodeableConcept (inline)
        concept = self._safe_get(med_req, "medicationCodeableConcept")
        if concept:
            codings = self._safe_get(concept, "coding", default=[])
            if codings:
                first = codings[0]
                code = self._safe_get(first, "code", default="UNKNOWN_CODE")
                display = self._safe_get(first, "display",
                                         default=self._safe_get(concept, "text", default="Unknown Medication"))
                return code or "UNKNOWN_CODE", display or "Unknown Medication"

        # medicationReference (external Medication resource)
        ref = self._safe_get(med_req, "medicationReference")
        if ref:
            display = self._safe_get(ref, "display", default="Referenced Medication")
            ref_id = self._safe_get(ref, "reference", default="REF")
            return f"REF-{ref_id}", display or "Unknown Medication"

        return "UNKNOWN_CODE", "Unknown Medication"

    def _extract_dosage_instructions(
        self, med_req: Any
    ) -> Tuple[str, str, str]:
        """
        Parses the FHIR Dosage array to extract dosage magnitude,
        administration route, and temporal frequency.

        Args:
            med_req: FHIR MedicationRequest resource

        Returns:
            Tuple of (dosage_text, route, frequency)
        """
        dosage_text = "As directed"
        route = "PO"           # Default Per Os
        frequency = "PRN"      # Default As Needed

        instructions = self._safe_get(med_req, "dosageInstruction", default=[])
        if not instructions:
            return dosage_text, route, frequency

        instruction = instructions[0]
        if instruction is None:
            return dosage_text, route, frequency

        # Direct text from the instruction
        dosage_text = self._safe_get(instruction, "text", default=dosage_text) or dosage_text

        # Route coding (e.g., C38192 = Oral)
        route_obj = self._safe_get(instruction, "route")
        if route_obj:
            route_codings = self._safe_get(route_obj, "coding", default=[])
            if route_codings:
                route = self._safe_get(route_codings[0], "code", default=route) or route

        # Timing frequency (e.g., BID, TID, QID, Q4H)
        timing = self._safe_get(instruction, "timing")
        if timing:
            code_obj = self._safe_get(timing, "code")
            if code_obj:
                timing_codings = self._safe_get(code_obj, "coding", default=[])
                if timing_codings:
                    frequency = self._safe_get(timing_codings[0], "code", default=frequency) or frequency

        return dosage_text, route, frequency

    def _extract_dispense_quantity(self, med_req: Any) -> int:
        """
        Extracts the authorized dispensing magnitude constraints.

        Args:
            med_req: FHIR MedicationRequest resource

        Returns:
            Authorized quantity as integer (0 if not present)
        """
        dispense_req = self._safe_get(med_req, "dispenseRequest")
        if not dispense_req:
            return 0

        quantity = self._safe_get(dispense_req, "quantity")
        if not quantity:
            return 0

        value = self._safe_get(quantity, "value")
        if value is None:
            return 0

        try:
            # FHIR Decimal may arrive as string, float, or Decimal
            return int(float(value))
        except (TypeError, ValueError):
            logger.warning(f"Could not coerce dispense quantity: {value}")
            return 0

    def _extract_prescriber(self, med_req: Any) -> Tuple[Optional[str], str]:
        """
        Extracts the prescribing practitioner from the requester field.

        Args:
            med_req: FHIR MedicationRequest resource

        Returns:
            Tuple of (practitioner_id_or_None, display_name)
        """
        requester = self._safe_get(med_req, "requester")
        if not requester:
            return None, "Unknown Provider"

        display = self._safe_get(requester, "display", default="Unknown Provider") or "Unknown Provider"
        reference = self._safe_get(requester, "reference", default="") or ""

        practitioner_id = None
        reference = reference or ""
        # FHIR Practitioner reference formats: "Practitioner/abc-123" or "https://.../Practitioner/abc-123"
        if reference.startswith("Practitioner/"):
            practitioner_id = reference.split("/")[-1]
        elif "/Practitioner/" in reference:
            practitioner_id = reference.split("/Practitioner/")[-1]

        return practitioner_id, display

    # ========================================================================
    # High-level Synchronization Operations
    # ========================================================================

    async def synchronize_medication_request_by_id(
        self,
        db: Session,
        patient: Patient,
        fhir_med_request: Any
    ) -> Optional[MedicationOrder]:
        """
        Syncs a single FHIR MedicationRequest into an internal Order.

        Defensively parses polymorphic references and nested arrays.
        Idempotent: re-running on the same FHIR id mutates the existing
        order rather than creating duplicates.

        Args:
            db: SQLAlchemy session
            patient: Internal Patient model (FK target)
            fhir_med_request: FHIR MedicationRequest resource

        Returns:
            Synced MedicationOrder or None if request is invalid
        """
        if fhir_med_request is None:
            return None

        fhir_id = self._safe_get(fhir_med_request, "id")
        if not fhir_id:
            logger.warning("MedicationRequest missing id, skipping sync")
            return None

        # Extract all data defensively
        drug_code, drug_name = self._extract_medication_concept(fhir_med_request)
        dosage, route, frequency = self._extract_dosage_instructions(fhir_med_request)
        quantity = self._extract_dispense_quantity(fhir_med_request)
        practitioner_id, prescriber_name = self._extract_prescriber(fhir_med_request)

        fhir_status = self._safe_get(fhir_med_request, "status", default="active") or "active"

        # Upsert: mutate if exists, else create
        order_number = f"HIS-{fhir_id}"
        existing_order = db.query(MedicationOrder).filter(
            MedicationOrder.external_order_id == fhir_id
        ).first()

        if existing_order:
            existing_order.status = fhir_status if fhir_status == "active" else "cancelled"
            existing_order.prescriber_name = prescriber_name
            db.commit()
            logger.debug(f"FHIR Sync: Updated existing order {order_number}")
            return existing_order

        # Create new order
        order = MedicationOrder(
            order_number=order_number,
            external_order_id=fhir_id,
            patient_id=patient.id,
            prescriber_id=practitioner_id,
            prescriber_name=prescriber_name,
            status="pending",
            priority="routine",
            order_date=self._parse_fhir_date(
                self._safe_get(fhir_med_request, "authoredOn")
            ) or datetime.utcnow(),
        )
        db.add(order)
        db.flush()

        # Create order item
        medication_id = self._resolve_medication_from_code(db, drug_code, drug_name)
        if medication_id:
            order_item = OrderItem(
                order_id=order.id,
                medication_id=medication_id,
                dosage=dosage,
                quantity=quantity,
                quantity_dispensed=0,
                frequency=frequency,
                route=route,
                instructions=dosage,
                is_active=True,
                is_dispensed=False,
            )
            db.add(order_item)

        db.commit()
        logger.info(f"FHIR Sync: Created order {order_number} for patient {patient.mrn}")
        return order

    async def synchronize_medication_requests(
        self,
        db: Session,
        patient: Patient
    ) -> List[MedicationOrder]:
        """
        Queries the HIS for active FHIR MedicationRequests bound to the given
        patient and upserts each into the internal order repository.

        Args:
            db: SQLAlchemy session
            patient: Internal Patient model

        Returns:
            List of synced MedicationOrder entities
        """
        patient_reference = f"Patient/{patient.mrn}"
        fhir_med_requests = await self.fhir.get_active_medication_requests(patient_reference)

        logger.info(
            f"FHIR Sync: Discovered {len(fhir_med_requests)} active "
            f"prescriptions for MRN: {patient.mrn}"
        )

        synced: List[MedicationOrder] = []
        for med_req in fhir_med_requests:
            order = await self.synchronize_medication_request_by_id(db, patient, med_req)
            if order:
                synced.append(order)

        return synced

    def _resolve_medication_from_code(
        self,
        db: Session,
        drug_code: str,
        drug_name: str
    ) -> Optional[str]:
        """
        Resolve a medication by RxNorm code or display name.

        Creates a placeholder medication record if not found.
        """
        if drug_code and drug_code != "UNKNOWN_CODE":
            medication = db.query(Medication).filter(
                Medication.drug_code == drug_code
            ).first()
            if medication:
                return medication.id

        if drug_name and drug_name != "Unknown Medication":
            medication = db.query(Medication).filter(
                Medication.drug_name.ilike(f"%{drug_name}%")
            ).first()
            if medication:
                return medication.id

            # Auto-create placeholder
            medication = Medication(
                drug_code=drug_code if drug_code != "UNKNOWN_CODE" else f"AUTO-{hash(drug_name)}",
                drug_name=drug_name,
                controlled_substance=False,
                is_active=True,
            )
            db.add(medication)
            db.flush()
            logger.info(f"Auto-created medication: {drug_name}")
            return medication.id

        return None
