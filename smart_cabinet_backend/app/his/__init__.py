"""
HIS Integration Module

Integration with Hospital Information Systems using HL7 and FHIR protocols.
"""

from app.his.hl7_parser import HL7Parser, HL7Message
from app.his.fhir_client import FHIRClient, FHIRResource
from app.his.order_sync import OrderSynchronizer, SyncResult
from app.his.medication_lookup import MedicationLookupService

__all__ = [
    "HL7Parser",
    "HL7Message",
    "FHIRClient",
    "FHIRResource",
    "OrderSynchronizer",
    "SyncResult",
    "MedicationLookupService",
]
