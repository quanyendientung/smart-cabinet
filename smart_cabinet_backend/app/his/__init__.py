"""
HIS Integration Module

Integration with Hospital Information Systems using HL7 and FHIR protocols.
"""

from app.his.hl7_parser import HL7Parser, HL7Message
from app.his.fhir_client import FHIRClient, FHIRPatient, FHIRMedicationRequest, FHIRResource
from app.his.fhir_client_extended import FHIRApiClient, FHIRAuthenticationError, FHIRValidationError
from app.his.fhir_sync_service import FhirSynchronizationService
from app.his.order_sync import OrderSynchronizer, SyncResult
from app.his.medication_lookup import MedicationLookupService

__all__ = [
    # HL7
    "HL7Parser",
    "HL7Message",
    # FHIR Base
    "FHIRClient",
    "FHIRPatient",
    "FHIRMedicationRequest",
    "FHIRResource",
    # FHIR Extended
    "FHIRApiClient",
    "FHIRAuthenticationError",
    "FHIRValidationError",
    # Sync Service
    "FhirSynchronizationService",
    # Order
    "OrderSynchronizer",
    "SyncResult",
    # Medication
    "MedicationLookupService",
]
