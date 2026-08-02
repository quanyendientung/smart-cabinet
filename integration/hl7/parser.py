"""
HL7 v2 Message Parser and Handler
Supports common healthcare message types
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class HL7ParseError(Exception):
    """HL7 Parsing Error"""
    pass


@dataclass
class HL7Segment:
    """HL7 Message Segment"""
    name: str
    fields: List[str] = field(default_factory=list)
    components: Dict[int, List[str]] = field(default_factory=dict)
    
    def get_field(self, position: int, default: Optional[str] = None) -> Optional[str]:
        """Get field at position (1-indexed)"""
        index = position - 1
        if 0 <= index < len(self.fields):
            return self.fields[index]
        return default
    
    def get_component(self, field_position: int, component_position: int = 1, default: Optional[str] = None) -> Optional[str]:
        """Get specific component from field"""
        field_value = self.get_field(field_position)
        if not field_value:
            return default
            
        parts = field_value.split('^')
        index = component_position - 1
        if 0 <= index < len(parts):
            return parts[index]
        return default


@dataclass
class HL7Message:
    """HL7 v2 Message Container"""
    message_type: str  # e.g., "ADT^A01", "ORM^O01"
    message_type_code: str  # "ADT", "ORM", etc.
    message_type_trigger: str  # "A01", "O01", etc.
    version: str  # "2.3", "2.5.1", etc.
    message_control_id: str
    processing_id: str  # "P" (Production), "D" (Debug), "T" (Training)
    processing_mode: str  # "A" (Archive), "I" (Initial), "R" (Restore)
    segments: List[HL7Segment] = field(default_factory=list)
    raw_message: str
    
    @property
    def segment_dict(self) -> Dict[str, List[HL7Segment]]:
        """Get segments grouped by name"""
        result: Dict[str, List[HL7Segment]] = {}
        for seg in self.segments:
            if seg.name not in result:
                result[seg.name] = []
            result[seg.name].append(seg)
        return result
    
    def get_segment(self, name: str, index: int = 0) -> Optional[HL7Segment]:
        """Get segment by name and optional index"""
        segments = self.segment_dict.get(name, [])
        if index < len(segments):
            return segments[index]
        return None
    
    def get_all_segments(self, name: str) -> List[HL7Segment]:
        """Get all segments with given name"""
        return self.segment_dict.get(name, [])


class HL7Parser:
    """HL7 v2 Message Parser"""
    
    SEGMENT_SEPARATOR = '\r'
    FIELD_SEPARATOR = '|'
    COMPONENT_SEPARATOR = '^'
    REPETITION_SEPARATOR = '~'
    SUBCOMPONENT_SEPARATOR = '&'
    
    def __init__(self):
        self.encoding_chars = {
            'field_separator': self.FIELD_SEPARATOR,
            'component_separator': self.COMPONENT_SEPARATOR,
            'repetition_separator': self.REPETITION_SEPARATOR,
            'escape_character': '\\',
            'subcomponent_separator': self.SUBCOMPONENT_SEPARATOR,
        }
        
    def parse(self, message: str) -> HL7Message:
        """
        Parse HL7 message
        
        Args:
            message: Raw HL7 message string
            
        Returns:
            HL7Message object
        """
        try:
            # Normalize line endings
            message = message.replace('\n', '\r').replace('\r\r', '\r').strip()
            
            if not message:
                raise HL7ParseError("Empty message")
                
            segments = []
            for line in message.split(self.SEGMENT_SEPARATOR):
                line = line.strip()
                if not line:
                    continue
                    
                seg = self._parse_segment(line)
                if seg:
                    segments.append(seg)
                    
            if not segments:
                raise HL7ParseError("No segments found in message")
                
            # Get MSH segment (always first)
            msh = segments[0]
            if msh.name != 'MSH':
                raise HL7ParseError("First segment must be MSH")
                
            # Parse message type from MSH-9
            message_type = msh.get_field(9, '')
            message_parts = message_type.split(self.COMPONENT_SEPARATOR)
            
            message_type_code = message_parts[0] if len(message_parts) > 0 else ''
            message_type_trigger = message_parts[1] if len(message_parts) > 1 else ''
            
            return HL7Message(
                message_type=message_type,
                message_type_code=message_type_code,
                message_type_trigger=message_type_trigger,
                version=msh.get_component(12, 1, '2.5.1'),
                message_control_id=msh.get_field(10, ''),
                processing_id=msh.get_field(11, 'P'),
                processing_mode=msh.get_field(12, 'I'),
                segments=segments,
                raw_message=message,
            )
            
        except HL7ParseError:
            raise
        except Exception as e:
            raise HL7ParseError(f"Failed to parse HL7 message: {str(e)}")
            
    def _parse_segment(self, line: str) -> Optional[HL7Segment]:
        """Parse single HL7 segment"""
        if len(line) < 3:
            return None
            
        name = line[:3]
        
        # For MSH segment, field separator is actually in position 4
        if name == 'MSH':
            fields = ['']  # MSH-1 is the field separator itself
            fields.extend(line[3:].split(self.FIELD_SEPARATOR))
        else:
            fields = line.split(self.FIELD_SEPARATOR)
            
        return HL7Segment(name=name, fields=fields)


@dataclass
class PatientInfo:
    """Extracted Patient Information"""
    patient_id: str
    patient_id_type: str = 'MRN'
    first_name: str = ''
    last_name: str = ''
    date_of_birth: Optional[datetime] = None
    gender: str = 'U'
    address: str = ''
    phone: str = ''
    ssn: str = ''
    

@dataclass
class OrderInfo:
    """Extracted Order Information"""
    order_id: str
    patient_id: str
    order_control: str = ''  # NW (New), CA (Cancel), etc.
    order_status: str = ''  # OC (Order Canceled), etc.
    drug_code: str = ''
    drug_name: str = ''
    quantity: int = 0
    dosage: str = ''
    route: str = ''
    frequency: str = ''
    priority: str = 'N'  # S (Stat), A (Urgent), N (Normal), R (Routine)
    instructions: str = ''
    controlled_schedule: str = 'NONE'
    prescriber_id: str = ''
    prescriber_name: str = ''
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None


class ADTMessageHandler:
    """Handler for ADT (Admit/Discharge/Transfer) Messages"""
    
    def __init__(self, parser: HL7Parser):
        self.parser = parser
        
    def handle(self, message: HL7Message) -> PatientInfo:
        """
        Handle ADT message and extract patient info
        
        Args:
            message: Parsed HL7 message
            
        Returns:
            PatientInfo object
        """
        if message.message_type_code != 'ADT':
            raise HL7ParseError(f"Expected ADT message, got {message.message_type_code}")
            
        pid = message.get_segment('PID')
        if not pid:
            raise HL7ParseError("PID segment not found")
            
        # Parse patient ID
        patient_id_field = pid.get_field(3, '')
        patient_id_parts = patient_id_field.split(self.parser.COMPONENT_SEPARATOR)
        patient_id = patient_id_parts[0] if patient_id_parts else ''
        patient_id_type = patient_id_parts[3] if len(patient_id_parts) > 3 else 'MRN'
        
        # Parse name
        name_field = pid.get_field(5, '')
        name_parts = name_field.split(self.parser.COMPONENT_SEPARATOR)
        last_name = name_parts[0] if len(name_parts) > 0 else ''
        first_name = name_parts[1] if len(name_parts) > 1 else ''
        
        # Parse date of birth
        dob_str = pid.get_field(7, '')
        date_of_birth = self._parse_date(dob_str)
        
        # Parse gender
        gender = pid.get_field(8, 'U')
        
        # Parse address
        address_field = pid.get_field(11, '')
        address_parts = address_field.split(self.parser.COMPONENT_SEPARATOR)
        address = ', '.join(filter(None, [
            address_parts[1] if len(address_parts) > 1 else '',
            address_parts[2] if len(address_parts) > 2 else '',
            address_parts[3] if len(address_parts) > 3 else '',
        ]))
        
        # Parse phone
        phone_field = pid.get_field(13, '')
        phone = phone_field.split(self.parser.COMPONENT_SEPARATOR)[0]
        
        return PatientInfo(
            patient_id=patient_id,
            patient_id_type=patient_id_type,
            first_name=first_name,
            last_name=last_name,
            date_of_birth=date_of_birth,
            gender=gender,
            address=address,
            phone=phone,
        )
        
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse HL7 date format"""
        if not date_str:
            return None
            
        try:
            # HL7 date format: YYYYMMDD or YYYYMMDDHHMMSS
            date_str = date_str.split(self.parser.COMPONENT_SEPARATOR)[0]
            if len(date_str) >= 8:
                year = int(date_str[0:4])
                month = int(date_str[4:6])
                day = int(date_str[6:8])
                
                if len(date_str) >= 14:
                    hour = int(date_str[8:10])
                    minute = int(date_str[10:12])
                    second = int(date_str[12:14])
                    return datetime(year, month, day, hour, minute, second)
                else:
                    return datetime(year, month, day)
        except Exception as e:
            logger.warning(f"Failed to parse date '{date_str}': {e}")
            
        return None


