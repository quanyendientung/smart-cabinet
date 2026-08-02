"""
HIS Integration Service
Bidirectional synchronization between Smart Cabinet and Hospital Information System
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import json
import yaml

from .fhir.client import FHIRClient, FHIRBundle
from .fhir.models.fhir_models import (
    Patient,
    MedicationRequest,
    MedicationDispense,
    Reference,
    CodeableConcept,
    MedicationRequestStatus,
    MedicationRequestIntent,
    RequestPriority,
)
from .hl7.parser import HL7Parser, HL7Message, PatientInfo, OrderInfo

logger = logging.getLogger(__name__)


class MappingConfig:
    """Configuration for HIS to Smart Cabinet mapping"""
    
    def __init__(self, config_path: str = None):
        self.medication_codes: Dict[str, str] = {}
        self.priority_mapping: Dict[str, str] = {
            'S': 'stat',
            'A': 'urgent',
            'N': 'normal',
            'R': 'normal',
        }
        self.controlled_mapping: Dict[str, str] = {
            'SCHEDULE_1': 'schedule_1',
            'SCHEDULE_2': 'schedule_2',
            'SCHEDULE_3': 'schedule_3',
            'SCHEDULE_4': 'schedule_4',
            'SCHEDULE_5': 'schedule_5',
            'CONTROLLED': 'schedule_2',
            'NONE': 'none',
        }
        
        if config_path:
            self.load_from_file(config_path)
            
    def load_from_file(self, config_path: str):
        """Load mapping configuration from file"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
                
            if 'mapping' in config:
                mapping = config['mapping']
                
                if 'medication_codes' in mapping:
                    self.medication_codes = mapping['medication_codes']
                    
                if 'priority' in mapping:
                    self.priority_mapping = mapping['priority']
                    
                if 'controlled_levels' in mapping:
                    self.controlled_mapping = mapping['controlled_levels']
                    
        except Exception as e:
            logger.warning(f"Failed to load mapping config: {e}")
            
    def map_medication_code(self, his_code: str) -> str:
        """Map HIS medication code to local code"""
        return self.medication_codes.get(his_code, his_code)
        
    def map_priority(self, his_priority: str) -> str:
        """Map HIS priority to local priority"""
        return self.priority_mapping.get(his_priority, 'normal')
        
    def map_controlled_level(self, his_level: str) -> str:
        """Map HIS controlled substance level"""
        return self.controlled_mapping.get(his_level.upper(), 'none')


class SyncResult:
    """Result of a synchronization operation"""
    
    def __init__(
        self,
        success: bool,
        items_processed: int = 0,
        items_created: int = 0,
        items_updated: int = 0,
        items_failed: int = 0,
        errors: List[str] = None,
        warnings: List[str] = None,
    ):
        self.success = success
        self.items_processed = items_processed
        self.items_created = items_created
        self.items_updated = items_updated
        self.items_failed = items_failed
        self.errors = errors or []
        self.warnings = warnings or []
        self.timestamp = datetime.utcnow()
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            'success': self.success,
            'items_processed': self.items_processed,
            'items_created': self.items_created,
            'items_updated': self.items_updated,
            'items_failed': self.items_failed,
            'errors': self.errors,
            'warnings': self.warnings,
            'timestamp': self.timestamp.isoformat(),
        }


