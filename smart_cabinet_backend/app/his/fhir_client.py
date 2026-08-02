"""
FHIR Client

Client for HL7 FHIR R4 API integration.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import httpx


logger = logging.getLogger(__name__)


@dataclass
class FHIRResource:
    """Base FHIR resource structure."""
    resource_type: str
    id: str = ""
    meta: dict = field(default_factory=dict)
    data: dict = field(default_factory=dict)


@dataclass
class FHIRPatient:
    """FHIR Patient resource."""
    id: str
    identifier: list[dict] = field(default_factory=list)
    name: list[dict] = field(default_factory=list)
    birth_date: str = ""
    gender: str = ""
    address: list[dict] = field(default_factory=list)
    telecom: list[dict] = field(default_factory=list)
    
    @property
    def full_name(self) -> str:
        """Get full name from FHIR name array."""
        for name in self.name:
            if name.get("use") == "official" or not self.name.index(name):
                given = " ".join(name.get("given", []))
                family = name.get("family", "")
                return f"{given} {family}".strip()
        return ""
    
    @property
    def patient_id(self) -> str:
        """Get patient identifier."""
        if self.identifier:
            return self.identifier[0].get("value", "")
        return self.id


@dataclass
class FHIRMedicationRequest:
    """FHIR MedicationRequest resource."""
    id: str
    status: str
    intent: str
    medication_codeable_concept: dict = field(default_factory=dict)
    medication_reference: dict = field(default_factory=dict)
    subject: dict = field(default_factory=dict)
    authored_on: str = ""
    requester: dict = field(default_factory=dict)
    dosage_instruction: list[dict] = field(default_factory=list)
    dispense_request: dict = field(default_factory=dict)
    
    @property
    def medication_name(self) -> str:
        """Get medication display name."""
        if self.medication_codeable_concept:
            return self.medication_codeable_concept.get("text", "")
        return ""
    
    @property
    def medication_code(self) -> str:
        """Get medication code."""
        coding = self.medication_codeable_concept.get("coding", [])
        if coding:
            return coding[0].get("code", "")
        return ""
    
    @property
    def patient_id(self) -> str:
        """Get patient reference."""
        ref = self.subject.get("reference", "")
        return ref.replace("Patient/", "")
    
    @property
    def quantity(self) -> int:
        """Get dispense quantity."""
        quantity = self.dispense_request.get("quantity", {})
        value = quantity.get("value", 1)
        return int(value)
    
    @property
    def dosage(self) -> str:
        """Get dosage instruction."""
        if self.dosage_instruction:
            text = self.dosage_instruction[0].get("text", "")
            timing = self.dosage_instruction[0].get("timing", {})
            code = timing.get("code", {})
            return code.get("text", text)
        return ""


class FHIRClient:
    """
    FHIR R4 client for Hospital Information System integration.
    
    Supports:
    - Patient lookup
    - MedicationRequest search
    - Medication lookup
    """
    
    def __init__(
        self,
        base_url: str,
        api_key: Optional[str] = None,
        timeout: int = 30
    ):
        """
        Initialize FHIR client.
        
        Args:
            base_url: FHIR server base URL
            api_key: Optional API key for authentication
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.logger = logging.getLogger(__name__)
        
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            headers=self._get_headers()
        )
    
    def _get_headers(self) -> dict:
        """Get request headers."""
        headers = {
            "Accept": "application/fhir+json",
            "Content-Type": "application/fhir+json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers
    
    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def get_patient(self, patient_id: str) -> Optional[FHIRPatient]:
        """
        Get patient by ID.
        
        Args:
            patient_id: Patient identifier
            
        Returns:
            FHIRPatient or None if not found
        """
        try:
            response = await self._client.get(f"/Patient/{patient_id}")
            response.raise_for_status()
            
            data = response.json()
            return self._parse_patient(data)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                self.logger.warning(f"Patient not found: {patient_id}")
                return None
            self.logger.error(f"FHIR error: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Error fetching patient: {e}")
            raise
    
    async def search_patients(
        self,
        identifier: Optional[str] = None,
        name: Optional[str] = None,
        birthdate: Optional[str] = None
    ) -> list[FHIRPatient]:
        """
        Search for patients.
        
        Args:
            identifier: Patient identifier (MRN, SSN, etc.)
            name: Patient name (partial match)
            birthdate: Birth date (YYYY-MM-DD)
            
        Returns:
            List of matching patients
        """
        params = {}
        if identifier:
            params["identifier"] = identifier
        if name:
            params["name"] = name
        if birthdate:
            params["birthdate"] = birthdate
        
        try:
            response = await self._client.get("/Patient", params=params)
            response.raise_for_status()
            
            bundle = response.json()
            patients = []
            
            for entry in bundle.get("entry", []):
                resource = entry.get("resource", {})
                patient = self._parse_patient(resource)
                if patient:
                    patients.append(patient)
            
            return patients
        except Exception as e:
            self.logger.error(f"Error searching patients: {e}")
            raise
    
    async def get_medication_requests(
        self,
        patient_id: Optional[str] = None,
        status: Optional[str] = None,
        authored_after: Optional[datetime] = None
    ) -> list[FHIRMedicationRequest]:
        """
        Get medication requests (orders).
        
        Args:
            patient_id: Filter by patient
            status: Filter by status (active, completed, etc.)
            authored_after: Get orders authored after this date
            
        Returns:
            List of medication requests
        """
        params = {}
        if patient_id:
            params["patient"] = patient_id
        if status:
            params["status"] = status
        if authored_after:
            params["authoredon"] = f"ge{authored_after.isoformat()}"
        
        try:
            response = await self._client.get("/MedicationRequest", params=params)
            response.raise_for_status()
            
            bundle = response.json()
            requests = []
            
            for entry in bundle.get("entry", []):
                resource = entry.get("resource", {})
                med_request = self._parse_medication_request(resource)
                if med_request:
                    requests.append(med_request)
            
            return requests
        except Exception as e:
            self.logger.error(f"Error fetching medication requests: {e}")
            raise
    
    async def get_active_medications(self, patient_id: str) -> list[FHIRMedicationRequest]:
        """
        Get active medication orders for a patient.
        
        Args:
            patient_id: Patient identifier
            
        Returns:
            List of active medication requests
        """
        return await self.get_medication_requests(
            patient_id=patient_id,
            status="active"
        )
    
    async def get_medication(self, medication_id: str) -> Optional[dict]:
        """
        Get medication by ID.
        
        Args:
            medication_id: Medication identifier
            
        Returns:
            Medication resource or None
        """
        try:
            response = await self._client.get(f"/Medication/{medication_id}")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            raise
        except Exception as e:
            self.logger.error(f"Error fetching medication: {e}")
            raise
    
    async def search_medications(
        self,
        code: Optional[str] = None,
        name: Optional[str] = None
    ) -> list[dict]:
        """
        Search for medications.
        
        Args:
            code: Medication code (RxNorm, etc.)
            name: Medication name
            
        Returns:
            List of matching medications
        """
        params = {}
        if code:
            params["code"] = code
        if name:
            params["name"] = name
        
        try:
            response = await self._client.get("/Medication", params=params)
            response.raise_for_status()
            
            bundle = response.json()
            medications = []
            
            for entry in bundle.get("entry", []):
                medications.append(entry.get("resource", {}))
            
            return medications
        except Exception as e:
            self.logger.error(f"Error searching medications: {e}")
            raise
    
    def _parse_patient(self, data: dict) -> Optional[FHIRPatient]:
        """Parse FHIR Patient resource."""
        if not data:
            return None
        
        return FHIRPatient(
            id=data.get("id", ""),
            identifier=data.get("identifier", []),
            name=data.get("name", []),
            birth_date=data.get("birthDate", ""),
            gender=data.get("gender", ""),
            address=data.get("address", []),
            telecom=data.get("telecom", [])
        )
    
    def _parse_medication_request(self, data: dict) -> Optional[FHIRMedicationRequest]:
        """Parse FHIR MedicationRequest resource."""
        if not data or data.get("resourceType") != "MedicationRequest":
            return None
        
        return FHIRMedicationRequest(
            id=data.get("id", ""),
            status=data.get("status", ""),
            intent=data.get("intent", ""),
            medication_codeable_concept=data.get("medicationCodeableConcept", {}),
            medication_reference=data.get("medicationReference", {}),
            subject=data.get("subject", {}),
            authored_on=data.get("authoredOn", ""),
            requester=data.get("requester", {}),
            dosage_instruction=data.get("dosageInstruction", []),
            dispense_request=data.get("dispenseRequest", {})
        )
