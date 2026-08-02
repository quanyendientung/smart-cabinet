"""
FHIR R4 Client
Handles all FHIR server communication
"""

import json
import logging
from typing import Any, Dict, List, Optional, Type, TypeVar
from urllib.parse import urljoin
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from .models.fhir_models import (
    Patient,
    Medication,
    MedicationRequest,
    MedicationDispense,
    AuditEvent,
    Subscription,
    Reference,
    CodeableConcept,
    Resource,
)

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=Resource)


class FHIRClientError(Exception):
    """FHIR Client Error"""
    pass


class FHIRAuthenticationError(FHIRClientError):
    """FHIR Authentication Error"""
    pass


class FHIRResourceNotFoundError(FHIRClientError):
    """FHIR Resource Not Found Error"""
    pass


class FHIRValidationError(FHIRClientError):
    """FHIR Validation Error"""
    pass


class FHIRBundle:
    """FHIR Bundle Container"""
    
    def __init__(self, data: Dict[str, Any]):
        self.resource_type = data.get("resourceType")
        self.type = data.get("type", "searchset")
        self.total = data.get("total", 0)
        self.link = data.get("link", [])
        self.entry = data.get("entry", [])
        
    @property
    def resources(self) -> List[Dict[str, Any]]:
        """Get all resources from bundle"""
        return [entry.get("resource", {}) for entry in self.entry]
    
    @property
    def has_more(self) -> bool:
        """Check if there are more results"""
        for link_item in self.link:
            if link_item.get("relation") == "next":
                return True
        return False
    
    def get_next_url(self) -> Optional[str]:
        """Get URL for next page"""
        for link_item in self.link:
            if link_item.get("relation") == "next":
                return link_item.get("url")
        return None


