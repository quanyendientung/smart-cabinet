"""
FHIR R4 Resource Models
Based on HL7 FHIR R4 Specification
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class FHIRResourceType(str, Enum):
    """FHIR R4 Resource Types"""
    PATIENT = "Patient"
    MEDICATION = "Medication"
    MEDICATION_REQUEST = "MedicationRequest"
    MEDICATION_DISPENSE = "MedicationDispense"
    PRACTITIONER = "Practitioner"
    ORGANIZATION = "Organization"
    AUDIT_EVENT = "AuditEvent"
    SUBSCRIPTION = "Subscription"


class ResourceType(str, Enum):
    """FHIR Resource Type Codes"""
    PATIENT = "Patient"
    MEDICATION = "Medication"
    MEDICATION_REQUEST = "MedicationRequest"
    MEDICATION_DISPENSE = "MedicationDispense"


class AddressUse(str, Enum):
    """Address Use Codes"""
    HOME = "home"
    WORK = "work"
    TEMP = "temp"
    OLD = "old"
    BILLING = "billing"


class AddressType(str, Enum):
    """Address Type Codes"""
    POSTAL = "postal"
    PHYSICAL = "physical"
    BOTH = "both"


class IdentifierUse(str, Enum):
    """Identifier Use Codes"""
    USUAL = "usual"
    OFFICIAL = "official"
    TEMP = "temp"
    SECONDARY = "secondary"
    OLD = "old"


class ContactPointUse(str, Enum):
    """Contact Point Use Codes"""
    HOME = "home"
    WORK = "work"
    TEMP = "temp"
    OLD = "old"
    MOBILE = "mobile"


class ContactPointSystem(str, Enum):
    """Contact Point System Codes"""
    PHONE = "phone"
    FAX = "fax"
    EMAIL = "email"
    PAGER = "pager"
    URL = "url"
    SMS = "sms"
    OTHER = "other"


class AdministrativeGender(str, Enum):
    """Administrative Gender Codes"""
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    UNKNOWN = "unknown"


classmaritalStatus(str, Enum):
    """Marital Status Codes"""
    MARRIED = "M"
    SINGLE = "S"
    DIVORCED = "D"
    WIDOWED = "W"
    UNMARRIED = "U"
    UNKNOWN = "UNK"


class NarrativeStatus(str, Enum):
    """Narrative Status Codes"""
    GENERATED = "generated"
    EXTENSIONS = "extensions"
    ADDITIONAL = "additional"
    EMPTY = "empty"


class Identifier(BaseModel):
    """FHIR Identifier"""
    use: Optional[IdentifierUse] = None
    type: Optional[Dict[str, Any]] = None
    system: Optional[str] = None
    value: str
    period: Optional[Dict[str, Any]] = None


class CodeableConcept(BaseModel):
    """FHIR Codeable Concept"""
    coding: Optional[List[Dict[str, Any]]] = None
    text: Optional[str] = None


class HumanName(BaseModel):
    """FHIR Human Name"""
    use: Optional[str] = None
    text: Optional[str] = None
    family: Optional[str] = None
    given: Optional[List[str]] = None
    prefix: Optional[List[str]] = None
    suffix: Optional[List[str]] = None
    period: Optional[Dict[str, Any]] = None


class Address(BaseModel):
    """FHIR Address"""
    use: Optional[AddressUse] = None
    type: Optional[AddressType] = None
    text: Optional[str] = None
    line: Optional[List[str]] = None
    city: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    postalCode: Optional[str] = None
    country: Optional[str] = None
    period: Optional[Dict[str, Any]] = None


class ContactPoint(BaseModel):
    """FHIR Contact Point"""
    system: Optional[ContactPointSystem] = None
    value: Optional[str] = None
    use: Optional[ContactPointUse] = None
    rank: Optional[int] = None
    period: Optional[Dict[str, Any]] = None


class Reference(BaseModel):
    """FHIR Reference"""
    reference: Optional[str] = None
    type: Optional[str] = None
    identifier: Optional[Identifier] = None
    display: Optional[str] = None


class Period(BaseModel):
    """FHIR Period"""
    start: Optional[datetime] = None
    end: Optional[datetime] = None


class Annotation(BaseModel):
    """FHIR Annotation"""
    authorReference: Optional[Reference] = None
    authorString: Optional[str] = None
    time: Optional[datetime] = None
    text: str


class Quantity(BaseModel):
    """FHIR Quantity"""
    value: Optional[float] = None
    comparator: Optional[str] = None  # <, <=, >=, >
    unit: Optional[str] = None
    system: Optional[str] = None
    code: Optional[str] = None


class Ratio(BaseModel):
    """FHIR Ratio"""
    numerator: Optional[Quantity] = None
    denominator: Optional[Quantity] = None


class Resource(BaseModel):
    """Base FHIR Resource"""
    resourceType: ResourceType
    id: Optional[str] = None
    meta: Optional[Dict[str, Any]] = None
    implicitRules: Optional[str] = None
    language: Optional[str] = None

    class Config:
        use_enum_values = True


class Patient(Resource):
    """FHIR Patient Resource"""
    resourceType: ResourceType = ResourceType.PATIENT
    
    identifier: Optional[List[Identifier]] = None
    active: Optional[bool] = True
    name: Optional[List[HumanName]] = None
    telecom: Optional[List[ContactPoint]] = None
    gender: Optional[AdministrativeGender] = None
    birthDate: Optional[str] = None  # YYYY-MM-DD format
    deceasedBoolean: Optional[bool] = None
    deceasedDateTime: Optional[datetime] = None
    address: Optional[List[Address]] = None
    maritalStatus: Optional[CodeableConcept] = None
    contact: Optional[List[Dict[str, Any]]] = None
    communication: Optional[List[Dict[str, Any]]] = None
    generalPractitioner: Optional[List[Reference]] = None
    managingOrganization: Optional[Reference] = None
    
    # Custom fields for Smart Cabinet
    medical_record_number: Optional[str] = None
    allergies: Optional[List[str]] = None
    conditions: Optional[List[str]] = None


class Medication(Resource):
    """FHIR Medication Resource"""
    resourceType: ResourceType = ResourceType.MEDICATION
    
    identifier: Optional[List[Identifier]] = None
    code: Optional[CodeableConcept] = None
    status: Optional[str] = "active"
    manufacturer: Optional[Reference] = None
    form: Optional[CodeableConcept] = None
    amount: Optional[Ratio] = None
    ingredient: Optional[List[Dict[str, Any]]] = None
    batch: Optional[Dict[str, Any]] = None
    
    # Smart Cabinet specific
    drug_code: Optional[str] = None
    ndc_code: Optional[str] = None
    upc_code: Optional[str] = None
    controlled_schedule: Optional[str] = None


class MedicationRequestStatus(str, Enum):
    """Medication Request Status Codes"""
    ACTIVE = "active"
    ON_HOLD = "on-hold"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    ENTERED_IN_ERROR = "entered-in-error"
    STOPPED = "stopped"
    DRAFT = "draft"
    UNKNOWN = "unknown"


class MedicationRequestIntent(str, Enum):
    """Medication Request Intent Codes"""
    PROPOSAL = "proposal"
    PLAN = "plan"
    ORDER = "order"
    ORIGINAL_ORDER = "original-order"
    REFLEX_ORDER = "reflex-order"
    FILLER_ORDER = "filler-order"
    INSTANCE_ORDER = "instance-order"
    OPTION = "option"


class RequestPriority(str, Enum):
    """Request Priority Codes"""
    ROUTINE = "routine"
    URGENT = "urgent"
    ASAP = "asap"
    STAT = "stat"


class MedicationRequest(Resource):
    """FHIR Medication Request Resource (Orders)"""
    resourceType: ResourceType = ResourceType.MEDICATION_REQUEST
    
    identifier: Optional[List[Identifier]] = None
    status: MedicationRequestStatus = MedicationRequestStatus.ACTIVE
    statusReason: Optional[CodeableConcept] = None
    intent: MedicationRequestIntent = MedicationRequestIntent.ORDER
    category: Optional[List[CodeableConcept]] = None
    priority: RequestPriority = RequestPriority.ROUTINE
    doNotPerform: Optional[bool] = False
    
    medicationCodeableConcept: Optional[CodeableConcept] = None
    medicationReference: Optional[Reference] = None
    
    subject: Reference
    encounter: Optional[Reference] = None
    authoredOn: Optional[datetime] = None
    
    requester: Optional[Reference] = None
    performer: Optional[Reference] = None
    performerType: Optional[CodeableConcept] = None
    recorder: Optional[Reference] = None
    reasonCode: Optional[List[CodeableConcept]] = None
    reasonReference: Optional[List[Reference]] = None
    
    courseOfTherapyType: Optional[CodeableConcept] = None
    dosageInstruction: Optional[List[Dict[str, Any]]] = None
    dispenseRequest: Optional[Dict[str, Any]] = None
    substitution: Optional[Dict[str, Any]] = None
    
    # Smart Cabinet specific fields
    order_number: Optional[str] = None
    quantity_ordered: Optional[int] = None
    dosage: Optional[str] = None
    instructions: Optional[str] = None
    controlled_level: Optional[str] = "none"
    device_id: Optional[str] = None
    priority_override: Optional[RequestPriority] = None


class MedicationDispenseStatus(str, Enum):
    """Medication Dispense Status Codes"""
    PREPARATION = "preparation"
    IN_PROGRESS = "in-progress"
    CANCELLED = "cancelled"
    ON_HOLD = "on-hold"
    COMPLETED = "completed"
    ENTERED_IN_ERROR = "entered-in-error"
    UNKNOWN = "unknown"


class MedicationDispense(Resource):
    """FHIR Medication Dispense Resource"""
    resourceType: ResourceType = ResourceType.MEDICATION_DISPENSE
    
    identifier: Optional[List[Identifier]] = None
    status: MedicationDispenseStatus = MedicationDispenseStatus.COMPLETED
    statusReasonCodeableConcept: Optional[CodeableConcept] = None
    statusReasonReference: Optional[Reference] = None
    
    category: Optional[CodeableConcept] = None
    medicationCodeableConcept: Optional[CodeableConcept] = None
    medicationReference: Optional[Reference] = None
    
    subject: Optional[Reference] = None
    context: Optional[Reference] = None
    
    performer: Optional[List[Dict[str, Any]]] = None
    
    location: Optional[Reference] = None
    
    authorizingPrescription: Optional[List[Reference]] = None
    
    quantity: Optional[Quantity] = None
    quantityUnit: Optional[str] = None
    
    daysSupply: Optional[Quantity] = None
    
    whenPrepared: Optional[datetime] = None
    whenHandedOver: Optional[datetime] = None
    destination: Optional[Reference] = None
    receiver: Optional[List[Reference]] = None
    
    note: Optional[List[Annotation]] = None
    dosageInstruction: Optional[List[Dict[str, Any]]] = None
    substitution: Optional[Dict[str, Any]] = None
    
    detectedIssue: Optional[List[Reference]] = None
    eventHistory: Optional[List[Reference]] = None
    
    # Smart Cabinet specific
    dispense_event_id: Optional[str] = None
    order_id: Optional[str] = None
    actual_quantity: Optional[int] = None
    two_person_verified: bool = False
    second_verifier_id: Optional[str] = None
    second_verifier_name: Optional[str] = None


class Practitioner(Resource):
    """FHIR Practitioner Resource"""
    resourceType: ResourceType = ResourceType.PRACTITIONER
    
    identifier: Optional[List[Identifier]] = None
    active: Optional[bool] = True
    name: Optional[List[HumanName]] = None
    telecom: Optional[List[ContactPoint]] = None
    address: Optional[List[Address]] = None
    gender: Optional[AdministrativeGender] = None
    birthDate: Optional[str] = None
    photo: Optional[List[Dict[str, Any]]] = None
    qualification: Optional[List[Dict[str, Any]]] = None
    communication: Optional[List[CodeableConcept]] = None
    
    # Smart Cabinet specific
    employee_code: Optional[str] = None
    department: Optional[str] = None
    role: Optional[str] = None


class Organization(Resource):
    """FHIR Organization Resource"""
    resourceType: ResourceType = ResourceType.ORGANIZATION
    
    identifier: Optional[List[Identifier]] = None
    active: Optional[bool] = True
    type: Optional[List[CodeableConcept]] = None
    name: Optional[str] = None
    alias: Optional[List[str]] = None
    telecom: Optional[List[ContactPoint]] = None
    address: Optional[List[Address]] = None
    partOf: Optional[Reference] = None
    
    # Smart Cabinet specific
    facility_id: Optional[str] = None


class AuditEventAction(str, Enum):
    """Audit Event Action Codes"""
    CREATE = "C"
    READ = "R"
    UPDATE = "U"
    DELETE = "D"
    EXECUTE = "E"


class AuditEventOutcome(str, Enum):
    """Audit Event Outcome Codes"""
    SUCCESS = "0"
    MINOR_FAILURE = "4"
    SERIOUS_FAILURE = "8"
    MAJOR_FAILURE = "12"


class AuditEventAgentNetworkType(str, Enum):
    """Audit Event Agent Network Type"""
    MACHINE_NAME = "1"
    IP_ADDRESS = "2"
    TELEPHONE_NUMBER = "3"
    EMAIL_ADDRESS = "4"
    URI = "5"


class AuditEventAgent(BaseModel):
    """FHIR Audit Event Agent"""
    type: Optional[CodeableConcept] = None
    role: Optional[List[CodeableConcept]] = None
    who: Optional[Reference] = None
    whoUri: Optional[str] = None
    altId: Optional[str] = None
    name: Optional[str] = None
    requestor: bool = True
    location: Optional[Reference] = None
    policy: Optional[List[str]] = None
    media: Optional[CodeableConcept] = None
    network: Optional[Dict[str, Any]] = None
    purposeOfUse: Optional[List[CodeableConcept]] = None


class AuditEventSource(BaseModel):
    """FHIR Audit Event Source"""
    site: Optional[str] = None
    observer: Reference
    type: Optional[List[CodeableConcept]] = None


class AuditEventEntity(BaseModel):
    """FHIR Audit Event Entity"""
    type: Optional[CodeableConcept] = None
    role: Optional[CodeableConcept] = None
    name: Optional[str] = None
    description: Optional[str] = None
    query: Optional[str] = None
    detail: Optional[List[Dict[str, Any]]] = None


class AuditEvent(Resource):
    """FHIR Audit Event Resource"""
    resourceType: ResourceType = ResourceType.AUDIT_EVENT
    
    type: CodeableConcept
    subtype: Optional[List[CodeableConcept]] = None
    action: Optional[AuditEventAction] = None
    timing: Optional[datetime] = None
    recorded: datetime
    outcome: Optional[AuditEventOutcome] = None
    outcomeDesc: Optional[str] = None
    purposeOfEvent: Optional[List[CodeableConcept]] = None
    
    agent: List[AuditEventAgent]
    source: AuditEventSource
    entity: Optional[List[AuditEventEntity]] = None


class SubscriptionStatus(str, Enum):
    """Subscription Status Codes"""
    REQUESTED = "requested"
    ACTIVE = "active"
    ERROR = "error"
    OFF = "off"


class SubscriptionChannelType(str, Enum):
    """Subscription Channel Type Codes"""
    REST_HOOK = "rest-hook"
    WEBSOCKET = "websocket"
    EMAIL = "email"
    SMS = "sms"
    MESSAGE = "message"


class Subscription(Resource):
    """FHIR Subscription Resource"""
    resourceType: ResourceType = ResourceType.SUBSCRIPTION
    
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    contact: Optional[List[ContactPoint]] = None
    end: Optional[datetime] = None
    reason: str
    criteria: str
    error: Optional[str] = None
    channelType: CodeableConcept
    endpoint: Optional[str] = None
    header: Optional[List[str]] = None
    payload: Optional[str] = None
    tls: Optional[Dict[str, Any]] = None
