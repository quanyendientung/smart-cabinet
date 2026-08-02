"""
FHIR R4 Client with OAuth2 Authentication

Asynchronous client for HL7 FHIR R4 compliant Hospital Information Systems.
Provides machine-to-machine OAuth2 authentication and strict schema validation.
"""

import logging
from typing import Optional, Dict, Any
import httpx
from fhir.resources.patient import Patient as FHIRPatientResource
from fhir.resources.medicationrequest import MedicationRequest as FHIRMedicationRequestResource
from fhir.resources.bundle import Bundle as FHIRBundle
from fhir.resources.operationoutcome import OperationOutcome

from app.his.fhir_client import FHIRClient, FHIRPatient, FHIRMedicationRequest

logger = logging.getLogger(__name__)


class FHIRAuthenticationError(Exception):
    """Raised when FHIR authentication fails."""
    pass


class FHIRValidationError(Exception):
    """Raised when FHIR resource validation fails."""
    pass


class FHIRApiClient(FHIRClient):
    """
    Enhanced FHIR R4 client with OAuth2 Client Credentials authentication.
    
    Extends the base FHIRClient with:
    - OAuth2 token management
    - Automatic token refresh
    - Strict FHIR resource validation using fhir.resources
    """
    
    def __init__(
        self,
        base_url: str,
        client_id: str,
        client_secret: str,
        token_url: str,
        api_key: Optional[str] = None,
        timeout: int = 30
    ):
        """
        Initialize FHIR API client with OAuth2 authentication.
        
        Args:
            base_url: FHIR server base URL
            client_id: OAuth2 client ID
            client_secret: OAuth2 client secret
            token_url: OAuth2 token endpoint URL
            api_key: Optional API key (if not using OAuth2)
            timeout: Request timeout in seconds
        """
        super().__init__(base_url=base_url, api_key=api_key, timeout=timeout)
        self.client_id = client_id
        self.client_secret = client_secret
        self.token_url = token_url
        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[float] = None
    
    async def _authenticate(self) -> None:
        """
        Acquires OAuth2 Bearer token via Client Credentials grant flow.
        
        Raises:
            FHIRAuthenticationError: If authentication fails
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as auth_client:
                response = await auth_client.post(
                    self.token_url,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "scope": "system/*.read"
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"}
                )
                response.raise_for_status()
                
                token_data = response.json()
                self._access_token = token_data.get("access_token")
                
                # Calculate token expiry
                expires_in = token_data.get("expires_in", 3600)
                import time
                self._token_expires_at = time.time() + expires_in - 60  # 60s buffer
                
                logger.info("Successfully acquired FHIR OAuth2 authorization token")
                
        except httpx.HTTPStatusError as e:
            logger.critical(f"FHIR OAuth2 authentication failed: {e.response.status_code}")
            raise FHIRAuthenticationError(f"Authentication failed: {e}") from e
        except Exception as e:
            logger.critical(f"FHIR authentication error: {e}")
            raise FHIRAuthenticationError(f"Authentication error: {e}") from e
    
    def _get_auth_headers(self) -> dict:
        """Get headers with OAuth2 Bearer token."""
        headers = self._get_headers().copy()
        if self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"
        return headers
    
    async def _ensure_authenticated(self) -> None:
        """Ensure valid authentication token is available."""
        import time
        if not self._access_token or (
            self._token_expires_at and time.time() >= self._token_expires_at
        ):
            await self._authenticate()
    
    async def get_patient_by_identifier(
        self, 
        system: str, 
        value: str
    ) -> Optional[FHIRPatient]:
        """
        Queries the HIS for a patient using their identifier (e.g., MRN).
        
        Args:
            system: Identifier system (e.g., "urn:oid:2.16.840.1.113883.3.72.5")
            value: Identifier value (e.g., patient MRN)
            
        Returns:
            FHIRPatient if found, None otherwise
        """
        await self._ensure_authenticated()
        
        params = {"identifier": f"{system}|{value}"}
        
        try:
            response = await self._client.get(
                "/Patient",
                params=params,
                headers=self._get_auth_headers()
            )
            
            # Handle token expiry
            if response.status_code == 401:
                logger.warning("FHIR token expired. Re-authenticating...")
                await self._authenticate()
                response = await self._client.get(
                    "/Patient",
                    params=params,
                    headers=self._get_auth_headers()
                )
            
            response.raise_for_status()
            
            bundle = response.json()
            entries = bundle.get("entry", [])
            
            if not entries:
                return None
            
            # Parse and validate using fhir.resources
            patient_resource = FHIRPatientResource.parse_obj(entries[0]["resource"])
            return self._parse_patient(patient_resource.dict())
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.warning(f"Patient not found: {system}|{value}")
                return None
            raise
        except Exception as e:
            logger.error(f"Error fetching patient: {e}")
            raise
    
    async def get_active_medication_requests(
        self, 
        patient_reference: str
    ) -> list[FHIRMedicationRequest]:
        """
        Retrieves active MedicationRequests for a patient.
        
        Args:
            patient_reference: Patient reference (e.g., "Patient/123")
            
        Returns:
            List of active MedicationRequests
        """
        await self._ensure_authenticated()
        
        params = {
            "patient": patient_reference,
            "status": "active"
        }
        
        try:
            response = await self._client.get(
                "/MedicationRequest",
                params=params,
                headers=self._get_auth_headers()
            )
            
            if response.status_code == 401:
                logger.warning("FHIR token expired. Re-authenticating...")
                await self._authenticate()
                response = await self._client.get(
                    "/MedicationRequest",
                    params=params,
                    headers=self._get_auth_headers()
                )
            
            response.raise_for_status()
            
            bundle = response.json()
            requests = []
            
            for entry in bundle.get("entry", []):
                resource = entry["resource"]
                # Validate using fhir.resources
                FHIRMedicationRequestResource.parse_obj(resource)
                requests.append(self._parse_medication_request(resource))
            
            return requests
            
        except Exception as e:
            logger.error(f"Error fetching medication requests: {e}")
            raise
    
    def validate_resource(self, resource_type: str, data: dict) -> bool:
        """
        Validates a FHIR resource against the R4 specification.
        
        Args:
            resource_type: FHIR resource type (e.g., "Patient")
            data: Resource data to validate
            
        Returns:
            True if valid
            
        Raises:
            FHIRValidationError: If validation fails
        """
        try:
            if resource_type == "Patient":
                FHIRPatientResource.parse_obj(data)
            elif resource_type == "MedicationRequest":
                FHIRMedicationRequestResource.parse_obj(data)
            elif resource_type == "Bundle":
                FHIRBundle.parse_obj(data)
            return True
        except Exception as e:
            raise FHIRValidationError(f"Invalid {resource_type}: {e}") from e