class FHIRClient:
    """FHIR R4 Client for HIS Integration"""
    
    def __init__(
        self,
        base_url: str,
        auth_type: str = "oauth2",
        timeout: int = 30,
        max_retries: int = 3,
    ):
        self.base_url = base_url.rstrip("/")
        self.auth_type = auth_type
        self.timeout = timeout
        self.max_retries = max_retries
        self._client: Optional[httpx.AsyncClient] = None
        self._access_token: Optional[str] = None
        
    async def __aenter__(self):
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
        
    async def connect(self):
        """Initialize HTTP client"""
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={
                "Accept": "application/fhir+json",
                "Content-Type": "application/fhir+json",
            },
        )
        
    async def close(self):
        """Close HTTP client"""
        if self._client:
            await self._client.aclose()
            self._client = None
            
    def set_access_token(self, token: str):
        """Set OAuth2 access token"""
        self._access_token = token
        if self._client:
            self._client.headers["Authorization"] = f"Bearer {token}"
            
    async def authenticate(
        self,
        token_url: str,
        client_id: str,
        client_secret: str,
        scope: str = "system/*.read",
    ) -> str:
        """
        Authenticate with FHIR server using OAuth2
        Returns access token
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    token_url,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "scope": scope,
                    },
                )
                
                if response.status_code == 200:
                    data = response.json()
                    self.set_access_token(data["access_token"])
                    return data["access_token"]
                else:
                    raise FHIRAuthenticationError(
                        f"Authentication failed: {response.status_code} - {response.text}"
                    )
                    
        except httpx.RequestError as e:
            raise FHIRAuthenticationError(f"Authentication request failed: {str(e)}")
            
    def _validate_resource(self, resource: Resource) -> None:
        """Validate FHIR resource"""
        if not resource.resourceType:
            raise FHIRValidationError("Resource type is required")
            
    def _parse_resource(
        self,
        data: Dict[str, Any],
        resource_class: Type[T]
    ) -> T:
        """Parse FHIR resource from JSON"""
        try:
            return resource_class(**data)
        except Exception as e:
            logger.error(f"Failed to parse {resource_class.__name__}: {e}")
            raise FHIRValidationError(f"Invalid resource data: {str(e)}")
            
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10)
    )
    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Make HTTP request to FHIR server"""
        if not self._client:
            raise FHIRClientError("Client not connected. Call connect() first.")
            
        url = urljoin(f"{self.base_url}/", path.lstrip("/"))
        
        try:
            response = await self._client.request(
                method=method,
                url=url,
                params=params,
                json=data,
            )
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 201:
                return response.json()
            elif response.status_code == 404:
                raise FHIRResourceNotFoundError(f"Resource not found: {path}")
            elif response.status_code == 400:
                raise FHIRValidationError(f"Validation error: {response.text}")
            elif response.status_code == 401:
                raise FHIRAuthenticationError("Authentication required")
            else:
                raise FHIRClientError(
                    f"FHIR request failed: {response.status_code} - {response.text}"
                )
                
        except httpx.RequestError as e:
            logger.error(f"FHIR request error: {e}")
            raise FHIRClientError(f"Request failed: {str(e)}")
            
    # ========================================
    # Patient Operations
    # ========================================
    
    async def search_patients(
        self,
        identifier: Optional[str] = None,
        name: Optional[str] = None,
        birthdate: Optional[str] = None,
        gender: Optional[str] = None,
        _count: int = 50,
    ) -> FHIRBundle:
        """
        Search for patients
        
        Args:
            identifier: Patient identifier (e.g., MRN)
            name: Patient name (partial match)
            birthdate: Birth date (YYYY-MM-DD format)
            gender: Gender (male/female/other)
            _count: Number of results
            
        Returns:
            FHIRBundle with matching patients
        """
        params = {"_count": _count}
        
        if identifier:
            params["identifier"] = identifier
        if name:
            params["name"] = name
        if birthdate:
            params["birthdate"] = birthdate
        if gender:
            params["gender"] = gender
            
        data = await self._request("GET", "/Patient", params=params)
        return FHIRBundle(data)
    
    async def get_patient(self, patient_id: str) -> Patient:
        """
        Get patient by ID
        
        Args:
            patient_id: Patient resource ID
            
        Returns:
            Patient resource
        """
        data = await self._request("GET", f"/Patient/{patient_id}")
        return self._parse_resource(data, Patient)
    
    async def create_patient(self, patient: Patient) -> Patient:
        """
        Create new patient
        
        Args:
            patient: Patient resource to create
            
        Returns:
            Created patient with ID
        """
        self._validate_resource(patient)
        data = await self._request("POST", "/Patient", data=patient.dict(exclude_none=True))
        return self._parse_resource(data, Patient)
    
    async def update_patient(self, patient: Patient) -> Patient:
        """
        Update existing patient
        
        Args:
            patient: Patient resource with ID
            
        Returns:
            Updated patient
        """
        if not patient.id:
            raise FHIRValidationError("Patient ID is required for update")
            
        self._validate_resource(patient)
        data = await self._request(
            "PUT",
            f"/Patient/{patient.id}",
            data=patient.dict(exclude_none=True)
        )
        return self._parse_resource(data, Patient)
    
    # ========================================
    # Medication Request Operations (Orders)
    # ========================================
    
    async def search_medication_requests(
        self,
        patient_id: Optional[str] = None,
        status: Optional[str] = None,
        authored_after: Optional[str] = None,
        authored_before: Optional[str] = None,
        _count: int = 50,
    ) -> FHIRBundle:
        """
        Search medication requests (orders)
        
        Args:
            patient_id: Filter by patient
            status: Filter by status
            authored_after: Orders after date
            authored_before: Orders before date
            _count: Number of results
        """
        params = {"_count": _count}
        
        if patient_id:
            params["patient"] = patient_id
        if status:
            params["status"] = status
        if authored_after:
            params["authoredon"] = f"ge{authored_after}"
        if authored_before:
            params["authoredon"] = f"le{authored_before}"
            
        data = await self._request("GET", "/MedicationRequest", params=params)
        return FHIRBundle(data)
    
    async def get_medication_request(self, request_id: str) -> MedicationRequest:
        """Get medication request by ID"""
        data = await self._request("GET", f"/MedicationRequest/{request_id}")
        return self._parse_resource(data, MedicationRequest)
    
    async def create_medication_request(
        self,
        request: MedicationRequest
    ) -> MedicationRequest:
        """Create new medication request"""
        self._validate_resource(request)
        data = await self._request(
            "POST",
            "/MedicationRequest",
            data=request.dict(exclude_none=True)
        )
        return self._parse_resource(data, MedicationRequest)
    
    async def update_medication_request(
        self,
        request: MedicationRequest
    ) -> MedicationRequest:
        """Update medication request"""
        if not request.id:
            raise FHIRValidationError("Request ID is required for update")
            
        data = await self._request(
            "PUT",
            f"/MedicationRequest/{request.id}",
            data=request.dict(exclude_none=True)
        )
        return self._parse_resource(data, MedicationRequest)
    
    async def update_medication_request_status(
        self,
        request_id: str,
        status: str,
        status_reason: Optional[str] = None
    ) -> MedicationRequest:
        """
        Update medication request status
        
        Args:
            request_id: Request ID
            status: New status
            status_reason: Reason for status change
        """
        data = await self._request(
            "PATCH",
            f"/MedicationRequest/{request_id}",
            data=[
                {"op": "replace", "path": "/status", "value": status},
                *([{"op": "replace", "path": "/statusReason", "value": status_reason}]
                  if status_reason else [])
            ]
        )
        return self._parse_resource(data, MedicationRequest)
    
    # ========================================
    # Medication Dispense Operations
    # ========================================
    
    async def search_dispenses(
        self,
        patient_id: Optional[str] = None,
        prescription_id: Optional[str] = None,
        status: Optional[str] = None,
        when_handed_over_after: Optional[str] = None,
        _count: int = 50,
    ) -> FHIRBundle:
        """Search medication dispense records"""
        params = {"_count": _count}
        
        if patient_id:
            params["patient"] = patient_id
        if prescription_id:
            params["prescription"] = prescription_id
        if status:
            params["status"] = status
        if when_handed_over_after:
            params["whenhandedover"] = f"ge{when_handed_over_after}"
            
        data = await self._request("GET", "/MedicationDispense", params=params)
        return FHIRBundle(data)
    
    async def create_dispense(
        self,
        dispense: MedicationDispense
    ) -> MedicationDispense:
        """Create medication dispense record"""
        self._validate_resource(dispense)
        data = await self._request(
            "POST",
            "/MedicationDispense",
            data=dispense.dict(exclude_none=True)
        )
        return self._parse_resource(data, MedicationDispense)
    
    # ========================================
    # Subscription Operations
    # ========================================
    
    async def create_subscription(
        self,
        criteria: str,
        channel_type: str = "rest-hook",
        endpoint: Optional[str] = None,
    ) -> Subscription:
        """
        Create subscription for real-time updates
        
        Args:
            criteria: FHIR search criteria
            channel_type: Channel type (rest-hook, websocket)
            endpoint: Webhook endpoint URL
        """
        subscription_data = {
            "resourceType": "Subscription",
            "status": "active",
            "reason": "Smart Cabinet Integration",
            "criteria": criteria,
            "channel": {
                "type": channel_type,
                "endpoint": endpoint,
            },
        }
        
        data = await self._request("POST", "/Subscription", data=subscription_data)
        return self._parse_resource(data, Subscription)
    
    async def delete_subscription(self, subscription_id: str) -> None:
        """Delete subscription"""
        await self._request("DELETE", f"/Subscription/{subscription_id}")
        
    # ========================================
    # Batch/Transaction Operations
    # ========================================
    
    async def execute_batch(
        self,
        requests: List[Dict[str, Any]]
    ) -> FHIRBundle:
        """
        Execute batch transaction
        
        Args:
            requests: List of FHIR operations
        """
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "entry": requests,
        }
        
        data = await self._request("POST", "/", data=bundle)
        return FHIRBundle(data)
    
    # ========================================
    # Capability Statement
    # ========================================
    
    async def get_capability_statement(self) -> Dict[str, Any]:
        """Get server capability statement"""
        return await self._request("GET", "/metadata")
    
    async def check_server_health(self) -> bool:
        """Check if FHIR server is healthy"""
        try:
            await self._request("GET", "/health")
            return True
        except Exception:
            return False
