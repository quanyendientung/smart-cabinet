"""
Unit Tests for FHIR Synchronization Service

Tests defensive parsing of HL7 FHIR R4 MedicationRequest resources
and their semantic mapping to internal Order entities.
"""

import sys
import types
from datetime import datetime

# Stub out fhirclient if not installed (test environment isolation)
try:
    import fhir.resources.medicationrequest  # noqa: F401
except ImportError:
    fake_fhir = types.ModuleType('fhir')
    fake_resources = types.ModuleType('fhir.resources')
    fake_resources_med = types.ModuleType('fhir.resources.medicationrequest')
    fake_resources_pat = types.ModuleType('fhir.resources.patient')
    fake_resources_bundle = types.ModuleType('fhir.resources.bundle')
    fake_resources_op = types.ModuleType('fhir.resources.operationoutcome')
    fake_resources_med.MedicationRequest = type('M', (), {})
    fake_resources_pat.Patient = type('P', (), {})
    fake_resources_bundle.Bundle = type('B', (), {})
    fake_resources_op.OperationOutcome = type('O', (), {})
    fake_resources.medicationrequest = fake_resources_med
    fake_resources.patient = fake_resources_pat
    fake_resources.bundle = fake_resources_bundle
    fake_resources.operationoutcome = fake_resources_op
    fake_fhir.resources = fake_resources
    sys.modules['fhir'] = fake_fhir
    sys.modules['fhir.resources'] = fake_resources
    sys.modules['fhir.resources.medicationrequest'] = fake_resources_med
    sys.modules['fhir.resources.patient'] = fake_resources_pat
    sys.modules['fhir.resources.bundle'] = fake_resources_bundle
    sys.modules['fhir.resources.operationoutcome'] = fake_resources_op


from app.his.fhir_sync_service import FhirSynchronizationService


class FakeFHIRClient:
    """Stand-in for the real async FHIR client."""
    pass


def make_service():
    svc = FhirSynchronizationService.__new__(FhirSynchronizationService)
    svc.fhir = FakeFHIRClient()
    return svc


# ============================================================================
# Test Cases
# ============================================================================

def test_extract_medication_concept_from_codeable():
    """Test medicationCodeableConcept extraction with RxNorm coding."""
    svc = make_service()
    med_req = {
        "medicationCodeableConcept": {
            "coding": [{
                "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                "code": "197361",
                "display": "Oxycodone 5 MG"
            }],
            "text": "Oxycodone 5mg tablet"
        }
    }
    code, name = svc._extract_medication_concept(med_req)
    assert code == "197361", f"Expected '197361', got {code!r}"
    assert name == "Oxycodone 5 MG", f"Expected 'Oxycodone 5 MG', got {name!r}"


def test_extract_medication_concept_from_reference():
    """Test polymorphic medicationReference fallback."""
    svc = make_service()
    med_req = {
        "medicationReference": {
            "reference": "Medication/abc-123",
            "display": "Referenced Drug"
        }
    }
    code, name = svc._extract_medication_concept(med_req)
    assert code == "REF-Medication/abc-123"
    assert name == "Referenced Drug"


def test_extract_medication_concept_missing_returns_unknown():
    """Test that missing medication returns safe UNKNOWN defaults."""
    svc = make_service()
    code, name = svc._extract_medication_concept({})
    assert code == "UNKNOWN_CODE"
    assert name == "Unknown Medication"

    code, name = svc._extract_medication_concept(None)
    assert code == "UNKNOWN_CODE"


def test_extract_dosage_full():
    """Test full dosage instructions extraction."""
    svc = make_service()
    med_req = {
        "dosageInstruction": [{
            "text": "Take 1 tablet by mouth every 6 hours",
            "route": {"coding": [{"code": "C38192", "display": "Oral"}]},
            "timing": {"code": {"coding": [{"code": "Q6H", "display": "Every 6 hours"}]}}
        }]
    }
    dosage, route, frequency = svc._extract_dosage_instructions(med_req)
    assert "Take 1 tablet" in dosage
    assert route == "C38192"
    assert frequency == "Q6H"


