"""
Input Validator Module

Provides comprehensive input validation and sanitization.
Prevents SQL injection, XSS, and other common attacks.
"""

import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Pattern, Set, Union
from urllib.parse import urlparse


class ValidationType(Enum):
    """Types of validation to perform."""

    EMAIL = "email"
    PHONE = "phone"
    UUID = "uuid"
    URL = "url"
    ALPHANUMERIC = "alphanumeric"
    NUMERIC = "numeric"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    JSON = "json"
    BASE64 = "base64"
    HEX = "hex"
    IP_ADDRESS = "ip_address"
    MAC_ADDRESS = "mac_address"
    PASSWORD = "password"
    USERNAME = "username"
    SAFE_STRING = "safe_string"
    PATIENT_ID = "patient_id"
    ORDER_NUMBER = "order_number"
    DRUG_CODE = "drug_code"


@dataclass
class ValidationRules:
    """Predefined validation rules for common patterns."""

    EMAIL = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    PHONE = r"^\+?[1-9]\d{1,14}$"
    UUID = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
    URL = r"^https?:\/\/(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b([-a-zA-Z0-9()@:%_\+.~#?&//=]*)$"
    ALPHANUMERIC = r"^[a-zA-Z0-9]+$"
    NUMERIC = r"^\d+$"
    INTEGER = r"^-?\d+$"
    FLOAT = r"^-?\d+\.?\d*$"
    BOOLEAN = r"^(true|false|0|1|yes|no)$"
    IP_V4 = r"^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$"
    IP_V6 = r"^(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}$"
    MAC_ADDRESS = r"^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$"
    HEX = r"^[0-9a-fA-F]+$"
    BASE64 = r"^[A-Za-z0-9+/]+=*$"
    PASSWORD = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{12,}$"
    USERNAME = r"^[a-zA-Z0-9_-]{3,50}$"