class ORMMessageHandler:
    """Handler for ORM (Order) Messages"""
    
    def __init__(self, parser: HL7Parser):
        self.parser = parser
        
    def handle(self, message: HL7Message) -> List[OrderInfo]:
        """
        Handle ORM message and extract orders
        
        Args:
            message: Parsed HL7 message
            
        Returns:
            List of OrderInfo objects
        """
        if message.message_type_code != 'ORM':
            raise HL7ParseError(f"Expected ORM message, got {message.message_type_code}")
            
        pid = message.get_segment('PID')
        if not pid:
            raise HL7ParseError("PID segment not found")
            
        # Get patient ID
        patient_id_field = pid.get_field(3, '')
        patient_id = patient_id_field.split(self.parser.COMPONENT_SEPARATOR)[0]
        
        # Get ORC segments (common order info)
        orc_segments = message.get_all_segments('ORC')
        
        # Get ORO segments (order details)
        oro_segments = message.get_all_segments('ORC')  # Some systems use ORC for order details
        
        orders = []
        
        # For each ORC segment, extract order info
        for i, orc in enumerate(orc_segments):
            order = self._parse_order(orc, patient_id)
            orders.append(order)
            
        return orders
        
    def _parse_order(self, orc: HL7Segment, patient_id: str) -> OrderInfo:
        """Parse order from ORC segment"""
        # Order control
        order_control = orc.get_field(1, 'NW')
        
        # Placer order number (our internal ID)
        placer_field = orc.get_field(2, '')
        order_id = placer_field.split(self.parser.COMPONENT_SEPARATOR)[0]
        
        # Order status
        order_status = orc.get_field(5, '')
        
        # Date/time
        date_str = orc.get_field(9, '')
        start_date = self._parse_date(date_str)
        
        # Get RXO/RXE for medication details
        # For simplicity, we'll look for OBR or other segments
        # This would be extended in production
        
        return OrderInfo(
            order_id=order_id,
            patient_id=patient_id,
            order_control=order_control,
            order_status=order_status,
            start_date=start_date,
        )
        
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse HL7 date format"""
        if not date_str:
            return None
            
        try:
            date_str = date_str.split(self.parser.COMPONENT_SEPARATOR)[0]
            if len(date_str) >= 8:
                year = int(date_str[0:4])
                month = int(date_str[4:6])
                day = int(date_str[6:8])
                return datetime(year, month, day)
        except:
            pass
            
        return None


class RDEMessageHandler:
    """Handler for RDE (Pharmacy/Medication) Order Messages"""
    
    def __init__(self, parser: HL7Parser):
        self.parser = parser
        
    def handle(self, message: HL7Message) -> List[OrderInfo]:
        """
        Handle RDE message (pharmacy orders)
        
        Args:
            message: Parsed HL7 message
            
        Returns:
            List of OrderInfo objects
        """
        if message.message_type_code not in ['RDE', 'RDS', 'RDX']:
            raise HL7ParseError(f"Expected RDE/RDS/RDX message, got {message.message_type_code}")
            
        pid = message.get_segment('PID')
        if not pid:
            raise HL7ParseError("PID segment not found")
            
        patient_id = pid.get_field(3, '').split(self.parser.COMPONENT_SEPARATOR)[0]
        
        orders = []
        
        for orc in message.get_all_segments('ORC'):
            order = OrderInfo(
                order_id=orc.get_field(2, '').split(self.parser.COMPONENT_SEPARATOR)[0],
                patient_id=patient_id,
                order_control=orc.get_field(1, 'NW'),
                order_status=orc.get_field(5, ''),
                priority=self._map_priority(orc.get_field(5, '')),
                start_date=self._parse_date(orc.get_field(9, '')),
            )
            
            # Look for RXO/RXE segment for medication details
            rxo = message.get_segment('RXO')
            if rxo:
                order.drug_code = rxo.get_field(4, '').split(self.parser.COMPONENT_SEPARATOR)[0]
                order.drug_name = rxo.get_field(6, '')
                order.quantity = int(rxo.get_field(7, '0') or '0')
                
            orders.append(order)
            
        return orders
        
    def _map_priority(self, urgency: str) -> str:
        """Map HL7 priority to our priority"""
        mapping = {
            'S': 'stat',
            'A': 'urgent',
            'N': 'normal',
            'R': 'routine',
        }
        return mapping.get(urgency, 'normal')
        
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse HL7 date format"""
        if not date_str:
            return None
            
        try:
            date_str = date_str.split(self.parser.COMPONENT_SEPARATOR)[0]
            if len(date_str) >= 8:
                return datetime(
                    int(date_str[0:4]),
                    int(date_str[4:6]),
                    int(date_str[6:8])
                )
        except:
            pass
            
        return None