class PatientMapper:
    """Maps HIS patient data to Smart Cabinet format"""
    
    def __init__(self, mapping_config: MappingConfig):
        self.config = mapping_config
        
    def from_fhir(self, fhir_patient: Patient) -> Dict[str, Any]:
        """Convert FHIR Patient to Smart Cabinet format"""
        patient_data = {
            'patient_id': self._get_identifier(fhir_patient, 'MRN'),
            'patient_name': self._get_name(fhir_patient),
            'date_of_birth': fhir_patient.birthDate,
            'gender': self._map_gender(fhir_patient.gender),
            'address': self._get_address(fhir_patient),
            'phone': self._get_phone(fhir_patient),
            'active': fhir_patient.active if fhir_patient.active is not None else True,
        }
        
        # Add custom fields
        if hasattr(fhir_patient, 'allergies'):
            patient_data['allergies'] = fhir_patient.allergies or []
        if hasattr(fhir_patient, 'conditions'):
            patient_data['conditions'] = fhir_patient.conditions or []
            
        return patient_data
        
    def from_hl7(self, patient_info: PatientInfo) -> Dict[str, Any]:
        """Convert HL7 PID data to Smart Cabinet format"""
        return {
            'patient_id': patient_info.patient_id,
            'patient_name': f"{patient_info.last_name}, {patient_info.first_name}".strip(', '),
            'date_of_birth': patient_info.date_of_birth.strftime('%Y-%m-%d') if patient_info.date_of_birth else None,
            'gender': self._map_gender(patient_info.gender),
            'address': patient_info.address,
            'phone': patient_info.phone,
            'active': True,
        }
        
    def _get_identifier(self, patient: Patient, id_type: str = 'MRN') -> str:
        """Get patient identifier of specified type"""
        if patient.identifier:
            for identifier in patient.identifier:
                if identifier.type and 'coding' in identifier.type:
                    for coding in identifier.type['coding']:
                        if coding.get('code') == id_type:
                            return identifier.value
        return patient.id or ''
        
    def _get_name(self, patient: Patient) -> str:
        """Get patient full name"""
        if patient.name and len(patient.name) > 0:
            name = patient.name[0]
            parts = []
            if name.family:
                parts.append(name.family)
            if name.given:
                parts.extend(name.given)
            return ' '.join(parts)
        return ''
        
    def _get_address(self, patient: Patient) -> str:
        """Get patient formatted address"""
        if patient.address and len(patient.address) > 0:
            addr = patient.address[0]
            parts = []
            if addr.line:
                parts.extend(addr.line)
            if addr.city:
                parts.append(addr.city)
            if addr.state:
                parts.append(addr.state)
            if addr.postalCode:
                parts.append(addr.postalCode)
            return ', '.join(parts)
        return ''
        
    def _get_phone(self, patient: Patient) -> str:
        """Get patient phone number"""
        if patient.telecom:
            for contact in patient.telecom:
                if contact.system == 'phone' and contact.value:
                    return contact.value
        return ''
        
    def _map_gender(self, gender: str) -> str:
        """Map gender code"""
        mapping = {
            'male': 'M',
            'female': 'F',
            'other': 'O',
            'unknown': 'U',
        }
        return mapping.get(gender.lower() if gender else '', 'U')