class InputValidator:
    """
    Comprehensive input validation and sanitization.
    
    Usage:
        validator = InputValidator()
        
        # Validate email
        result = validator.validate("user@example.com", ValidationType.EMAIL)
        
        # Validate with custom regex
        result = validator.validate("abc123", r"^[a-z]{3}\d{3}$")
        
        # Sanitize input
        clean = validator.sanitize("<script>alert('xss')</script>")
        
        # Validate object
        errors = validator.validate_object(
            data={"email": "test@example.com", "age": 25},
            schema={"email": ValidationType.EMAIL, "age": ValidationType.INTEGER}
        )
    """

    # Dangerous SQL patterns
    SQL_INJECTION_PATTERNS: Set[Pattern] = {
        re.compile(r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE)\b)", re.I),
        re.compile(r"(--|;|/\*|\*/|@@|@)"),
        re.compile(r"('|\"|;)"),
        re.compile(r"(OR|AND)\s+\d+\s*=\s*\d+", re.I),
        re.compile(r"'\s*(OR|AND)\s*'"),
    }

    # XSS patterns
    XSS_PATTERNS: Set[Pattern] = {
        re.compile(r"<script[^>]*>.*?</script>", re.I | re.DOTALL),
        re.compile(r"javascript:", re.I),
        re.compile(r"on\w+\s*=", re.I),
        re.compile(r"<iframe[^>]*>.*?</iframe>", re.I | re.DOTALL),
        re.compile(r"<object[^>]*>.*?</object>", re.I | re.DOTALL),
        re.compile(r"<embed[^>]*>", re.I),
        re.compile(r"<link[^>]*>", re.I),
        re.compile(r"<meta[^>]*>", re.I),
    }

    # Command injection patterns
    COMMAND_INJECTION_PATTERNS: Set[Pattern] = {
        re.compile(r"[;&|`$]", re.I),
        re.compile(r"\b(cat|ls|dir|echo|rm|del|copy|move|shutdown|reboot)\b", re.I),
        re.compile(r"\b(curl|wget|nc|net)\b", re.I),
        re.compile(r"\$\([^)]+\)"),
        re.compile(r"\${[^}]+}"),
    }

    # Path traversal patterns
    PATH_TRAVERSAL_PATTERNS: Set[Pattern] = {
        re.compile(r"\.\./"),
        re.compile(r"\.\.\\"),
        re.compile(r"/etc/passwd", re.I),
        re.compile(r"c:\\windows", re.I),
    }

    def __init__(self, strict: bool = True):
        """
        Initialize validator.
        
        Args:
            strict: If True, reject inputs with potential attacks.
                   If False, sanitize but allow.
        """
        self.strict = strict

    def validate(
        self,
        value: Any,
        validation_type: Union[ValidationType, str, Pattern],
        required: bool = False,
        min_length: Optional[int] = None,
        max_length: Optional[int] = None,
        allow_none: bool = False,
    ) -> "ValidationResult":
        """
        Validate a single value.
        
        Args:
            value: Value to validate
            validation_type: Type of validation
            required: If True, empty values fail
            min_length: Minimum length for strings
            max_length: Maximum length for strings
            allow_none: Allow None values
            
        Returns:
            ValidationResult with success status and any errors
        """
        errors = []

        # Handle None
        if value is None:
            if allow_none:
                return ValidationResult(True, [])
            if required:
                errors.append("Value is required")
            return ValidationResult(False, errors)

        # Type-specific handling
        if validation_type == ValidationType.SAFE_STRING:
            return self._validate_safe_string(value, min_length, max_length)
        elif validation_type == ValidationType.PASSWORD:
            return self._validate_password(value)
        elif validation_type == ValidationType.USERNAME:
            return self._validate_username(value)
        elif validation_type == ValidationType.PATIENT_ID:
            return self._validate_patient_id(value)
        elif validation_type == ValidationType.ORDER_NUMBER:
            return self._validate_order_number(value)
        elif validation_type == ValidationType.DRUG_CODE:
            return self._validate_drug_code(value)
        elif validation_type == ValidationType.SAFE_STRING:
            return self._validate_safe_string(value, min_length, max_length)

        # String validation
        if isinstance(value, str):
            # Length checks
            if min_length is not None and len(value) < min_length:
                errors.append(f"Minimum length is {min_length}")
            if max_length is not None and len(value) > max_length:
                errors.append(f"Maximum length is {max_length}")

            # Pattern matching
            if isinstance(validation_type, Pattern):
                pattern = validation_type
            elif isinstance(validation_type, ValidationType):
                pattern_str = getattr(ValidationRules, validation_type.value.upper(), None)
                if pattern_str:
                    pattern = re.compile(pattern_str)
                else:
                    return ValidationResult(True, [])
            else:
                pattern = re.compile(validation_type)

            if not pattern.match(value):
                errors.append(f"Invalid format for {validation_type}")

        return ValidationResult(len(errors) == 0, errors)

    def _validate_safe_string(
        self,
        value: str,
        min_length: Optional[int] = None,
        max_length: Optional[int] = None,
    ) -> "ValidationResult":
        """Validate a safe string without dangerous characters."""
        errors = []

        if not isinstance(value, str):
            errors.append("Value must be a string")
            return ValidationResult(False, errors)

        # Length checks
        if min_length is not None and len(value) < min_length:
            errors.append(f"Minimum length is {min_length}")
        if max_length is not None and len(value) > max_length:
            errors.append(f"Maximum length is {max_length}")

        # Check for injection patterns
        if self._contains_sql_injection(value):
            errors.append("Value contains potentially dangerous characters")
        if self._contains_xss(value):
            errors.append("Value contains potentially dangerous characters")
        if self._contains_command_injection(value):
            errors.append("Value contains potentially dangerous characters")

        return ValidationResult(len(errors) == 0, errors)

    def _validate_password(self, value: str) -> "ValidationResult":
        """Validate password meets security requirements."""
        errors = []

        if not isinstance(value, str):
            return ValidationResult(False, ["Password must be a string"])

        if len(value) < 12:
            errors.append("Password must be at least 12 characters")

        if not re.search(r"[A-Z]", value):
            errors.append("Password must contain at least one uppercase letter")

        if not re.search(r"[a-z]", value):
            errors.append("Password must contain at least one lowercase letter")

        if not re.search(r"\d", value):
            errors.append("Password must contain at least one number")

        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", value):
            errors.append("Password must contain at least one special character")

        return ValidationResult(len(errors) == 0, errors)

    def _validate_username(self, value: str) -> "ValidationResult":
        """Validate username format."""
        if not isinstance(value, str):
            return ValidationResult(False, ["Username must be a string"])

        if len(value) < 3 or len(value) > 50:
            return ValidationResult(False, ["Username must be 3-50 characters"])

        pattern = re.compile(ValidationRules.USERNAME)
        if not pattern.match(value):
            return ValidationResult(
                False,
                ["Username can only contain letters, numbers, underscore, and hyphen"],
            )

        return ValidationResult(True, [])

    def _validate_patient_id(self, value: str) -> "ValidationResult":
        """Validate patient ID format."""
        if not isinstance(value, str):
            return ValidationResult(False, ["Patient ID must be a string"])

        pattern = re.compile(r"^[A-Z]{3}\d{6}$")
        if not pattern.match(value):
            return ValidationResult(
                False,
                ["Patient ID must be in format: 3 uppercase letters + 6 digits (e.g., PAT001234)"],
            )

        return ValidationResult(True, [])

    def _validate_order_number(self, value: str) -> "ValidationResult":
        """Validate order number format."""
        if not isinstance(value, str):
            return ValidationResult(False, ["Order number must be a string"])

        pattern = re.compile(r"^ORD-\d{4}-\d{3,6}$")
        if not pattern.match(value):
            return ValidationResult(
                False,
                ["Order number must be in format: ORD-YYYY-NNN or ORD-YYYY-NNNNNN"],
            )

        return ValidationResult(True, [])

    def _validate_drug_code(self, value: str) -> "ValidationResult":
        """Validate drug code format (NDC or internal)."""
        if not isinstance(value, str):
            return ValidationResult(False, ["Drug code must be a string"])

        # NDC format: 5-4-2 or 4-4-2
        ndc_pattern = re.compile(r"^\d{4,5}-\d{3,4}-\d{1,2}$")
        # Internal format: MED + 3-6 digits
        internal_pattern = re.compile(r"^MED\d{3,6}$")

        if not (ndc_pattern.match(value) or internal_pattern.match(value)):
            return ValidationResult(
                False,
                ["Drug code must be NDC format (NNNNN-NNNN-NN) or internal (MEDNNN)"],
            )

        return ValidationResult(True, [])

    def _contains_sql_injection(self, value: str) -> bool:
        """Check if value contains SQL injection patterns."""
        for pattern in self.SQL_INJECTION_PATTERNS:
            if pattern.search(value):
                return True
        return False

    def _contains_xss(self, value: str) -> bool:
        """Check if value contains XSS patterns."""
        for pattern in self.XSS_PATTERNS:
            if pattern.search(value):
                return True
        return False

    def _contains_command_injection(self, value: str) -> bool:
        """Check if value contains command injection patterns."""
        for pattern in self.COMMAND_INJECTION_PATTERNS:
            if pattern.search(value):
                return True
        return False

    def _contains_path_traversal(self, value: str) -> bool:
        """Check if value contains path traversal."""
        for pattern in self.PATH_TRAVERSAL_PATTERNS:
            if pattern.search(value):
                return True
        return False

    def sanitize(self, value: str, allow_html: bool = False) -> str:
        """
        Sanitize input by removing dangerous content.
        
        Args:
            value: String to sanitize
            allow_html: If True, preserve safe HTML
            
        Returns:
            Sanitized string
        """
        if not isinstance(value, str):
            return str(value)

        # Remove null bytes
        value = value.replace("\x00", "")

        # Remove control characters
        value = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", value)

        if not allow_html:
            # Remove HTML/script tags
            value = re.sub(r"<[^>]*>", "", value)
            # Remove javascript: URLs
            value = re.sub(r"javascript:", "", value, flags=re.I)
            # Remove event handlers
            value = re.sub(r"on\w+\s*=", "", value, flags=re.I)

        # Normalize whitespace
        value = " ".join(value.split())

        return value.strip()

    def sanitize_dict(
        self,
        data: Dict[str, Any],
        allow_html: bool = False,
    ) -> Dict[str, Any]:
        """Recursively sanitize dictionary values."""
        result = {}
        for key, value in data.items():
            if isinstance(value, str):
                result[key] = self.sanitize(value, allow_html)
            elif isinstance(value, dict):
                result[key] = self.sanitize_dict(value, allow_html)
            elif isinstance(value, list):
                result[key] = [
                    self.sanitize(v, allow_html) if isinstance(v, str) else v
                    for v in value
                ]
            else:
                result[key] = value
        return result

    def validate_object(
        self,
        data: Dict[str, Any],
        schema: Dict[str, Any],
        strip_unknown: bool = True,
    ) -> Dict[str, List[str]]:
        """
        Validate an object against a schema.
        
        Args:
            data: Object to validate
            schema: Validation schema
            strip_unknown: Remove keys not in schema
            
        Returns:
            Dictionary of field names to error messages
        """
        errors = {}

        for field, rules in schema.items():
            value = data.get(field)
            required = rules.get("required", False)
            validation_type = rules.get("type")
            min_length = rules.get("min_length")
            max_length = rules.get("max_length")

            if validation_type is None:
                continue

            result = self.validate(
                value,
                validation_type,
                required=required,
                min_length=min_length,
                max_length=max_length,
            )

            if not result.valid:
                errors[field] = result.errors

        if strip_unknown:
            unknown = set(data.keys()) - set(schema.keys())
            if unknown:
                errors["_unknown"] = [f"Unknown fields: {', '.join(unknown)}"]

        return errors

    def validate_api_request(
        self,
        data: Dict[str, Any],
        endpoint: str,
    ) -> Dict[str, List[str]]:
        """
        Validate API request against predefined schemas.
        
        Args:
            data: Request data
            endpoint: API endpoint name
            
        Returns:
            Validation errors
        """
        schemas = {
            "login": {
                "username": {"type": ValidationType.USERNAME, "required": True},
                "password": {"type": str, "required": True, "min_length": 8},
            },
            "create_order": {
                "order_number": {"type": ValidationType.ORDER_NUMBER, "required": True},
                "patient_id": {"type": ValidationType.PATIENT_ID, "required": True},
                "drug_code": {"type": ValidationType.DRUG_CODE, "required": True},
                "quantity_ordered": {"type": ValidationType.INTEGER, "required": True, "min_length": 1},
            },
            "dispense": {
                "order_id": {"type": ValidationType.UUID, "required": True},
                "quantity": {"type": ValidationType.INTEGER, "required": True, "min_length": 1},
            },
            "enroll_patient": {
                "patient_id": {"type": ValidationType.PATIENT_ID, "required": True},
                "patient_name": {"type": ValidationType.SAFE_STRING, "required": True},
                "date_of_birth": {"type": ValidationType.DATE, "required": True},
                "gender": {"type": str, "required": True, "min_length": 1, "max_length": 1},
            },
        }

        schema = schemas.get(endpoint, {})
        return self.validate_object(data, schema)


@dataclass
class ValidationResult:
    """Result of a validation operation."""

    valid: bool
    errors: List[str]

    @property
    def is_valid(self) -> bool:
        return self.valid

    @property
    def error_message(self) -> Optional[str]:
        if self.errors:
            return "; ".join(self.errors)
        return None
