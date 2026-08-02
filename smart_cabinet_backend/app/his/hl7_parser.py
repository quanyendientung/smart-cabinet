"""
HL7 Message Parser

Parses HL7 v2.x messages (ORM, ORU, RDE) for medication orders.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import re


logger = logging.getLogger(__name__)


@dataclass
class PatientInfo:
    """Patient information from HL7 message."""
    patient_id: str
    first_name: str = ""
    last_name: str = ""
    date_of_birth: Optional[datetime] = None
    gender: str = ""
    address: str = ""
    phone: str = ""


@dataclass
class MedicationOrderInfo:
    """Medication order information from HL7 message."""
    order_id: str
    medication_code: str
    medication_name: str
    dosage: str = ""
    route: str = ""
    frequency: str = ""
    quantity: int = 1
    controlled_level: str = "none"
    instructions: str = ""
    prescribing_provider: str = ""
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


@dataclass
class HL7Message:
    """Parsed HL7 message structure."""
    message_type: str
    message_id: str
    timestamp: datetime
    patient: Optional[PatientInfo] = None
    orders: list[MedicationOrderInfo] = field(default_factory=list)
    raw_message: str = ""


class HL7Parser:
    """
    Parser for HL7 v2.x messages.
    
    Supports:
    - ORM^O01 (Order Message)
    - ORU^R01 (Observation Result)
    - RDE^O11 (Pharmacy/Treatment Order)
    """
    
    SEGMENT_DELIMITER = "\r"
    FIELD_DELIMITER = "|"
    COMPONENT_DELIMITER = "^"
    REPETITION_DELIMITER = "~"
    SUBCOMPONENT_DELIMITER = "&"
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def parse(self, hl7_message: str) -> HL7Message:
        """
        Parse an HL7 message.
        
        Args:
            hl7_message: Raw HL7 message string
            
        Returns:
            Parsed HL7Message object
        """
        # Normalize line endings
        message = hl7_message.replace("\r\n", "\r").replace("\n", "\r")
        
        segments = message.split(self.SEGMENT_DELIMITER)
        segments = [s.strip() for s in segments if s.strip()]
        
        if not segments:
            raise ValueError("Empty HL7 message")
        
        # Parse MSH segment (required)
        msh_segment = self._find_segment(segments, "MSH")
        if not msh_segment:
            raise ValueError("Missing MSH segment")
        
        message_type = self._get_field(msh_segment, 9)  # MSG^TYPE^EVENT
        message_id = self._get_field(msh_segment, 10)  # MESSAGE CONTROL ID
        timestamp = self._parse_datetime(self._get_field(msh_segment, 7))  # DATETIME OF MESSAGE
        
        hl7_msg = HL7Message(
            message_type=message_type,
            message_id=message_id,
            timestamp=timestamp or datetime.now(),
            raw_message=hl7_message
        )
        
        # Parse patient info (PID segment)
        pid_segment = self._find_segment(segments, "PID")
        if pid_segment:
            hl7_msg.patient = self._parse_pid_segment(pid_segment)
        
        # Parse order segments based on message type
        if message_type.startswith("ORM") or message_type.startswith("RDE"):
            # ORC segments for order common fields
            orc_segments = self._find_all_segments(segments, "ORC")
            
            # OBR segments for observation order
            obr_segments = self._find_all_segments(segments, "OBR")
            
            # RXO/RXE segments for pharmacy orders
            rxo_segments = self._find_all_segments(segments, "RXO")
            rxe_segments = self._find_all_segments(segments, "RXE")
            
            # Combine all order-related segments
            all_orders = orc_segments + rxo_segments + rxe_segments
            for i, order_segment in enumerate(all_orders):
                order = self._parse_order_segment(order_segment, i)
                if order:
                    hl7_msg.orders.append(order)
        
        elif message_type.startswith("ORU"):
            # Observation results
            obx_segments = self._find_all_segments(segments, "OBX")
            for i, obx_segment in enumerate(obx_segments):
                order = self._parse_obx_segment(obx_segment, i)
                if order:
                    hl7_msg.orders.append(order)
        
        self.logger.info(f"Parsed HL7 message: {message_type}, {len(hl7_msg.orders)} orders")
        return hl7_msg
    
    def _find_segment(self, segments: list[str], segment_type: str) -> Optional[str]:
        """Find first segment of given type."""
        for segment in segments:
            if segment.startswith(segment_type + self.FIELD_DELIMITER):
                return segment
        return None
    
    def _find_all_segments(self, segments: list[str], segment_type: str) -> list[str]:
        """Find all segments of given type."""
        return [s for s in segments if s.startswith(segment_type + self.FIELD_DELIMITER)]
    
    def _get_field(self, segment: str, position: int) -> str:
        """Get field at 1-based position."""
        fields = segment.split(self.FIELD_DELIMITER)
        if position < len(fields):
            return fields[position].strip()
        return ""
    
    def _get_component(self, field: str, position: int) -> str:
        """Get component at 1-based position."""
        components = field.split(self.COMPONENT_DELIMITER)
        if position < len(components):
            return components[position].strip()
        return ""
    
    def _parse_datetime(self, dt_string: str) -> Optional[datetime]:
        """Parse HL7 datetime format."""
        if not dt_string:
            return None
        
        # Format: YYYYMMDDHHMMSS or YYYYMMDD
        formats = [
            "%Y%m%d%H%M%S",
            "%Y%m%d%H%M",
            "%Y%m%d",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(dt_string[:len(fmt.replace("-", "").replace(":", ""))], fmt)
            except ValueError:
                continue
        
        return None
    
    def _parse_pid_segment(self, pid_segment: str) -> PatientInfo:
        """Parse PID (Patient Identification) segment."""
        # PID-3: Patient ID
        patient_id_field = self._get_field(pid_segment, 3)
        patient_id = self._get_component(patient_id_field, 1)
        
        # PID-5: Patient Name (Family^Given^Middle^Suffix^Prefix)
        name_field = self._get_field(pid_segment, 5)
        last_name = self._get_component(name_field, 1)
        first_name = self._get_component(name_field, 2)
        
        # PID-7: Date of Birth
        dob_field = self._get_field(pid_segment, 7)
        dob = self._parse_datetime(dob_field)
        
        # PID-8: Gender
        gender = self._get_field(pid_segment, 8)
        
        # PID-11: Address
        address_field = self._get_field(pid_segment, 11)
        address = self._get_component(address_field, 1)
        
        # PID-13: Phone
        phone_field = self._get_field(pid_segment, 13)
        phone = self._get_component(phone_field, 1)
        
        return PatientInfo(
            patient_id=patient_id,
            first_name=first_name,
            last_name=last_name,
            date_of_birth=dob,
            gender=gender,
            address=address,
            phone=phone
        )
    
    def _parse_order_segment(self, segment: str, index: int) -> Optional[MedicationOrderInfo]:
        """Parse order segment (ORC, RXO, RXE)."""
        segment_type = segment[:3]
        
        # Get order ID
        if segment_type == "ORC":
            order_id = self._get_field(segment, 3)  # Filler Order Number
        elif segment_type == "RXO":
            order_id = self._get_field(segment, 3)  # Requested Give Code
        else:
            order_id = self._get_field(segment, 1)  # ORC itself
        
        if not order_id:
            order_id = f"AUTO-{datetime.now().strftime('%Y%m%d%H%M%S')}-{index}"
        
        # Get medication info
        if segment_type == "RXO":
            med_code = self._get_field(segment, 1)  # Requested Give Code
            med_name = self._get_component(med_code, 2)
            med_code = self._get_component(med_code, 1)
        elif segment_type == "RXE":
            med_code = self._get_field(segment, 1)  # Give Code
            med_name = self._get_component(med_code, 2)
            med_code = self._get_component(med_code, 1)
        else:
            med_code = ""
            med_name = ""
        
        # Get dosage
        if segment_type == "RXO":
            dosage = self._get_field(segment, 2)  # Requested Give Amount
        elif segment_type == "RXE":
            dosage = self._get_field(segment, 2)  # Give Amount
        else:
            dosage = ""
        
        # Get route
        route = self._get_field(segment, 16) if segment_type == "RXE" else ""
        
        # Get frequency
        frequency = self._get_field(segment, 19) if segment_type == "RXE" else ""
        
        # Get quantity
        quantity = int(self._get_field(segment, 4)) if segment_type == "RXO" else 1
        
        # Get instructions
        instructions = self._get_field(segment, 20) if segment_type == "RXE" else ""
        
        # Detect controlled substance
        controlled = self._detect_controlled(med_code, med_name)
        
        return MedicationOrderInfo(
            order_id=order_id,
            medication_code=med_code,
            medication_name=med_name,
            dosage=dosage,
            route=route,
            frequency=frequency,
            quantity=quantity,
            controlled_level=controlled,
            instructions=instructions,
        )
    
    def _parse_obx_segment(self, segment: str, index: int) -> Optional[MedicationOrderInfo]:
        """Parse OBX (Observation) segment."""
        # OBX-3: Observation Identifier
        obs_id = self._get_field(segment, 3)
        med_code = self._get_component(obs_id, 1)
        med_name = self._get_component(obs_id, 2)
        
        # OBX-5: Observation Value
        value = self._get_field(segment, 5)
        
        # OBX-6: Units
        units = self._get_field(segment, 6)
        
        if not med_code:
            return None
        
        return MedicationOrderInfo(
            order_id=f"OBX-{datetime.now().strftime('%Y%m%d')}-{index}",
            medication_code=med_code,
            medication_name=f"{med_name} {value} {units}".strip(),
            dosage=value,
            units=units if "units" in locals() else ""
        )
    
    def _detect_controlled(self, med_code: str, med_name: str) -> str:
        """Detect controlled substance level based on medication."""
        # This would typically be looked up in a database
        controlled_patterns = {
            "schedule_1": ["heroin", "lsd", "mdma"],
            "schedule_2": ["morphine", "fentanyl", "oxycodone", "hydromorphone", "meperidine"],
            "schedule_3": ["codeine", "ketamine", "anabolic"],
            "schedule_4": ["diazepam", "alprazolam", "lorazepam", "zolpidem"],
            "schedule_5": ["cough preparations", "pregabalin"],
        }
        
        search_text = f"{med_code} {med_name}".lower()
        
        for level, patterns in controlled_patterns.items():
            for pattern in patterns:
                if pattern in search_text:
                    return level
        
        return "none"
    
    def create_ack_message(self, message_id: str, ack_code: str = "AA") -> str:
        """
        Create HL7 ACK (Acknowledgment) message.
        
        Args:
            message_id: Original message ID
            ack_code: AA (Accept), AE (Error), AR (Reject)
            
        Returns:
            ACK message string
        """
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        
        ack_message = (
            f"MSH|^~\\&|SMART_CABINET|CABINET|HIS|HOSPITAL|"
            f"{timestamp}||ACK^R01|{message_id}|P|2.5\r"
            f"MSA|{ack_code}|{message_id}"
        )
        
        return ack_message
