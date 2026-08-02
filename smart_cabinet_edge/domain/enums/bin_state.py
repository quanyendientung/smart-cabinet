"""
Bin State Enumeration

Defines the states of individual medication bins/drawers.
"""

from enum import Enum, auto


class BinState(Enum):
    """
    Represents the current state of a medication bin or drawer.
    """
    
    LOCKED = auto()
    """Bin is locked and inaccessible."""
    
    UNLOCKED = auto()
    """Bin is unlocked and accessible."""
    
    OPEN = auto()
    """Bin door is open."""
    
    JAMMED = auto()
    """Bin is jammed and requires maintenance."""
    
    EMPTY = auto()
    """Bin is empty."""
    
    LOW_STOCK = auto()
    """Bin stock is below minimum threshold."""
    
    EXPIRED = auto()
    """Bin contains expired medications."""
    
    UNAUTHORIZED = auto()
    """Bin access was denied (not authorized)."""
    
    ERROR = auto()
    """Bin encountered an error."""
    
    def is_accessible(self) -> bool:
        """Check if the bin can be accessed for dispensing."""
        return self in {BinState.UNLOCKED, BinState.OPEN}
    
    def is_locked(self) -> bool:
        """Check if the bin is locked."""
        return self == BinState.LOCKED
    
    def requires_attention(self) -> bool:
        """Check if the bin requires maintenance attention."""
        return self in {
            BinState.JAMMED,
            BinState.LOW_STOCK,
            BinState.EXPIRED,
            BinState.ERROR,
        }
