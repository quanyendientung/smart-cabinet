"""
Buzzer Module

Buzzer/alarm device adapters.
"""

from hardware.buzzer.buzzer_interface import IBuzzer
from hardware.buzzer.mock_buzzer import MockBuzzer

__all__ = ["IBuzzer", "MockBuzzer"]