class OrderMapper:
    """Maps HIS order data to Smart Cabinet format"""
    
    def __init__(self, mapping_config: MappingConfig):
        self.config = mapping_config
        
    def from_fhir(self, fhir_request: MedicationRequest, patient_name: str = '') -> Dict[str, Any]:
        """Convert FHIR MedicationRequest to Smart Cabinet order format"""
        order_data = {
            'order_number': self._get_order_number(fhir_request),
            'patient_id': self._get_patient_reference(fhir_request.subject),
            'patient_name': patient_name,
            'drug_code': self._get_medication_code(fhir_request),
            'drug_name': self._get_medication_text(fhir_request),
            'quantity_ordered': self._get_quantity(fhir_request),
            'controlled_level': self._get_controlled_level(fhir_request),
            'status': self._map_status(fhir_request.status),
            'priority': self._map_priority(fhir_request.priority),
            'instructions': self._get_instructions(fhir_request),
            'prescriber': self._get_prescriber(fhir_request),
            'device_id': getattr(fhir_request, 'device_id', None),
            'created_at': fhir_request.authoredOn.isoformat() if fhir_request.authoredOn else None,
        }
        
        return order_data
        
    def from_hl7(self, order_info: OrderInfo) -> Dict[str, Any]:
        """Convert HL7 order data to Smart Cabinet format"""
        return {
            'order_number': order_info.order_id,
            'patient_id': order_info.patient_id,
            'drug_code': self.config.map_medication_code(order_info.drug_code),
            'drug_name': order_info.drug_name,
            'quantity_ordered': order_info.quantity,
            'controlled_level': self.config.map_controlled_level(order_info.controlled_schedule),
            'priority': self.config.map_priority(order_info.priority),
            'instructions': order_info.instructions,
            'dosage': order_info.dosage,
            'prescriber': order_info.prescriber_name,
            'created_at': order_info.start_date.isoformat() if order_info.start_date else None,
        }
        
    def _get_order_number(self, request: MedicationRequest) -> str:
        """Get order number from identifier"""
        if request.identifier:
            for identifier in request.identifier:
                if identifier.value:
                    return identifier.value
        return getattr(request, 'order_number', '') or request.id or ''
        
    def _get_patient_reference(self, reference: Reference) -> str:
        """Extract patient ID from reference"""
        if reference and reference.reference:
            parts = reference.reference.split('/')
            if len(parts) >= 2:
                return parts[-1]
        return ''
        
    def _get_medication_code(self, request: MedicationRequest) -> str:
        """Get medication code"""
        if request.medicationCodeableConcept:
            if request.medicationCodeableConcept.coding:
                for coding in request.medicationCodeableConcept.coding:
                    if coding.get('code'):
                        return coding['code']
        return ''
        
    def _get_medication_text(self, request: MedicationRequest) -> str:
        """Get medication display text"""
        if request.medicationCodeableConcept:
            return request.medicationCodeableConcept.text or ''
        return ''
        
    def _get_quantity(self, request: MedicationRequest) -> int:
        """Get ordered quantity"""
        if request.dispenseRequest and request.dispenseRequest.get('quantity'):
            quantity = request.dispenseRequest['quantity']
            if isinstance(quantity, dict):
                return int(quantity.get('value', 0))
            return int(quantity)
        return getattr(request, 'quantity_ordered', 0) or 0
        
    def _get_controlled_level(self, request: MedicationRequest) -> str:
        """Get controlled substance level"""
        controlled = getattr(request, 'controlled_level', 'none')
        if controlled == 'none':
            # Try to determine from medication code
            code = self._get_medication_code(request)
            if code and code.upper().startswith('CONTROLLED'):
                return 'schedule_2'
        return controlled
        
    def _map_status(self, fhir_status: str) -> str:
        """Map FHIR status to local status"""
        mapping = {
            'active': 'pending',
            'on-hold': 'pending',
            'cancelled': 'cancelled',
            'completed': 'dispensed',
            'entered-in-error': 'cancelled',
            'stopped': 'cancelled',
            'draft': 'pending',
        }
        return mapping.get(fhir_status.lower(), 'pending')
        
    def _map_priority(self, priority: str) -> str:
        """Map FHIR priority to local priority"""
        mapping = {
            'stat': 'stat',
            'asap': 'urgent',
            'urgent': 'urgent',
            'routine': 'normal',
        }
        return mapping.get(priority.lower(), 'normal')
        
    def _get_instructions(self, request: MedicationRequest) -> str:
        """Get dosage instructions"""
        if request.dosageInstruction and len(request.dosageInstruction) > 0:
            instruction = request.dosageInstruction[0]
            return instruction.get('text', '')
        return getattr(request, 'instructions', '') or ''
        
    def _get_prescriber(self, request: MedicationRequest) -> str:
        """Get prescriber name"""
        if request.requester and request.requester.display:
            return request.requester.display
        return ''


