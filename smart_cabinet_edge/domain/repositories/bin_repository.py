"""
Medication Bin Repository Interface

Abstract interface for medication bin/medication inventory access.
"""

from abc import ABC, abstractmethod
from datetime import date
from typing import List, Optional

from domain.entities.medication_bin import MedicationBin
from domain.enums.bin_state import BinState
from domain.enums.controlled_level import ControlledLevel


class IBinRepository(ABC):
    """
    Abstract repository interface for medication bin access.
    
    Each bin represents a physical drawer/cell containing medications.
    """
    
    @abstractmethod
    def find_by_id(self, bin_id: str) -> Optional[MedicationBin]:
        """
        Find a bin by its unique ID.
        
        Args:
            bin_id: The bin's unique identifier
            
        Returns:
            MedicationBin if found
        """
        pass
    
    @abstractmethod
    def find_by_cabinet(self, cabinet_id: str) -> List[MedicationBin]:
        """
        Get all bins belonging to a cabinet.
        
        Args:
            cabinet_id: The cabinet identifier
            
        Returns:
            List of bins in the cabinet
        """
        pass
    
    @abstractmethod
    def find_by_drug_code(self, drug_code: str) -> List[MedicationBin]:
        """
        Find all bins containing a specific drug.
        
        Args:
            drug_code: The medication code
            
        Returns:
            List of bins containing the drug
        """
        pass
    
    @abstractmethod
    def find_by_state(self, state: BinState) -> List[MedicationBin]:
        """
        Find all bins in a specific state.
        
        Args:
            state: The bin state to filter by
            
        Returns:
            List of bins in the specified state
        """
        pass
    
    @abstractmethod
    def find_low_stock(self) -> List[MedicationBin]:
        """
        Find all bins with low stock.
        
        Returns:
            List of bins below minimum threshold
        """
        pass
    
    @abstractmethod
    def find_expiring(self, within_days: int = 30) -> List[MedicationBin]:
        """
        Find all bins with medication expiring soon.
        
        Args:
            within_days: Number of days to look ahead
            
        Returns:
            List of bins with expiring medication
        """
        pass
    
    @abstractmethod
    def find_expired(self) -> List[MedicationBin]:
        """
        Find all bins with expired medication.
        
        Returns:
            List of bins with expired medication
        """
        pass
    
    @abstractmethod
    def find_controlled(self) -> List[MedicationBin]:
        """
        Find all controlled substance bins.
        
        Returns:
            List of controlled substance bins
        """
        pass
    
    @abstractmethod
    def save(self, bin_entity: MedicationBin) -> None:
        """
        Save or update a bin.
        
        Args:
            bin_entity: The bin to save
        """
        pass
    
    @abstractmethod
    def update_quantity(self, bin_id: str, quantity_change: int) -> None:
        """
        Update the quantity of a bin.
        
        Args:
            bin_id: The bin ID
            quantity_change: Positive for add, negative for remove
        """
        pass
    
    @abstractmethod
    def update_state(self, bin_id: str, state: BinState) -> None:
        """
        Update the lock state of a bin.
        
        Args:
            bin_id: The bin ID
            state: The new state
        """
        pass
    
    @abstractmethod
    def get_all(self) -> List[MedicationBin]:
        """
        Get all bins.
        
        Returns:
            List of all bins
        """
        pass
    
    @abstractmethod
    def count(self) -> int:
        """
        Get the total number of bins.
        
        Returns:
            Number of bins
        """
        pass