def test_extract_dosage_empty_returns_defaults():
    """Test empty dosage returns safe defaults (no NoneType crash)."""
    svc = make_service()
    dosage, route, frequency = svc._extract_dosage_instructions({})
    assert dosage == "As directed"
    assert route == "PO"
    assert frequency == "PRN"

    dosage, route, frequency = svc._extract_dosage_instructions({"dosageInstruction": []})
    assert dosage == "As directed"

    # Nested None handling
    dosage, route, frequency = svc._extract_dosage_instructions(
        {"dosageInstruction": [None]}
    )
    assert dosage == "As directed"


def test_extract_dispense_quantity_int():
    """Test dispense quantity as integer (FHIR Decimal coercion)."""
    svc = make_service()
    med_req = {"dispenseRequest": {"quantity": {"value": 30, "unit": "tablet"}}}
    assert svc._extract_dispense_quantity(med_req) == 30


def test_extract_dispense_quantity_string_decimal():
    """Test dispense quantity as string (FHIR Decimal can arrive as str)."""
    svc = make_service()
    med_req = {"dispenseRequest": {"quantity": {"value": "15.0"}}}
    assert svc._extract_dispense_quantity(med_req) == 15


def test_extract_dispense_quantity_missing():
    """Test missing dispense returns 0 (no NoneType crash)."""
    svc = make_service()
    assert svc._extract_dispense_quantity({}) == 0
    assert svc._extract_dispense_quantity({"dispenseRequest": None}) == 0
    assert svc._extract_dispense_quantity({"dispenseRequest": {}}) == 0


def test_extract_prescriber_full():
    """Test prescriber extraction with Practitioner reference."""
    svc = make_service()
    med_req = {
        "requester": {
            "reference": "Practitioner/dr-jones-123",
            "display": "Dr. Jane Jones"
        }
    }
    pid, name = svc._extract_prescriber(med_req)
    assert pid == "dr-jones-123"
    assert name == "Dr. Jane Jones"


def test_extract_prescriber_display_only():
    """Test prescriber with display but no Practitioner reference."""
    svc = make_service()
    med_req = {"requester": {"display": "Dr. Anonymous"}}
    pid, name = svc._extract_prescriber(med_req)
    assert pid is None
    assert name == "Dr. Anonymous"


def test_extract_prescriber_missing():
    """Test missing requester returns Unknown Provider."""
    svc = make_service()
    pid, name = svc._extract_prescriber({})
    assert pid is None
    assert name == "Unknown Provider"


def test_safe_get_handles_both_dict_and_object():
    """Test _safe_get handles dicts, attribute objects, and None chains."""
    svc = make_service()

    # Dict access
    assert svc._safe_get({"a": {"b": "c"}}, "a", "b") == "c"
    # Missing key with default
    assert svc._safe_get({"a": {}}, "a", "missing", default="X") == "X"
    # None chain
    assert svc._safe_get(None, "a", default="Z") == "Z"
    assert svc._safe_get({"a": None}, "a", "b", default="Z") == "Z"


def test_fhir_date_parsing():
    """Test FHIR date parsing supports both date and full datetime."""
    svc = make_service()

    # Full datetime
    dt = svc._parse_fhir_date("2026-08-01T10:00:00Z")
    assert dt is not None
    assert dt.year == 2026 and dt.month == 8 and dt.day == 1

    # Date only
    d = svc._parse_fhir_date("2026-08-01")
    assert d is not None
    assert d.year == 2026

    # None / empty
    assert svc._parse_fhir_date(None) is None
    assert svc._parse_fhir_date("") is None


if __name__ == "__main__":
    test_extract_medication_concept_from_codeable()
    test_extract_medication_concept_from_reference()
    test_extract_medication_concept_missing_returns_unknown()
    test_extract_dosage_full()
    test_extract_dosage_empty_returns_defaults()
    test_extract_dispense_quantity_int()
    test_extract_dispense_quantity_string_decimal()
    test_extract_dispense_quantity_missing()
    test_extract_prescriber_full()
    test_extract_prescriber_display_only()
    test_extract_prescriber_missing()
    test_safe_get_handles_both_dict_and_object()
    test_fhir_date_parsing()
    print("ALL TESTS PASSED")