class HISIntegrationService:
    """Main service for HIS integration"""
    
    def __init__(
        self,
        fhir_base_url: str,
        mapping_config: MappingConfig = None,
        sync_callbacks: Dict[str, callable] = None,
    ):
        self.fhir_base_url = fhir_base_url
        self.fhir_client: Optional[FHIRClient] = None
        self.mapping_config = mapping_config or MappingConfig()
        self.sync_callbacks = sync_callbacks or {}
        
        self.patient_mapper = PatientMapper(self.mapping_config)
        self.order_mapper = OrderMapper(self.mapping_config)
        
        self.last_patient_sync: Optional[datetime] = None
        self.last_order_sync: Optional[datetime] = None
        self.last_medication_sync: Optional[datetime] = None
        
        self._running = False
        self._sync_tasks: List[asyncio.Task] = []
        
    async def connect(self):
        """Connect to FHIR server"""
        self.fhir_client = FHIRClient(
            base_url=self.fhir_base_url,
            timeout=30,
            max_retries=3,
        )
        await self.fhir_client.connect()
        logger.info(f"Connected to FHIR server: {self.fhir_base_url}")
        
    async def disconnect(self):
        """Disconnect from FHIR server"""
        if self.fhir_client:
            await self.fhir_client.close()
            self.fhir_client = None
            logger.info("Disconnected from FHIR server")
            
    async def authenticate(self, token_url: str, client_id: str, client_secret: str):
        """Authenticate with FHIR server"""
        if self.fhir_client:
            await self.fhir_client.authenticate(token_url, client_id, client_secret)
            logger.info("Authenticated with FHIR server")
            
    # ========================================
    # Patient Synchronization
    # ========================================
    
    async def sync_patients(
        self,
        since: Optional[datetime] = None,
        limit: int = 100,
    ) -> SyncResult:
        """
        Synchronize patients from HIS
        
        Args:
            since: Only fetch patients modified after this time
            limit: Maximum number of patients to fetch
            
        Returns:
            SyncResult with sync statistics
        """
        result = SyncResult(success=True)
        
        if not self.fhir_client:
            result.success = False
            result.errors.append("FHIR client not connected")
            return result
            
        try:
            # Build search parameters
            params = {'_count': limit, '_sort': '_lastUpdated'}
            
            if since:
                params['_lastUpdated'] = f'ge{since.isoformat()}'
                
            # Search for patients
            bundle = await self.fhir_client.search_patients(_count=limit)
            
            # Process each patient
            for resource in bundle.resources:
                result.items_processed += 1
                
                try:
                    patient = self.patient_mapper.from_fhir(Patient(**resource))
                    
                    # Call sync callback
                    if 'patient_sync' in self.sync_callbacks:
                        callback_result = await self.sync_callbacks['patient_sync'](patient)
                        if callback_result:
                            result.items_created += 1
                        else:
                            result.items_updated += 1
                            
                except Exception as e:
                    result.items_failed += 1
                    result.errors.append(f"Failed to process patient: {str(e)}")
                    logger.error(f"Failed to process patient: {e}")
                    
            self.last_patient_sync = datetime.utcnow()
            
        except Exception as e:
            result.success = False
            result.errors.append(f"Sync failed: {str(e)}")
            logger.error(f"Patient sync failed: {e}")
            
        return result
        
    async def sync_patient_to_his(self, patient_data: Dict[str, Any]) -> bool:
        """
        Send patient update to HIS
        
        Args:
            patient_data: Patient data in local format
            
        Returns:
            True if successful
        """
        if not self.fhir_client:
            return False
            
        try:
            # Convert to FHIR format
            patient = Patient(
                identifier=[{
                    'use': 'usual',
                    'value': patient_data.get('patient_id'),
                }],
                name=[{
                    'family': patient_data.get('patient_name', '').split()[-1],
                    'given': patient_data.get('patient_name', '').split()[:-1],
                }],
                birthDate=patient_data.get('date_of_birth'),
                gender=patient_data.get('gender', 'unknown').lower(),
                active=patient_data.get('active', True),
            )
            
            if 'id' in patient_data:
                # Update existing
                patient.id = patient_data['id']
                await self.fhir_client.update_patient(patient)
            else:
                # Create new
                await self.fhir_client.create_patient(patient)
                
            return True
            
        except Exception as e:
            logger.error(f"Failed to sync patient to HIS: {e}")
            return False
            
    # ========================================
    # Order Synchronization
    # ========================================
    
    async def sync_orders(
        self,
        since: Optional[datetime] = None,
        patient_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
    ) -> SyncResult:
        """
        Synchronize medication orders from HIS
        
        Args:
            since: Only fetch orders after this time
            patient_id: Filter by patient
            status: Filter by status
            limit: Maximum number of orders
            
        Returns:
            SyncResult with sync statistics
        """
        result = SyncResult(success=True)
        
        if not self.fhir_client:
            result.success = False
            result.errors.append("FHIR client not connected")
            return result
            
        try:
            # Build search parameters
            params = {'_count': limit}
            
            if since:
                params['authored_after'] = since.strftime('%Y-%m-%d')
            if patient_id:
                params['patient_id'] = patient_id
            if status:
                params['status'] = status
                
            # Search for medication requests
            bundle = await self.fhir_client.search_medication_requests(
                patient_id=patient_id,
                status=status,
                authored_after=since.strftime('%Y-%m-%d') if since else None,
                _count=limit,
            )
            
            # Process each order
            for resource in bundle.resources:
                result.items_processed += 1
                
                try:
                    order = self.order_mapper.from_fhir(
                        MedicationRequest(**resource)
                    )
                    
                    # Call sync callback
                    if 'order_sync' in self.sync_callbacks:
                        callback_result = await self.sync_callbacks['order_sync'](order)
                        if callback_result:
                            result.items_created += 1
                        else:
                            result.items_updated += 1
                            
                except Exception as e:
                    result.items_failed += 1
                    result.errors.append(f"Failed to process order: {str(e)}")
                    logger.error(f"Failed to process order: {e}")
                    
            self.last_order_sync = datetime.utcnow()
            
        except Exception as e:
            result.success = False
            result.errors.append(f"Sync failed: {str(e)}")
            logger.error(f"Order sync failed: {e}")
            
        return result
        
    async def send_dispense_to_his(self, dispense_data: Dict[str, Any]) -> bool:
        """
        Send dispense record to HIS
        
        Args:
            dispense_data: Dispense data in local format
            
        Returns:
            True if successful
        """
        if not self.fhir_client:
            return False
            
        try:
            # Get associated order
            order_id = dispense_data.get('order_id')
            if not order_id:
                # Look up order by order number
                order = await self.fhir_client.search_medication_requests(
                    authored_after=(datetime.utcnow() - timedelta(days=30)).strftime('%Y-%m-%d'),
                    _count=1,
                )
                if order.resources:
                    order_id = order.resources[0].get('id')
                    
            if not order_id:
                logger.warning("Could not find HIS order for dispense")
                return False
                
            # Create FHIR dispense record
            dispense = MedicationDispense(
                status='completed',
                medicationReference={
                    'reference': f'MedicationRequest/{order_id}'
                },
                subject={
                    'reference': f"Patient/{dispense_data.get('patient_id')}"
                },
                quantity={
                    'value': dispense_data.get('actual_quantity', 0),
                },
                whenHandedOver=datetime.utcnow(),
            )
            
            dispense.id = dispense_data.get('dispense_event_id')
            
            await self.fhir_client.create_dispense(dispense)
            logger.info(f"Sent dispense to HIS: {dispense_data.get('dispense_event_id')}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send dispense to HIS: {e}")
            return False
            
    # ========================================
    # HL7 Message Processing
    # ========================================
    
    async def process_hl7_message(self, raw_message: str) -> Dict[str, Any]:
        """
        Process incoming HL7 message
        
        Args:
            raw_message: Raw HL7 message string
            
        Returns:
            Processed message data
        """
        parser = HL7Parser()
        
        try:
            message = parser.parse(raw_message)
            
            result = {
                'message_type': message.message_type,
                'success': True,
                'data': {},
            }
            
            if message.message_type_code == 'ADT':
                handler = ADTMessageHandler(parser)
                patient_info = handler.handle(message)
                result['data']['patient'] = self.patient_mapper.from_hl7(patient_info)
                
                # Call sync callback
                if 'patient_sync' in self.sync_callbacks:
                    await self.sync_callbacks['patient_sync'](result['data']['patient'])
                    
            elif message.message_type_code in ['ORM', 'RDE', 'RDS', 'RDX']:
                handler = RDEMessageHandler(parser) if message.message_type_code in ['RDE', 'RDS', 'RDX'] else ORMMessageHandler(parser)
                orders = handler.handle(message)
                result['data']['orders'] = [
                    self.order_mapper.from_hl7(order) for order in orders
                ]
                
                # Call sync callback
                if 'order_sync' in self.sync_callbacks:
                    for order in result['data']['orders']:
                        await self.sync_callbacks['order_sync'](order)
                        
            return result
            
        except Exception as e:
            logger.error(f"Failed to process HL7 message: {e}")
            return {
                'success': False,
                'error': str(e),
            }
            
    # ========================================
    # Background Sync Tasks
    # ========================================
    
    async def start_background_sync(
        self,
        patient_interval: int = 300,  # 5 minutes
        order_interval: int = 60,     # 1 minute
        medication_interval: int = 600,  # 10 minutes
    ):
        """
        Start background synchronization tasks
        
        Args:
            patient_interval: Seconds between patient syncs
            order_interval: Seconds between order syncs
            medication_interval: Seconds between medication syncs
        """
        self._running = True
        
        async def sync_patients_periodically():
            while self._running:
                try:
                    await self.sync_patients(since=self.last_patient_sync)
                except Exception as e:
                    logger.error(f"Background patient sync error: {e}")
                await asyncio.sleep(patient_interval)
                
        async def sync_orders_periodically():
            while self._running:
                try:
                    await self.sync_orders(since=self.last_order_sync)
                except Exception as e:
                    logger.error(f"Background order sync error: {e}")
                await asyncio.sleep(order_interval)
                
        # Start sync tasks
        self._sync_tasks = [
            asyncio.create_task(sync_patients_periodically()),
            asyncio.create_task(sync_orders_periodically()),
        ]
        
        logger.info("Background sync tasks started")
        
    async def stop_background_sync(self):
        """Stop background synchronization tasks"""
        self._running = False
        
        for task in self._sync_tasks:
            task.cancel()
            
        self._sync_tasks = []
        logger.info("Background sync tasks stopped")
