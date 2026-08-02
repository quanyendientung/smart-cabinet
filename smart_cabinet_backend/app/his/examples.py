"""
HIS Integration Examples

Sample HL7 messages and FHIR payloads for testing.
"""

# Sample HL7 ORM^O01 Message (Order Message)
SAMPLE_HL7_ORM = """MSH|^~\&|HIS|HOSPITAL|SMARTCABINET|CABINET|20260731120000||ORM^O01|MSG001|P|2.5
PID|1||PAT001^^^HOSPITAL^MRN||DOE^JOHN^A||19800515|M
ORC|RE|ORD001|FIL001|||CM||||20260731120000||DOC001^Smith^Robert
RXO|1^MORPHINE^10MG|MORPHINE SULFATE|10||1|||Q4H PRN|Pain Management
RXG|ORD001|1|10MG|IV|Q4H PRN|20260731080000|||"""

# Sample HL7 RDE^O11 Message (Pharmacy Order)
SAMPLE_HL7_RDE = """MSH|^~\&|PHARMACY|HOSPITAL|SMARTCABINET|CABINET|20260731130000||RDE^O11|MSG002|P|2.5
PID|1||PAT002^^^HOSPITAL^MRN||SMITH^JANE||19751020|F
ORC|RE|ORD002|FIL002|||CM||||20260731130000||DOC002^Johnson^Mary
RXE|1^FENTANYL^100MCG|FENTANYL CITRATE|100|MCG|IV|BID|20260731000000|20260801000000|||PAIN MANAGEMENT"""

# Sample FHIR MedicationRequest Bundle
SAMPLE_FHIR_BUNDLE = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "fhir-ord-001",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {
                    "coding": [
                        {
                            "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                            "code": "7052",
                            "display": "Morphine Sulfate 10 MG"
                        }
                    ],
                    "text": "Morphine Sulfate 10mg"
                },
                "subject": {
                    "reference": "Patient/fhir-pat-001"
                },
                "authoredOn": "2026-07-31T08:00:00Z",
                "requester": {
                    "reference": "Practitioner/fhir-prac-001"
                },
                "dosageInstruction": [
                    {
                        "text": "10mg IV every 4 hours as needed",
                        "timing": {
                            "repeat": {
                                "frequency": 1,
                                "period": 4,
                                "periodUnit": "h"
                            }
                        },
                        "route": {
                            "coding": [
                                {
                                    "code": "IV",
                                    "display": "Intravenous"
                                }
                            ]
                        }
                    }
                ],
                "dispenseRequest": {
                    "quantity": {
                        "value": 10,
                        "unit": "mg"
                    }
                }
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "fhir-ord-002",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {
                    "coding": [
                        {
                            "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                            "code": "8640",
                            "display": "Diazepam 5 MG"
                        }
                    ],
                    "text": "Diazepam 5mg"
                },
                "subject": {
                    "reference": "Patient/fhir-pat-001"
                },
                "authoredOn": "2026-07-31T09:00:00Z",
                "requester": {
                    "reference": "Practitioner/fhir-prac-001"
                },
                "dosageInstruction": [
                    {
                        "text": "5mg PO TID for anxiety",
                        "timing": {
                            "repeat": {
                                "frequency": 3,
                                "period": 1,
                                "periodUnit": "d"
                            }
                        },
                        "route": {
                            "coding": [
                                {
                                    "code": "PO",
                                    "display": "Oral"
                                }
                            ]
                        }
                    }
                ],
                "dispenseRequest": {
                    "quantity": {
                        "value": 30,
                        "unit": "tablet"
                    }
                }
            }
        }
    ]
}

# Sample batch orders
SAMPLE_BATCH_ORDERS = [
    {
        "order_number": "BATCH-001",
        "patient_id": "PAT001",
        "patient_name": "John Doe",
        "medication_code": "MORPHINE10",
        "drug_name": "Morphine Sulfate 10mg",
        "dosage": "10mg",
        "route": "IV",
        "frequency": "Q4H PRN",
        "prescribed_by": "Dr. Smith",
        "bin_id": "BIN-01",
        "quantity": 10,
        "controlled_level": "schedule_2",
        "instructions": "For severe pain"
    },
    {
        "order_number": "BATCH-002",
        "patient_id": "PAT002",
        "patient_name": "Jane Smith",
        "medication_code": "IBUPROFEN400",
        "drug_name": "Ibuprofen 400mg",
        "dosage": "400mg",
        "route": "PO",
        "frequency": "TID",
        "prescribed_by": "Dr. Johnson",
        "bin_id": "BIN-02",
        "quantity": 30,
        "controlled_level": "none",
        "instructions": "Take with food"
    },
    {
        "order_number": "BATCH-003",
        "patient_id": "PAT003",
        "patient_name": "Bob Wilson",
        "medication_code": "DIAZEPAM5",
        "drug_name": "Diazepam 5mg",
        "dosage": "5mg",
        "route": "PO",
        "frequency": "BID",
        "prescribed_by": "Dr. Brown",
        "bin_id": "BIN-03",
        "quantity": 20,
        "controlled_level": "schedule_4",
        "instructions": "For anxiety"
    }
]
