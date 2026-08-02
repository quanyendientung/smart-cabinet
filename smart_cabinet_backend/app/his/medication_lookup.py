"""
Medication Lookup Service

Service for looking up medication information and controlled substance levels.
"""

import logging
from dataclasses import dataclass
from typing import Optional

import httpx


logger = logging.getLogger(__name__)


@dataclass
class MedicationInfo:
    """Medication information."""
    code: str
    name: str
    generic_name: str = ""
    manufacturer: str = ""
    strength: str = ""
    dosage_form: str = ""
    controlled_level: str = "none"
    requires_refrigeration: bool = False
    ndc_code: str = ""
    upc_code: str = ""


class MedicationLookupService:
    """
    Service for looking up medication information.
    
    Supports:
    - Local database lookup
    - FDA NDC API
    - RxNorm API
    """
    
    # Controlled substance schedules based on drug names
    CONTROLLED_PATTERNS = {
        "schedule_2": [
            "morphine", "fentanyl", "oxycodone", "oxymorphone",
            "hydromorphone", "meperidine", " methadone", "cocaine",
            "amphetamine", "methylphenidate", "lisdexamfetamine"
        ],
        "schedule_3": [
            "codeine", "ketamine", "anabolic steroids", "testosterone",
            "buprenorphine", "dronabinol", "nabilone"
        ],
        "schedule_4": [
            "diazepam", "alprazolam", "lorazepam", "clonazepam",
            "temazepam", "zolpidem", "zaleplon", "eszopiclone",
            "phenobarbital", "pregabalin", "clorazepate"
        ],
        "schedule_5": [
            "cough preparations", "antidiarrheals", "pregabalin"
        ]
    }
    
    def __init__(self, rxnorm_url: Optional[str] = None, fda_url: Optional[str] = None):
        """
        Initialize medication lookup service.
        
        Args:
            rxnorm_url: RxNorm API base URL
            fda_url: FDA NDC API URL
        """
        self.rxnorm_url = rxnorm_url or "https://rxnav.nlm.nih.gov/REST"
        self.fda_url = fda_url or "https://api.fda.gov/drug"
        self._cache = {}
        self.logger = logging.getLogger(__name__)
    
    async def lookup_by_code(self, code: str, code_system: str = "rxnorm") -> Optional[MedicationInfo]:
        """
        Look up medication by code.
        
        Args:
            code: Medication code
            code_system: Code system (rxnorm, ndc, etc.)
            
        Returns:
            MedicationInfo or None
        """
        cache_key = f"{code_system}:{code}"
        
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        if code_system.lower() == "rxnorm":
            return await self._lookup_rxnorm(code)
        elif code_system.lower() == "ndc":
            return await self._lookup_fda_ndc(code)
        else:
            return await self._lookup_generic(code)
    
    async def _lookup_rxnorm(self, rxnorm_code: str) -> Optional[MedicationInfo]:
        """Look up medication using RxNorm API."""
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                # Get drug info
                response = await client.get(
                    f"{self.rxnorm_url}/rxcui/{rxnorm_code}/properties.json"
                )
                
                if response.status_code == 200:
                    data = response.json()
                    props = data.get("properties", {})
                    
                    name = props.get("name", "")
                    
                    return MedicationInfo(
                        code=rxnorm_code,
                        name=name,
                        generic_name=props.get("synonym", ""),
                        controlled_level=self._detect_controlled(name)
                    )
                    
        except Exception as e:
            self.logger.error(f"RxNorm lookup failed: {e}")
        
        return None
    
    async def _lookup_fda_ndc(self, ndc_code: str) -> Optional[MedicationInfo]:
        """Look up medication using FDA NDC API."""
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(
                    f"{self.fda_url}/ndc.json",
                    params={"search": f"product_ndc:{ndc_code}"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    results = data.get("results", [])
                    
                    if results:
                        product = results[0]
                        brand = product.get("openfda", {}).get("brand_name", [""])[0]
                        generic = product.get("openfda", {}).get("generic_name", [""])[0]
                        
                        return MedicationInfo(
                            code=ndc_code,
                            name=brand,
                            generic_name=generic,
                            manufacturer=product.get("labeler", ""),
                            dosage_form=product.get("dosage_form", ""),
                            ndc_code=ndc_code,
                            controlled_level=self._detect_controlled(generic)
                        )
                        
        except Exception as e:
            self.logger.error(f"FDA NDC lookup failed: {e}")
        
        return None
    
    async def _lookup_generic(self, code: str) -> Optional[MedicationInfo]:
        """Generic lookup without API calls."""
        # Check cache first
        if code in self._cache:
            return self._cache[code]
        
        return MedicationInfo(
            code=code,
            name=code,
            controlled_level=self._detect_controlled(code)
        )
    
    async def search_medications(self, query: str, limit: int = 10) -> list[MedicationInfo]:
        """
        Search for medications by name.
        
        Args:
            query: Search query
            limit: Maximum results
            
        Returns:
            List of matching medications
        """
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(
                    f"{self.rxnorm_url}/drugs.json",
                    params={"name": query}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    drug_group = data.get("drugGroup", {})
                    concept_group = drug_group.get("conceptGroup", [])
                    
                    results = []
                    for group in concept_group:
                        concepts = group.get("conceptProperties", [])
                        for concept in concepts[:limit]:
                            info = MedicationInfo(
                                code=concept.get("rxcui", ""),
                                name=concept.get("name", ""),
                                controlled_level=self._detect_controlled(concept.get("name", ""))
                            )
                            results.append(info)
                    
                    return results[:limit]
                    
        except Exception as e:
            self.logger.error(f"Medication search failed: {e}")
        
        return []
    
    def detect_controlled(self, drug_name: str) -> str:
        """
        Detect controlled substance level from drug name.
        
        Args:
            drug_name: Drug name to check
            
        Returns:
            Controlled level (schedule_1, schedule_2, etc.) or "none"
        """
        return self._detect_controlled(drug_name)
    
    def _detect_controlled(self, drug_name: str) -> str:
        """Internal method to detect controlled level."""
        name_lower = drug_name.lower()
        
        for level, patterns in self.CONTROLLED_PATTERNS.items():
            for pattern in patterns:
                if pattern in name_lower:
                    return level
        
        return "none"
    
    def is_controlled(self, drug_name: str) -> bool:
        """
        Check if a drug is a controlled substance.
        
        Args:
            drug_name: Drug name to check
            
        Returns:
            True if controlled
        """
        return self._detect_controlled(drug_name) != "none"
    
    def requires_two_person_verification(self, drug_name: str) -> bool:
        """
        Check if drug requires two-person verification.
        
        Schedule II and some Schedule III drugs require two-person verification.
        
        Args:
            drug_name: Drug name to check
            
        Returns:
            True if two-person verification required
        """
        controlled = self._detect_controlled(drug_name)
        return controlled in ["schedule_2", "schedule_3"]