class HL7MessageFactory:
    """Factory for creating appropriate message handlers"""
    
    HANDLERS = {
        'ADT': ADTMessageHandler,
        'ORM': ORMMessageHandler,
        'RDE': RDEMessageHandler,
        'RDS': RDEMessageHandler,
        'RDX': RDEMessageHandler,
        'ORU': None,  # Observation results
        'ACK': None,  # Acknowledgments
    }
    
    def __init__(self):
        self.parser = HL7Parser()
        
    def parse(self, raw_message: str) -> HL7Message:
        """Parse raw HL7 message"""
        return self.parser.parse(raw_message)
        
    def get_handler(self, message: HL7Message):
        """Get appropriate handler for message type"""
        handler_class = self.HANDLERS.get(message.message_type_code)
        if handler_class:
            return handler_class(self.parser)
        return None
        
    def process(self, raw_message: str) -> Dict[str, Any]:
        """
        Process HL7 message and return structured data
        
        Args:
            raw_message: Raw HL7 message string
            
        Returns:
            Dictionary with processed data
        """
        message = self.parse(raw_message)
        handler = self.get_handler(message)
        
        result = {
            'message_type': message.message_type,
            'message_control_id': message.message_control_id,
            'processed_at': datetime.utcnow().isoformat(),
            'data': None,
            'warnings': [],
        }
        
        if handler:
            try:
                if message.message_type_code == 'ADT':
                    result['data'] = {
                        'patient': asdict(handler.handle(message))
                    }
                elif message.message_type_code in ['ORM', 'RDE', 'RDS', 'RDX']:
                    result['data'] = {
                        'orders': [asdict(o) for o in handler.handle(message)]
                    }
            except Exception as e:
                result['warnings'].append(str(e))
                logger.error(f"Error processing {message.message_type}: {e}")
        else:
            result['warnings'].append(f"No handler for message type {message.message_type}")
            
        return result
