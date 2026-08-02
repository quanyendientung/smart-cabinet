"""
Application Exceptions

Custom exceptions for the application layer.
"""


class ADCException(Exception):
    """Base exception for all ADC errors."""
    
    def __init__(self, message: str, code: str = "ADC_ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)


class AuthenticationError(ADCException):
    """Authentication-related errors."""
    
    def __init__(self, message: str, code: str = "AUTH_ERROR"):
        super().__init__(message, code)


class AuthorizationError(ADCException):
    """Authorization-related errors."""
    
    def __init__(self, message: str, code: str = "AUTHZ_ERROR"):
        super().__init__(message, code)


class HardwareError(ADCException):
    """Hardware-related errors."""
    
    def __init__(self, message: str, code: str = "HW_ERROR"):
        super().__init__(message, code)


class DatabaseError(ADCException):
    """Database-related errors."""
    
    def __init__(self, message: str, code: str = "DB_ERROR"):
        super().__init__(message, code)


class ValidationError(ADCException):
    """Validation errors."""
    
    def __init__(self, message: str, code: str = "VALIDATION_ERROR"):
        super().__init__(message, code)


class ConfigurationError(ADCException):
    """Configuration errors."""
    
    def __init__(self, message: str, code: str = "CONFIG_ERROR"):
        super().__init__(message, code)


class TwoPersonRuleError(ADCException):
    """Two-person rule violations."""
    
    def __init__(self, message: str, code: str = "TWO_PERSON_ERROR"):
        super().__init__(message, code)


class EmergencyError(ADCException):
    """Emergency-related errors."""
    
    def __init__(self, message: str, code: str = "EMERGENCY_ERROR"):
        super().__init__(message, code)


class RateLimitError(ADCException):
    """Rate limiting errors."""
    
    def __init__(self, message: str, code: str = "RATE_LIMIT"):
        super().__init__(message, code)
