"""
Controlled Substance Level Enumeration

Defines the control levels for medication bins based on regulatory requirements.
"""

from enum import Enum, auto


class ControlledLevel(Enum):
    """
    Represents the controlled substance level of a medication bin.
    
    Higher levels require more stringent authorization procedures.
    """
    
    NONE = auto()
    """Non-controlled medication, standard dispensing."""
    
    SCHEDULE_V = auto()
    """Lowest controlled substance level."""
    
    SCHEDULE_IV = auto()
    """Standard controlled substance level."""
    
    SCHEDULE_III = auto()
    """Higher controlled substance level."""
    
    SCHEDULE_II = auto()
    """High controlled substance level, strict tracking."""
    
    SCHEDULE_I = auto()
    """Highest controlled substance level, most restricted."""
    
    def requires_two_person_rule(self) -> bool:
        """
        Check if dispensing from this level requires two-person rule.
        
        Schedule II and above typically require dual authorization.
        """
        return self in {
            ControlledLevel.SCHEDULE_I,
            ControlledLevel.SCHEDULE_II,
        }
    
    def requires_authorization_level(self) -> int:
        """
        Get the minimum authorization level required.
        
        Returns a numeric level where higher values mean stricter requirements.
        """
        levels = {
            ControlledLevel.NONE: 0,
            ControlledLevel.SCHEDULE_V: 1,
            ControlledLevel.SCHEDULE_IV: 2,
            ControlledLevel.SCHEDULE_III: 3,
            ControlledLevel.SCHEDULE_II: 4,
            ControlledLevel.SCHEDULE_I: 5,
        }
        return levels.get(self, 0)
    
    def is_controlled(self) -> bool:
        """Check if this is a controlled substance level."""
        return self != ControlledLevel.NONE
